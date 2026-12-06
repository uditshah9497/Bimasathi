"""Two-phase write tools, undo window, and human escalation."""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

from backend.app.db.database import db_session
from backend.app.logging_utils import mask_email, mask_phone, mask_policy_number
from backend.app.tools.email_service import VALID_DOCUMENT_TYPES, send_document_via_gmail
from backend.app.tools.guardrails import (
    CLAIM_APPROVAL_THRESHOLD_INR,
    UNDO_WINDOW_SECONDS,
    CallSessionState,
    PendingProposal,
    UndoableAction,
    write_audit_log,
)

ALLOWED_ACTIONS = {
    "create_claim",
    "book_surveyor_slot",
    "send_renewal_link",
    "send_document_email",
    "update_contact_number",
    "request_callback",
    "raise_ticket",
}


def _create_mock_sms(
    state: CallSessionState, phone: str | None, message: str, category: str
) -> str:
    sms_id = f"SMS-{uuid.uuid4().hex[:8].upper()}"
    with db_session(state.db_path) as conn:
        conn.execute(
            """
            INSERT INTO sms_log (sms_id, customer_id, phone_masked, message, category, is_mock)
            VALUES (?, ?, ?, ?, ?, 1)
            """,
            (sms_id, state.verified_customer_id, mask_phone(phone), message, category),
        )
    return sms_id


def _get_customer_phone(state: CallSessionState) -> str | None:
    if not state.verified_customer_id:
        return None
    with db_session(state.db_path) as conn:
        row = conn.execute(
            "SELECT phone FROM customers WHERE customer_id = ?",
            (state.verified_customer_id,),
        ).fetchone()
    return row["phone"] if row else None


def propose_action(
    state: CallSessionState, action_type: str, params: dict[str, Any]
) -> dict[str, Any]:
    if not state.is_verified():
        return {"ok": False, "error": "IDENTITY_NOT_VERIFIED"}
    if action_type not in ALLOWED_ACTIONS:
        return {"ok": False, "error": f"UNSUPPORTED_ACTION: {action_type}"}

    clean_params = dict(params or {})
    if (
        action_type in {"create_claim", "send_renewal_link", "send_document_email", "raise_ticket"}
        and not clean_params.get("policy_number")
        and state.verified_policy_number
    ):
        clean_params["policy_number"] = state.verified_policy_number

    if action_type == "create_claim":
        pol_num = str(clean_params.get("policy_number", "")).strip().upper()
        inc_date = str(clean_params.get("incident_date", "")).strip()
        with db_session(state.db_path) as conn:
            pol = conn.execute(
                "SELECT * FROM policies WHERE UPPER(policy_number) = ?", (pol_num,)
            ).fetchone()
            if pol is None:
                return {"ok": False, "error": "POLICY_NOT_FOUND"}
            if pol["customer_id"] != state.verified_customer_id:
                return {"ok": False, "error": "POLICY_OWNERSHIP_MISMATCH"}
            if pol["status"] == "lapsed":
                write_audit_log(
                    state,
                    "propose_action",
                    "blocked_lapsed",
                    target_id=pol["policy_number"],
                    details={"action_type": action_type, "policy_number": pol["policy_number"]},
                )
                return {
                    "ok": False,
                    "error": "POLICY_LAPSED",
                    "offer_renewal": True,
                    "grace_period_end": pol["grace_period_end"],
                    "message": "Cannot register a claim on a lapsed policy. Offer renewal quote and break-in inspection.",
                }
            if inc_date:
                dup = conn.execute(
                    """
                    SELECT claim_id FROM claims
                    WHERE UPPER(policy_number) = ? AND incident_date = ? AND status != 'cancelled'
                    LIMIT 1
                    """,
                    (pol_num, inc_date),
                ).fetchone()
                if dup is not None:
                    write_audit_log(
                        state,
                        "propose_action",
                        "blocked_duplicate",
                        target_id=dup["claim_id"],
                        details={"policy_number": pol_num, "incident_date": inc_date},
                    )
                    return {
                        "ok": False,
                        "error": "DUPLICATE_CLAIM",
                        "existing_claim_id": dup["claim_id"],
                        "message": f"Claim {dup['claim_id']} already exists for policy {pol_num} on {inc_date}.",
                    }

        est_amt = float(clean_params.get("estimated_amount_inr") or 0.0)
        sev = str(clean_params.get("severity") or "medium").lower()
        needs_sup = est_amt >= CLAIM_APPROVAL_THRESHOLD_INR or sev == "critical"
        summary = (
            f"Register motor/health claim on policy {clean_params.get('policy_number')} "
            f"for {clean_params.get('incident_type', 'incident')} on {inc_date or 'today'} "
            f"in {clean_params.get('city', 'registered city')} "
            f"(estimated INR {est_amt:,.0f})."
        )
        if needs_sup:
            summary += " Note: Amount/severity exceeds limit and requires supervisor approval."
    elif action_type == "book_surveyor_slot":
        summary = (
            f"Book surveyor slot {clean_params.get('slot_id')} "
            f"for claim {clean_params.get('claim_id')}."
        )
    elif action_type == "send_renewal_link":
        summary = f"Send renewal payment link SMS for policy {clean_params.get('policy_number')}."
    elif action_type == "send_document_email":
        doc_type = str(clean_params.get("document_type") or "renewal_quote").strip().lower()
        if doc_type not in VALID_DOCUMENT_TYPES:
            doc_type = "policy_schedule"
        clean_params["document_type"] = doc_type
        recipient = str(
            clean_params.get("recipient_email")
            or state.verified_customer_email
            or "customer@example.com"
        ).strip()
        clean_params["recipient_email"] = recipient
        summary = (
            f"Email {doc_type.replace('_', ' ')} document for policy {clean_params.get('policy_number')} "
            f"via Gmail to {mask_email(recipient)}."
        )
    elif action_type == "update_contact_number":
        summary = f"Update registered mobile number to {mask_phone(clean_params.get('new_phone'))}."
    elif action_type == "request_callback":
        summary = f"Schedule advisor callback for {clean_params.get('preferred_time', 'within 2 hours')}."
    else:
        summary = f"Raise support ticket: {clean_params.get('subject', 'Customer support request')}."

    token = f"ACT-{uuid.uuid4().hex[:8].upper()}"
    state.pending_proposals[token] = PendingProposal(
        token=token,
        action_type=action_type,
        params=clean_params,
        summary=summary,
        created_ts=time.time(),
    )
    write_audit_log(
        state,
        "propose_action",
        "pending_confirmation",
        target_id=token,
        details={"action_type": action_type, **clean_params},
    )
    return {
        "ok": True,
        "token": token,
        "action_type": action_type,
        "summary": summary,
        "requires_caller_confirmation": True,
    }


