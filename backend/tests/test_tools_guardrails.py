"""Unit tests for Bima Saathi tools, two-phase write flow, and server-side guardrails."""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from backend.app.db.database import db_session
from backend.app.db.seed import seed_database
from backend.app.tools.guardrails import CallSessionState
from backend.app.tools.read_tools import (
    check_claim_status,
    get_policy,
    get_renewal_quote,
    list_surveyor_slots,
    verify_customer,
)
from backend.app.tools.registry import execute_tool_call
from backend.app.tools.write_tools import (
    confirm_action,
    escalate_to_human,
    propose_action,
    undo_last_action,
)


@pytest.fixture()
def seeded_session(tmp_path: Path) -> CallSessionState:
    db_file = tmp_path / "test_bima.db"
    seed_database(db_path=db_file, reset=True)
    return CallSessionState(call_id="CALL-TEST-001", db_path=db_file)


def test_identity_verification_gate_blocks_unverified_reads_and_writes(
    seeded_session: CallSessionState,
) -> None:
    res_pol = get_policy(seeded_session, "BS-MOT-2025-1001")
    assert res_pol["ok"] is False
    assert res_pol["error"] == "IDENTITY_NOT_VERIFIED"

    res_clm = check_claim_status(seeded_session, "CLM-2026-8801")
    assert res_clm["ok"] is False
    assert res_clm["error"] == "IDENTITY_NOT_VERIFIED"

    res_ren = get_renewal_quote(seeded_session, "BS-MOT-2025-1001")
    assert res_ren["ok"] is False
    assert res_ren["error"] == "IDENTITY_NOT_VERIFIED"

    res_prop = propose_action(
        seeded_session,
        "create_claim",
        {"policy_number": "BS-MOT-2025-1001", "incident_date": "2026-11-30"},
    )
    assert res_prop["ok"] is False
    assert res_prop["error"] == "IDENTITY_NOT_VERIFIED"


def test_verify_customer_success_and_3_strike_escalation(
    seeded_session: CallSessionState,
) -> None:
    # 3 failed attempts trigger should_escalate=True
    for attempt in range(1, 4):
        bad = verify_customer(seeded_session, "BS-MOT-2025-1001", dob_year=1900)
        assert bad["verified"] is False
        assert bad["failed_attempts"] == attempt
        assert bad["should_escalate"] is (attempt >= 3)

    # Valid OTP resets counter and unlocks policy access
    good = verify_customer(seeded_session, "BS-MOT-2025-1001", otp="4829")
    assert good["ok"] is True
    assert good["verified"] is True
    assert seeded_session.failed_understandings == 0

    pol = get_policy(seeded_session, "BS-MOT-2025-1001")
    assert pol["ok"] is True
    assert "engine_protect" in pol["addons"]


def test_two_phase_propose_confirm_and_single_use_token(
    seeded_session: CallSessionState,
) -> None:
    verify_customer(seeded_session, "BS-MOT-2025-1001", dob_year=1982)

    # Confirm without propose must fail
    no_prop = confirm_action(seeded_session, "ACT-FAKE1234")
    assert no_prop["ok"] is False
    assert no_prop["error"] == "INVALID_OR_MISSING_PROPOSAL_TOKEN"

    # Propose then confirm creates claim
    prop = propose_action(
        seeded_session,
        "create_claim",
        {
            "policy_number": "BS-MOT-2025-1001",
            "incident_date": "2026-11-29",
            "incident_type": "hydrostatic_engine_lock",
            "description": "Water entered engine near SG Highway underpass.",
            "city": "Ahmedabad",
            "estimated_amount_inr": 42000,
            "severity": "medium",
        },
    )
    assert prop["ok"] is True
    assert prop["requires_caller_confirmation"] is True
    token = prop["token"]

    conf = confirm_action(seeded_session, token)
    assert conf["ok"] is True
    assert conf["status"] == "registered"
    assert conf["requires_human_approval"] is False
    assert conf["sms_sent_mock"] is True

    # Token cannot be replayed
    replay = confirm_action(seeded_session, token)
    assert replay["ok"] is False
    assert replay["error"] == "INVALID_OR_MISSING_PROPOSAL_TOKEN"


