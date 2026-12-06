"""Gemini function declarations and fast synchronous dispatcher."""

from __future__ import annotations

import time
from typing import Any

from google.genai import types

from backend.app.tools import read_tools, write_tools
from backend.app.tools.guardrails import CallSessionState

TOOL_DECLARATIONS: list[types.FunctionDeclaration] = [
    types.FunctionDeclaration(
        name="verify_customer",
        description=(
            "Verify caller identity using policy_number and dob_year OR otp. "
            "Must succeed once before sharing any policy/claim details. Once verified, the backend "
            "remembers policy_number and dob_year for the whole call so you must NOT ask again."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "policy_number": types.Schema(
                    type=types.Type.STRING,
                    description="Policy number, e.g. BS-MOT-2025-1001",
                ),
                "dob_year": types.Schema(
                    type=types.Type.INTEGER,
                    description="4-digit year of birth, e.g. 1982",
                ),
                "otp": types.Schema(
                    type=types.Type.STRING,
                    description="Optional 4-digit verification OTP code",
                ),
            },
            required=["policy_number"],
        ),
    ),
    types.FunctionDeclaration(
        name="get_policy",
        description="Get policy plan, status, sum insured, NCB, add-ons, and renewal date after verification (defaults to verified policy).",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "policy_number": types.Schema(type=types.Type.STRING),
            },
        ),
    ),
    types.FunctionDeclaration(
        name="search_knowledge",
        description=(
            "Search the insurance policy wording, claim SOPs, add-ons, exclusions, and FAQ knowledge base. "
            "Use for ANY policy rule, coverage, waiting period, or SOP question."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "query": types.Schema(
                    type=types.Type.STRING,
                    description="Natural language query in English, Hindi, Hinglish, or Gujarati",
                ),
            },
            required=["query"],
        ),
    ),
    types.FunctionDeclaration(
        name="check_claim_status",
        description="Check current status and event history for an existing claim ID after verification.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "claim_id": types.Schema(
                    type=types.Type.STRING, description="Claim ID such as CLM-2026-8801"
                ),
            },
            required=["claim_id"],
        ),
    ),
    types.FunctionDeclaration(
        name="get_renewal_quote",
        description="Calculate renewal premium quote including NCB discount and break-in fee if lapsed (defaults to verified policy).",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "policy_number": types.Schema(type=types.Type.STRING),
            },
        ),
    ),
    types.FunctionDeclaration(
        name="list_surveyor_slots",
        description="List unbooked surveyor inspection slots for a city and optional YYYY-MM-DD date.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "city": types.Schema(type=types.Type.STRING),
                "date": types.Schema(type=types.Type.STRING, description="Optional YYYY-MM-DD"),
            },
            required=["city"],
        ),
    ),
    types.FunctionDeclaration(
        name="propose_action",
        description=(
            "Step 1 of propose -> read-back -> confirm -> execute -> notify. Returns a human-readable summary "
            "and one-time token. Always read the summary back and get explicit YES before confirm_action."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "action_type": types.Schema(
                    type=types.Type.STRING,
                    enum=[
                        "create_claim",
                        "book_surveyor_slot",
                        "send_renewal_link",
                        "send_document_email",
                        "update_contact_number",
                        "request_callback",
                        "raise_ticket",
                    ],
                ),
                "params": types.Schema(
                    type=types.Type.OBJECT,
                    description=(
                        "Action payload. For create_claim: policy_number, incident_date, incident_type, "
                        "description, city, estimated_amount_inr, severity. For book_surveyor_slot: claim_id, slot_id. "
                        "For send_document_email: document_type (renewal_quote|policy_schedule|claim_checklist|cashless_form|claim_summary), "
                        "optional policy_number and optional recipient_email."
                    ),
                ),
            },
            required=["action_type", "params"],
        ),
    ),
    types.FunctionDeclaration(
        name="confirm_action",
        description="Phase 2 of write action. Executes the proposed action ONLY after caller explicitly confirms YES.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "token": types.Schema(type=types.Type.STRING),
            },
            required=["token"],
        ),
    ),
    types.FunctionDeclaration(
        name="undo_last_action",
        description="Undo the most recently confirmed write action within the 2-minute undo window.",
        parameters=types.Schema(type=types.Type.OBJECT, properties={}, required=[]),
    ),
    types.FunctionDeclaration(
        name="escalate_to_human",
        description=(
            "Transfer call to a human agent with AI summary. Use for injury/hospital emergency, "
            "angry caller, request for human, lapsed policy dispute, legal/fraud, or 3 failed attempts."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "reason": types.Schema(type=types.Type.STRING),
                "urgency": types.Schema(
                    type=types.Type.STRING, enum=["low", "medium", "high", "critical"]
                ),
            },
            required=["reason", "urgency"],
        ),
    ),
]

_DISPATCH = {
    "verify_customer": read_tools.verify_customer,
    "get_policy": read_tools.get_policy,
    "search_knowledge": read_tools.search_knowledge,
    "check_claim_status": read_tools.check_claim_status,
    "get_renewal_quote": read_tools.get_renewal_quote,
    "list_surveyor_slots": read_tools.list_surveyor_slots,
    "propose_action": write_tools.propose_action,
    "confirm_action": write_tools.confirm_action,
    "undo_last_action": write_tools.undo_last_action,
    "escalate_to_human": write_tools.escalate_to_human,
}


def execute_tool_call(
    state: CallSessionState, name: str, args: dict[str, Any]
) -> tuple[dict[str, Any], float]:
    fn = _DISPATCH.get(name)
    if fn is None:
        return {"ok": False, "error": f"UNKNOWN_TOOL: {name}"}, 0.0
    t0 = time.perf_counter()
    try:
        res = fn(state, **args)
    except Exception as exc:
        res = {"ok": False, "error": str(exc)}
    dur_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return res, dur_ms
