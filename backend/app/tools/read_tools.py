"""Read-only insurance system tools & RAG search."""

from __future__ import annotations

import json
from typing import Any

from backend.app.db.database import db_session
from backend.app.kb.vector_store import get_vector_store
from backend.app.logging_utils import mask_email, mask_phone
from backend.app.tools.guardrails import CallSessionState, write_audit_log


def verify_customer(
    state: CallSessionState,
    policy_number: str,
    dob_year: int | None = None,
    otp: str | None = None,
) -> dict[str, Any]:
    """Verify caller identity using policy_number + (dob_year OR otp)."""
    pol_clean = str(policy_number or state.verified_policy_number or "").strip().upper()
    with db_session(state.db_path) as conn:
        row = conn.execute(
            """
            SELECT c.customer_id, c.full_name, c.phone, c.email, c.dob_year, c.otp_code,
                   c.city, c.preferred_language, p.policy_number, p.status AS policy_status
            FROM policies p
            JOIN customers c ON c.customer_id = p.customer_id
            WHERE UPPER(p.policy_number) = ?
            """,
            (pol_clean,),
        ).fetchone()

    matched = False
    if row is not None:
        if dob_year is not None and int(row["dob_year"]) == int(dob_year):
            matched = True
        elif otp is not None and str(row["otp_code"]).strip() == str(otp).strip():
            matched = True
        elif (
            dob_year is None
            and otp is None
            and state.is_verified()
            and row["customer_id"] == state.verified_customer_id
        ):
            matched = True

    if matched and row is not None:
        state.verified_customer_id = row["customer_id"]
        state.verified_customer_name = row["full_name"]
        state.verified_customer_email = row["email"] if "email" in row.keys() else None
        state.verified_dob_year = int(row["dob_year"])
        state.verified_policy_number = row["policy_number"]
        state.verified_policy_numbers.add(row["policy_number"])
        state.reset_failures()
        write_audit_log(
            state,
            "verify_customer",
            "verified",
            target_id=row["customer_id"],
            details={"policy_number": row["policy_number"], "dob_year": dob_year, "otp": otp},
        )
        return {
            "ok": True,
            "verified": True,
            "customer_id": row["customer_id"],
            "customer_name": row["full_name"],
            "city": row["city"],
            "preferred_language": row["preferred_language"],
            "policy_number": row["policy_number"],
            "dob_year_remembered": state.verified_dob_year,
            "policy_status": row["policy_status"],
            "phone_masked": mask_phone(row["phone"]),
            "email_masked": mask_email(state.verified_customer_email),
            "session_memory": state.memory_banner(),
        }

    attempts = state.record_failed_verification()
    write_audit_log(
        state,
        "verify_customer",
        "failed",
        target_id=pol_clean,
        details={"policy_number": pol_clean, "attempt": attempts},
    )
    return {
        "ok": False,
        "verified": False,
        "error": "VERIFICATION_FAILED",
        "failed_attempts": attempts,
        "should_escalate": attempts >= 3,
    }


def get_policy(state: CallSessionState, policy_number: str | None = None) -> dict[str, Any]:
    if not state.is_verified():
        return {"ok": False, "error": "IDENTITY_NOT_VERIFIED"}

    pol_clean = str(policy_number or state.verified_policy_number or "").strip().upper()
    with db_session(state.db_path) as conn:
        row = conn.execute(
            """
            SELECT p.*, c.full_name, c.city
            FROM policies p
            JOIN customers c ON c.customer_id = p.customer_id
            WHERE UPPER(p.policy_number) = ?
            """,
            (pol_clean,),
        ).fetchone()

    if row is None:
        return {"ok": False, "error": "POLICY_NOT_FOUND"}
    if row["customer_id"] != state.verified_customer_id:
        return {"ok": False, "error": "POLICY_OWNERSHIP_MISMATCH"}

    addons = json.loads(row["addons_json"] or "[]")
    clauses = json.loads(row["clauses_json"] or "[]")
    write_audit_log(
        state,
        "get_policy",
        "success",
        target_id=row["policy_number"],
        details={"policy_number": row["policy_number"]},
    )
    return {
        "ok": True,
        "policy_number": row["policy_number"],
        "product_type": row["product_type"],
        "plan_name": row["plan_name"],
        "status": row["status"],
        "vehicle_reg": row["vehicle_reg"],
        "vehicle_model": row["vehicle_model"],
        "sum_insured_inr": row["sum_insured_inr"],
        "annual_premium_inr": row["annual_premium_inr"],
        "ncb_percent": row["ncb_percent"],
        "addons": addons,
        "clauses": clauses,
        "renewal_date": row["renewal_date"],
        "grace_period_end": row["grace_period_end"],
    }