def test_duplicate_claim_detection(seeded_session: CallSessionState) -> None:
    verify_customer(seeded_session, "BS-MOT-2025-4004", dob_year=1987)
    existing = check_claim_status(seeded_session, "CLM-2026-8801")
    assert existing["ok"] is True

    dup = propose_action(
        seeded_session,
        "create_claim",
        {
            "policy_number": "BS-MOT-2025-4004",
            "incident_date": existing["incident_date"],
            "incident_type": "rear_bumper_collision",
            "city": "Jaipur",
            "estimated_amount_inr": 25000,
            "severity": "low",
        },
    )
    assert dup["ok"] is False
    assert dup["error"] == "DUPLICATE_CLAIM"
    assert dup["existing_claim_id"] == "CLM-2026-8801"


def test_lapsed_policy_blocks_claim_and_allows_renewal_link(
    seeded_session: CallSessionState,
) -> None:
    verify_customer(seeded_session, "BS-TW-2024-3003", dob_year=1978)

    blocked = propose_action(
        seeded_session,
        "create_claim",
        {
            "policy_number": "BS-TW-2024-3003",
            "incident_date": "2026-11-28",
            "incident_type": "skid_accident",
            "city": "Rajkot",
            "estimated_amount_inr": 6500,
            "severity": "low",
        },
    )
    assert blocked["ok"] is False
    assert blocked["error"] == "POLICY_LAPSED"
    assert blocked["offer_renewal"] is True

    quote = get_renewal_quote(seeded_session, "BS-TW-2024-3003")
    assert quote["ok"] is True
    assert quote["break_in_inspection_fee_inr"] == 250.0

    prop_ren = propose_action(
        seeded_session,
        "send_renewal_link",
        {"policy_number": "BS-TW-2024-3003"},
    )
    assert prop_ren["ok"] is True
    conf_ren = confirm_action(seeded_session, prop_ren["token"])
    assert conf_ren["ok"] is True
    assert conf_ren["payment_link"].startswith("https://mock-pay.bima-saathi.local/")


def test_high_value_claim_forces_human_approval(
    seeded_session: CallSessionState,
) -> None:
    verify_customer(seeded_session, "BS-MOT-2025-1001", otp="4829")
    prop = propose_action(
        seeded_session,
        "create_claim",
        {
            "policy_number": "BS-MOT-2025-1001",
            "incident_date": "2026-11-30",
            "incident_type": "highway_collision",
            "city": "Ahmedabad",
            "estimated_amount_inr": 150000,
            "severity": "high",
        },
    )
    assert prop["ok"] is True
    assert "supervisor approval" in prop["summary"].lower()

    conf = confirm_action(seeded_session, prop["token"])
    assert conf["ok"] is True
    assert conf["status"] == "pending_approval"
    assert conf["requires_human_approval"] is True

    with db_session(seeded_session.db_path) as conn:
        handoff = conn.execute(
            "SELECT * FROM handoffs WHERE call_id = ?", (seeded_session.call_id,)
        ).fetchone()
        assert handoff is not None
        assert handoff["status"] == "queued"


