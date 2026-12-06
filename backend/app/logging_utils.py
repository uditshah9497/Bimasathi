"""Structured logging and PII masking helpers."""

from __future__ import annotations

import logging
import re
from typing import Any

_PHONE_TEXT_RE = re.compile(r"(\+?91[\s-]?)?([6-9]\d{5})(\d{4})\b")
_POLICY_RE = re.compile(r"\b(BS-[A-Z]{2,4})-(\d{4})-(\d{2})(\d{2})\b")


def get_logger(name: str) -> logging.Logger:
    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
    return logging.getLogger(name)


def mask_phone(phone: str | None) -> str:
    if not phone:
        return "***"
    digits = re.sub(r"\D", "", str(phone))
    if len(digits) >= 10:
        last4 = digits[-4:]
        if str(phone).startswith("+91") or len(digits) == 12:
            return f"+91-XXXXXX{last4}"
        return f"XXXXXX{last4}"
    if len(digits) >= 4:
        return "****" + digits[-4:]
    return "***"


def mask_policy_number(policy: str | None) -> str:
    if not policy:
        return "***"
    s = str(policy).strip()
    m = _POLICY_RE.match(s)
    if m:
        return f"{m.group(1)}****{m.group(4)}"
    if len(s) > 4:
        return s[:4] + "****" + s[-2:]
    return "****"


def mask_email(email: str | None) -> str:
    if not email or "@" not in str(email):
        return "***"
    local, domain = str(email).strip().split("@", 1)
    if len(local) <= 2:
        return f"**@{domain}"
    return f"{local[:2]}****@{domain}"


def mask_pii_text(text: str) -> str:
    """Mask phone numbers and policy numbers in arbitrary log text."""
    out = _PHONE_TEXT_RE.sub(lambda m: f"+91-XXXXXX{m.group(3)}", text)
    out = _POLICY_RE.sub(lambda m: f"{m.group(1)}****{m.group(4)}", out)
    return out


def mask_dict(data: dict[str, Any]) -> dict[str, Any]:
    masked: dict[str, Any] = {}
    for k, v in data.items():
        kl = k.lower()
        if isinstance(v, dict):
            masked[k] = mask_dict(v)
        elif "otp" in kl or "dob" in kl or "aadhaar" in kl or "pan" in kl:
            masked[k] = "***"
        elif "email" in kl:
            masked[k] = mask_email(str(v) if v is not None else None)
        elif "phone" in kl or "mobile" in kl:
            masked[k] = mask_phone(str(v) if v is not None else None)
        elif "policy" in kl and isinstance(v, str) and v.startswith("BS-"):
            masked[k] = mask_policy_number(v)
        elif isinstance(v, str):
            masked[k] = mask_pii_text(v)
        else:
            masked[k] = v
    return masked
