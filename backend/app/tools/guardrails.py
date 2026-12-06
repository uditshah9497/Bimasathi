"""Server-side guardrails and per-call state tracking."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from backend.app.db.database import db_session
from backend.app.logging_utils import mask_dict

CLAIM_APPROVAL_THRESHOLD_INR = 100_000.0
MAX_FAILED_UNDERSTANDINGS = 3
UNDO_WINDOW_SECONDS = 120.0


@dataclass
class PendingProposal:
    token: str
    action_type: str
    params: dict[str, Any]
    summary: str
    created_ts: float


@dataclass
class UndoableAction:
    action_type: str
    target_id: str
    created_ts: float
    rollback_meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class CallSessionState:
    call_id: str
    db_path: Path | None = None
    verified_customer_id: str | None = None
    verified_customer_name: str | None = None
    verified_customer_email: str | None = None
    verified_dob_year: int | None = None
    verified_policy_number: str | None = None
    verified_policy_numbers: set[str] = field(default_factory=set)
    failed_attempts: int = 0
    failed_understandings: int = 0
    escalated: bool = False
    pending_proposals: dict[str, PendingProposal] = field(default_factory=dict)
    undo_stack: list[UndoableAction] = field(default_factory=list)
    latest_damage_assessment: dict[str, Any] | None = None

    def is_verified(self) -> bool:
        return self.verified_customer_id is not None

    def memory_banner(self) -> str:
        if not self.is_verified():
            return ""
        return (
            f"VERIFIED CALLER MEMORY (persist for entire call — DO NOT re-ask): "
            f"customer_id={self.verified_customer_id}, name={self.verified_customer_name}, "
            f"policy_number={self.verified_policy_number}, dob_year={self.verified_dob_year}, "
            f"email={self.verified_customer_email or 'on-file'}."
        )

    def record_failed_verification(self) -> int:
        self.failed_attempts += 1
        self.failed_understandings += 1
        return self.failed_attempts

    def reset_failures(self) -> None:
        self.failed_attempts = 0
        self.failed_understandings = 0

    def record_clarification_failure(self, guessed_text: str) -> dict[str, Any]:
        self.failed_understandings += 1
        if self.failed_understandings >= MAX_FAILED_UNDERSTANDINGS:
            return {
                "ok": False,
                "should_escalate": True,
                "failed_understandings": self.failed_understandings,
                "message": "Max 3 failed clarifications reached. Escalating to human agent.",
            }
        return {
            "ok": True,
            "should_escalate": False,
            "failed_understandings": self.failed_understandings,
            "suggestion": f"Did you mean {guessed_text}?",
        }


def write_audit_log(
    state: CallSessionState,
    action_type: str,
    status: str,
    target_id: str | None = None,
    details: dict[str, Any] | None = None,
    actor: str = "agent_ai",
) -> None:
    masked = mask_dict(details or {})
    with db_session(state.db_path) as conn:
        conn.execute(
            """
            INSERT INTO audit_log (call_id, actor, action_type, target_id, details_masked_json, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (state.call_id, actor, action_type, target_id, json.dumps(masked), status),
        )