def test_surveyor_booking_and_undo_within_and_after_2_min_window(
    seeded_session: CallSessionState,
) -> None:
    verify_customer(seeded_session, "BS-MOT-2025-1001", dob_year=1982)
    prop_c = propose_action(
        seeded_session,
        "create_claim",
        {
            "policy_number": "BS-MOT-2025-1001",
            "incident_date": "2026-11-27",
            "incident_type": "side_impact",
            "city": "Ahmedabad",
            "estimated_amount_inr": 32000,
            "severity": "medium",
        },
    )
    claim_res = confirm_action(seeded_session, prop_c["token"])
    claim_id = claim_res["claim_id"]

    slots = list_surveyor_slots(seeded_session, "Ahmedabad")
    assert slots["ok"] is True and len(slots["slots"]) > 0
    slot_id = slots["slots"][0]["slot_id"]

    prop_s = propose_action(
        seeded_session,
        "book_surveyor_slot",
        {"claim_id": claim_id, "slot_id": slot_id},
    )
    book_res = confirm_action(seeded_session, prop_s["token"])
    assert book_res["ok"] is True
    assert book_res["slot_id"] == slot_id

    # Undo booking immediately (within 2 minutes)
    undone = undo_last_action(seeded_session)
    assert undone["ok"] is True
    assert undone["undone_action"] == "book_surveyor_slot"

    # Simulate 2-minute window expiry for remaining create_claim action
    expired_ts = time.time() + 125
    expired = undo_last_action(seeded_session, now_ts=expired_ts)
    assert expired["ok"] is False
    assert expired["error"] == "UNDO_WINDOW_EXPIRED"


def test_audit_log_records_masked_pii_and_escalation(
    seeded_session: CallSessionState,
) -> None:
    verify_customer(seeded_session, "BS-MOT-2025-1001", otp="4829")
    res_prop, dur_ms = execute_tool_call(
        seeded_session,
        "propose_action",
        {
            "action_type": "update_contact_number",
            "params": {"policy_number": "BS-MOT-2025-1001", "new_phone": "+919900112233"},
        },
    )
    assert res_prop["ok"] is True
    assert dur_ms < 300.0
    conf = confirm_action(seeded_session, res_prop["token"])
    assert conf["ok"] is True
    assert conf["phone_masked"].endswith("2233")

    esc = escalate_to_human(seeded_session, "Caller requested human advisor", "high")
    assert esc["ok"] is True
    assert esc["status"] == "queued"

    with db_session(seeded_session.db_path) as conn:
        audits = conn.execute(
            "SELECT * FROM audit_log WHERE call_id = ?", (seeded_session.call_id,)
        ).fetchall()
        assert len(audits) >= 4
        raw_blob = json.dumps([dict(a) for a in audits])
        assert "+919900112233" not in raw_blob
        assert "4829" not in raw_blob


def test_session_memory_and_gmail_document_sharing_with_undo(
    seeded_session: CallSessionState,
) -> None:
    ver = verify_customer(seeded_session, "BS-MOT-2025-1001", dob_year=1982)
    assert ver["ok"] is True
    assert seeded_session.verified_policy_number == "BS-MOT-2025-1001"
    assert seeded_session.verified_dob_year == 1982
    assert "BS-MOT-2025-1001" in ver["session_memory"]

    # Subsequent reads omit policy_number and use remembered policy
    pol = get_policy(seeded_session)
    assert pol["ok"] is True
    assert pol["policy_number"] == "BS-MOT-2025-1001"

    quote = get_renewal_quote(seeded_session)
    assert quote["ok"] is True
    assert quote["total_payable_inr"] > 0

    # Propose -> read-back -> confirm -> execute -> notify (Gmail + SMS) -> undo
    prop = propose_action(
        seeded_session,
        "send_document_email",
        {"document_type": "renewal_quote"},
    )
    assert prop["ok"] is True
    assert "renewal quote" in prop["summary"].lower()

    conf = confirm_action(seeded_session, prop["token"])
    assert conf["ok"] is True
    assert conf["sms_sent_mock"] is True
    assert conf["email_id"].startswith("EML-")
    assert conf["delivery_mode"] in {"mock_gmail_outbox", "gmail_smtp"}

    undone = undo_last_action(seeded_session)
    assert undone["ok"] is True
    assert undone["undone_action"] == "send_document_email"

    with db_session(seeded_session.db_path) as conn:
        row = conn.execute(
            "SELECT status FROM email_log WHERE email_id = ?", (conf["email_id"],)
        ).fetchone()
        assert row is not None and row["status"] == "retracted"