def confirm_action(state: CallSessionState, token: str) -> dict[str, Any]:
    proposal = state.pending_proposals.pop(str(token or "").strip(), None)
    if proposal is None:
        return {"ok": False, "error": "INVALID_OR_MISSING_PROPOSAL_TOKEN"}

    atype = proposal.action_type
    params = proposal.params
    phone = _get_customer_phone(state)

    if atype == "create_claim":
        pol_num = str(params.get("policy_number", "")).strip().upper()
        est_amt = float(params.get("estimated_amount_inr") or 0.0)
        sev = str(params.get("severity") or "medium").lower()
        needs_approval = est_amt >= CLAIM_APPROVAL_THRESHOLD_INR or sev == "critical"
        status = "pending_approval" if needs_approval else "registered"
        claim_id = f"CLM-{uuid.uuid4().hex[:8].upper()}"
        damage_json = (
            json.dumps(state.latest_damage_assessment)
            if state.latest_damage_assessment
            else None
        )

        with db_session(state.db_path) as conn:
            conn.execute(
                """
                INSERT INTO claims
                (claim_id, policy_number, customer_id, incident_date, incident_type, description,
                 city, estimated_amount_inr, severity, status, requires_human_approval,
                 damage_assessment_json, is_synthetic)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    claim_id,
                    pol_num,
                    state.verified_customer_id,
                    params.get("incident_date", "2026-11-30"),
                    params.get("incident_type", "accident"),
                    params.get("description", "Voice FNOL registration"),
                    params.get("city", "Ahmedabad"),
                    est_amt,
                    sev,
                    status,
                    int(needs_approval),
                    damage_json,
                ),
            )
            conn.execute(
                "INSERT INTO claim_events (claim_id, status, notes, actor) VALUES (?, ?, ?, ?)",
                (claim_id, status, "Claim created after caller read-back confirmation.", "agent_ai"),
            )
            if needs_approval:
                handoff_id = f"HND-{uuid.uuid4().hex[:8].upper()}"
                conn.execute(
                    """
                    INSERT INTO handoffs
                    (handoff_id, call_id, customer_id, policy_number, reason, urgency, ai_summary, suggested_next_steps_json, status)
                    VALUES (?, ?, ?, ?, ?, 'high', ?, ?, 'queued')
                    """,
                    (
                        handoff_id,
                        state.call_id,
                        state.verified_customer_id,
                        pol_num,
                        f"High-value/critical claim {claim_id} (INR {est_amt:,.0f}) requires supervisor approval",
                        f"Claim {claim_id} registered as pending_approval under guardrail threshold.",
                        json.dumps(["Verify repair estimate", "Approve or request physical inspection"]),
                    ),
                )

        _create_mock_sms(
            state,
            phone,
            f"[MOCK SMS] Bima Saathi: Claim {claim_id} ({status}) registered for {mask_policy_number(pol_num)}.",
            "claim_registered",
        )
        state.undo_stack.append(
            UndoableAction(action_type="create_claim", target_id=claim_id, created_ts=time.time())
        )
        write_audit_log(
            state,
            "confirm_action",
            "confirmed",
            target_id=claim_id,
            details={"action_type": atype, "status": status, "requires_human_approval": needs_approval},
        )
        return {
            "ok": True,
            "action_type": atype,
            "claim_id": claim_id,
            "status": status,
            "requires_human_approval": needs_approval,
            "sms_sent_mock": True,
            "damage_assessment": state.latest_damage_assessment,
        }

    if atype == "book_surveyor_slot":
        slot_id = str(params.get("slot_id", "")).strip()
        claim_id = str(params.get("claim_id", "")).strip()
        with db_session(state.db_path) as conn:
            slot = conn.execute(
                "SELECT * FROM surveyor_slots WHERE slot_id = ?", (slot_id,)
            ).fetchone()
            if slot is None or slot["is_booked"]:
                return {"ok": False, "error": "SLOT_UNAVAILABLE"}
            conn.execute(
                "UPDATE surveyor_slots SET is_booked = 1, booked_claim_id = ? WHERE slot_id = ?",
                (claim_id, slot_id),
            )
            conn.execute(
                "UPDATE claims SET status = 'surveyor_assigned', assigned_surveyor_id = ? WHERE claim_id = ?",
                (slot["surveyor_name"], claim_id),
            )
            conn.execute(
                "INSERT INTO claim_events (claim_id, status, notes, actor) VALUES (?, 'surveyor_assigned', ?, 'agent_ai')",
                (claim_id, f"Surveyor {slot['surveyor_name']} booked for {slot['slot_date']} {slot['slot_window']}."),
            )
        _create_mock_sms(
            state,
            phone,
            f"[MOCK SMS] Bima Saathi: Surveyor {slot['surveyor_name']} booked on {slot['slot_date']} ({slot['slot_window']}) for claim {claim_id}.",
            "surveyor_booked",
        )
        state.undo_stack.append(
            UndoableAction(
                action_type="book_surveyor_slot",
                target_id=slot_id,
                created_ts=time.time(),
                rollback_meta={"claim_id": claim_id},
            )
        )
        write_audit_log(
            state, "confirm_action", "confirmed", target_id=slot_id, details={"claim_id": claim_id}
        )
        return {
            "ok": True,
            "action_type": atype,
            "slot_id": slot_id,
            "claim_id": claim_id,
            "surveyor_name": slot["surveyor_name"],
            "slot_date": slot["slot_date"],
            "slot_window": slot["slot_window"],
            "sms_sent_mock": True,
        }

    if atype == "send_renewal_link":
        pol_num = str(params.get("policy_number", "")).strip().upper()
        pay_id = f"PAY-{uuid.uuid4().hex[:8].upper()}"
        link = f"https://mock-pay.bima-saathi.local/{pay_id}"
        with db_session(state.db_path) as conn:
            pol = conn.execute(
                "SELECT annual_premium_inr, ncb_percent FROM policies WHERE UPPER(policy_number) = ?",
                (pol_num,),
            ).fetchone()
            amt = float(pol["annual_premium_inr"]) if pol else 0.0
            conn.execute(
                """
                INSERT INTO payments (payment_id, policy_number, customer_id, amount_inr, payment_type, payment_link, status)
                VALUES (?, ?, ?, ?, 'renewal_link_sent', ?, 'pending')
                """,
                (pay_id, pol_num, state.verified_customer_id, amt, link),
            )
        _create_mock_sms(
            state,
            phone,
            f"[MOCK SMS] Bima Saathi: Renew {mask_policy_number(pol_num)} securely at {link}",
            "renewal_link",
        )
        state.undo_stack.append(
            UndoableAction(action_type="send_renewal_link", target_id=pay_id, created_ts=time.time())
        )
        write_audit_log(
            state, "confirm_action", "confirmed", target_id=pay_id, details={"policy_number": pol_num}
        )
        return {
            "ok": True,
            "action_type": atype,
            "payment_id": pay_id,
            "payment_link": link,
            "sms_sent_mock": True,
        }

    if atype == "send_document_email":
        pol_num = str(
            params.get("policy_number") or state.verified_policy_number or ""
        ).strip().upper()
        doc_type = str(params.get("document_type") or "renewal_quote").strip().lower()
        recipient = str(
            params.get("recipient_email")
            or state.verified_customer_email
            or "customer@example.com"
        ).strip()
        email_res = send_document_via_gmail(
            db_path=state.db_path,
            customer_id=state.verified_customer_id or "",
            policy_number=pol_num,
            document_type=doc_type,
            recipient_email=recipient,
        )
        _create_mock_sms(
            state,
            phone,
            f"[MOCK SMS] Bima Saathi: {doc_type.replace('_', ' ').title()} emailed to {email_res['recipient_masked']} ({email_res['email_id']}).",
            "document_email",
        )
        state.undo_stack.append(
            UndoableAction(
                action_type="send_document_email",
                target_id=email_res["email_id"],
                created_ts=time.time(),
            )
        )
        write_audit_log(
            state,
            "confirm_action",
            "confirmed",
            target_id=email_res["email_id"],
            details={
                "policy_number": pol_num,
                "document_type": doc_type,
                "delivery_mode": email_res["delivery_mode"],
            },
        )
        return {
            "ok": True,
            "action_type": atype,
            "sms_sent_mock": True,
            **email_res,
        }

    if atype == "update_contact_number":
        new_phone = str(params.get("new_phone", "")).strip()
        old_phone = phone
        with db_session(state.db_path) as conn:
            conn.execute(
                "UPDATE customers SET phone = ? WHERE customer_id = ?",
                (new_phone, state.verified_customer_id),
            )
        _create_mock_sms(
            state,
            new_phone,
            "[MOCK SMS] Bima Saathi: Your registered mobile number has been updated.",
            "contact_update",
        )
        state.undo_stack.append(
            UndoableAction(
                action_type="update_contact_number",
                target_id=state.verified_customer_id or "",
                created_ts=time.time(),
                rollback_meta={"old_phone": old_phone},
            )
        )
        write_audit_log(
            state,
            "confirm_action",
            "confirmed",
            target_id=state.verified_customer_id,
            details={"new_phone": new_phone},
        )
        return {
            "ok": True,
            "action_type": atype,
            "phone_masked": mask_phone(new_phone),
            "sms_sent_mock": True,
        }

    if atype == "request_callback":
        tid = f"CBK-{uuid.uuid4().hex[:8].upper()}"
        with db_session(state.db_path) as conn:
            conn.execute(
                """
                INSERT INTO tickets (ticket_id, customer_id, policy_number, category, subject, description, priority, status, is_synthetic)
                VALUES (?, ?, ?, 'callback', 'Requested Advisor Callback', ?, 'medium', 'open', 0)
                """,
                (tid, state.verified_customer_id, params.get("policy_number"), str(params)),
            )
        _create_mock_sms(
            state,
            phone,
            f"[MOCK SMS] Bima Saathi: Callback {tid} scheduled for {params.get('preferred_time', 'shortly')}.",
            "callback",
        )
        state.undo_stack.append(
            UndoableAction(action_type="request_callback", target_id=tid, created_ts=time.time())
        )
        write_audit_log(state, "confirm_action", "confirmed", target_id=tid, details=params)
        return {"ok": True, "action_type": atype, "ticket_id": tid, "sms_sent_mock": True}

    # raise_ticket
    tid = f"TKT-{uuid.uuid4().hex[:8].upper()}"
    with db_session(state.db_path) as conn:
        conn.execute(
            """
            INSERT INTO tickets (ticket_id, customer_id, policy_number, category, subject, description, priority, status, is_synthetic)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'open', 0)
            """,
            (
                tid,
                state.verified_customer_id,
                params.get("policy_number"),
                params.get("category", "general"),
                params.get("subject", "Support Ticket"),
                params.get("description", "Raised via voice agent"),
                params.get("priority", "medium"),
            ),
        )
    _create_mock_sms(
        state,
        phone,
        f"[MOCK SMS] Bima Saathi: Support ticket {tid} raised. Our team will update you within 48h.",
        "ticket_raised",
    )
    state.undo_stack.append(
        UndoableAction(action_type="raise_ticket", target_id=tid, created_ts=time.time())
    )
    write_audit_log(state, "confirm_action", "confirmed", target_id=tid, details=params)
    return {"ok": True, "action_type": atype, "ticket_id": tid, "sms_sent_mock": True}


def undo_last_action(
    state: CallSessionState, now_ts: float | None = None
) -> dict[str, Any]:
    if not state.undo_stack:
        return {"ok": False, "error": "NOTHING_TO_UNDO"}

    action = state.undo_stack[-1]
    now = now_ts if now_ts is not None else time.time()
    elapsed = now - action.created_ts
    if elapsed > UNDO_WINDOW_SECONDS:
        return {
            "ok": False,
            "error": "UNDO_WINDOW_EXPIRED",
            "elapsed_seconds": round(elapsed, 1),
        }

    state.undo_stack.pop()
    with db_session(state.db_path) as conn:
        if action.action_type == "book_surveyor_slot":
            conn.execute(
                "UPDATE surveyor_slots SET is_booked = 0, booked_claim_id = NULL WHERE slot_id = ?",
                (action.target_id,),
            )
            cid = action.rollback_meta.get("claim_id")
            if cid:
                conn.execute(
                    "UPDATE claims SET status = 'registered', assigned_surveyor_id = NULL WHERE claim_id = ?",
                    (cid,),
                )
        elif action.action_type == "create_claim":
            conn.execute(
                "UPDATE claims SET status = 'cancelled' WHERE claim_id = ?",
                (action.target_id,),
            )
        elif action.action_type in {"raise_ticket", "request_callback"}:
            conn.execute(
                "UPDATE tickets SET status = 'cancelled' WHERE ticket_id = ?",
                (action.target_id,),
            )
        elif action.action_type == "send_document_email":
            conn.execute(
                "UPDATE email_log SET status = 'retracted' WHERE email_id = ?",
                (action.target_id,),
            )
        elif action.action_type == "update_contact_number":
            old_phone = action.rollback_meta.get("old_phone")
            if old_phone and state.verified_customer_id:
                conn.execute(
                    "UPDATE customers SET phone = ? WHERE customer_id = ?",
                    (old_phone, state.verified_customer_id),
                )

    write_audit_log(
        state,
        "undo_last_action",
        "undone",
        target_id=action.target_id,
        details={"undone_action": action.action_type},
    )
    return {"ok": True, "undone_action": action.action_type, "target_id": action.target_id}


def escalate_to_human(
    state: CallSessionState, reason: str, urgency: str = "high"
) -> dict[str, Any]:
    state.escalated = True
    urg = urgency if urgency in {"low", "medium", "high", "critical"} else "high"
    handoff_id = f"HND-{uuid.uuid4().hex[:8].upper()}"
    pol = next(iter(state.verified_policy_numbers), None)
    steps = [
        "Acknowledge caller emotion and confirm no need to repeat details",
        f"Review escalation trigger: {reason}",
        "Confirm policy status and next resolution SLA with caller",
    ]
    if "lapsed" in reason.lower():
        steps.insert(0, "Check 30-day grace period / break-in renewal option")
    if "injur" in reason.lower() or "hospital" in reason.lower():
        steps.insert(0, "Prioritize emergency TPA / FIR assistance immediately")

    ai_summary = (
        f"AI Summary for call {state.call_id}: Escalated due to '{reason}'. "
        f"Verified customer: {state.verified_customer_id or 'unverified'}, "
        f"policy: {mask_policy_number(pol) if pol else 'N/A'}."
    )
    with db_session(state.db_path) as conn:
        conn.execute(
            """
            INSERT INTO handoffs
            (handoff_id, call_id, customer_id, policy_number, reason, urgency, ai_summary, suggested_next_steps_json, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'queued')
            """,
            (
                handoff_id,
                state.call_id,
                state.verified_customer_id,
                pol,
                reason,
                urg,
                ai_summary,
                json.dumps(steps),
            ),
        )
    write_audit_log(
        state,
        "escalate_to_human",
        "queued",
        target_id=handoff_id,
        details={"reason": reason, "urgency": urg},
    )
    return {
        "ok": True,
        "handoff_id": handoff_id,
        "status": "queued",
        "urgency": urg,
        "ai_summary": ai_summary,
        "suggested_next_steps": steps,
    }