def search_knowledge(state: CallSessionState, query: str) -> dict[str, Any]:
    store = get_vector_store()
    hits = store.search(query, top_k=3)
    write_audit_log(
        state,
        "search_knowledge",
        "success",
        details={"query": query, "hits": len(hits)},
    )
    return {
        "ok": True,
        "query": query,
        "chunks": hits,
    }


def check_claim_status(state: CallSessionState, claim_id: str) -> dict[str, Any]:
    if not state.is_verified():
        return {"ok": False, "error": "IDENTITY_NOT_VERIFIED"}

    cid = str(claim_id or "").strip().upper()
    with db_session(state.db_path) as conn:
        row = conn.execute(
            "SELECT * FROM claims WHERE UPPER(claim_id) = ?", (cid,)
        ).fetchone()
        if row is None:
            return {"ok": False, "error": "CLAIM_NOT_FOUND"}
        if row["customer_id"] != state.verified_customer_id:
            return {"ok": False, "error": "CLAIM_OWNERSHIP_MISMATCH"}
        events = conn.execute(
            "SELECT status, notes, actor, created_at FROM claim_events WHERE claim_id = ? ORDER BY event_id ASC",
            (row["claim_id"],),
        ).fetchall()

    write_audit_log(
        state,
        "check_claim_status",
        "success",
        target_id=row["claim_id"],
        details={"claim_id": row["claim_id"]},
    )
    return {
        "ok": True,
        "claim_id": row["claim_id"],
        "policy_number": row["policy_number"],
        "incident_date": row["incident_date"],
        "incident_type": row["incident_type"],
        "description": row["description"],
        "city": row["city"],
        "estimated_amount_inr": row["estimated_amount_inr"],
        "severity": row["severity"],
        "status": row["status"],
        "requires_human_approval": bool(row["requires_human_approval"]),
        "assigned_surveyor": row["assigned_surveyor_id"],
        "events": [dict(e) for e in events],
    }


def get_renewal_quote(
    state: CallSessionState, policy_number: str | None = None
) -> dict[str, Any]:
    if not state.is_verified():
        return {"ok": False, "error": "IDENTITY_NOT_VERIFIED"}

    pol_clean = str(policy_number or state.verified_policy_number or "").strip().upper()
    with db_session(state.db_path) as conn:
        row = conn.execute(
            "SELECT * FROM policies WHERE UPPER(policy_number) = ?", (pol_clean,)
        ).fetchone()

    if row is None:
        return {"ok": False, "error": "POLICY_NOT_FOUND"}
    if row["customer_id"] != state.verified_customer_id:
        return {"ok": False, "error": "POLICY_OWNERSHIP_MISMATCH"}

    base = float(row["annual_premium_inr"])
    ncb = int(row["ncb_percent"])
    break_in_fee = (
        250.0
        if row["status"] == "lapsed" and row["product_type"] == "two_wheeler"
        else (500.0 if row["status"] == "lapsed" else 0.0)
    )
    discount = round(base * (ncb / 100.0), 2)
    payable = round(base - discount + break_in_fee, 2)

    write_audit_log(
        state,
        "get_renewal_quote",
        "success",
        target_id=row["policy_number"],
        details={"policy_number": row["policy_number"], "quoted_inr": payable},
    )
    return {
        "ok": True,
        "policy_number": row["policy_number"],
        "policy_status": row["status"],
        "annual_premium_inr": base,
        "ncb_percent": ncb,
        "ncb_discount_inr": discount,
        "break_in_inspection_fee_inr": break_in_fee,
        "total_payable_inr": payable,
        "renewal_date": row["renewal_date"],
        "grace_period_end": row["grace_period_end"],
    }


def list_surveyor_slots(
    state: CallSessionState, city: str, date: str | None = None
) -> dict[str, Any]:
    city_clean = str(city or "").strip()
    with db_session(state.db_path) as conn:
        if date:
            rows = conn.execute(
                """
                SELECT slot_id, city, surveyor_name, slot_date, slot_window
                FROM surveyor_slots
                WHERE LOWER(city) = LOWER(?) AND slot_date = ? AND is_booked = 0
                ORDER BY slot_date ASC, slot_window ASC
                LIMIT 6
                """,
                (city_clean, date),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT slot_id, city, surveyor_name, slot_date, slot_window
                FROM surveyor_slots
                WHERE LOWER(city) = LOWER(?) AND is_booked = 0
                ORDER BY slot_date ASC, slot_window ASC
                LIMIT 6
                """,
                (city_clean,),
            ).fetchall()

    return {
        "ok": True,
        "city": city_clean,
        "date": date,
        "slots": [dict(r) for r in rows],
    }
