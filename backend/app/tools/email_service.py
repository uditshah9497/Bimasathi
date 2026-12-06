"""Gmail SMTP & mock outbox document delivery service for Bima Saathi."""

from __future__ import annotations

import json
import smtplib
import uuid
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from backend.app.config import get_settings
from backend.app.db.database import db_session
from backend.app.logging_utils import get_logger, mask_email

logger = get_logger(__name__)

VALID_DOCUMENT_TYPES = {
    "renewal_quote",
    "policy_schedule",
    "claim_checklist",
    "cashless_form",
    "claim_summary",
}


def render_document_email(
    db_path: Path | None,
    customer_id: str,
    policy_number: str,
    document_type: str,
) -> tuple[str, str]:
    """Generate email subject and body from SQLite records."""
    doc_type = document_type if document_type in VALID_DOCUMENT_TYPES else "policy_schedule"
    with db_session(db_path) as conn:
        cust = conn.execute(
            "SELECT * FROM customers WHERE customer_id = ?", (customer_id,)
        ).fetchone()
        pol = conn.execute(
            "SELECT * FROM policies WHERE UPPER(policy_number) = ?",
            (policy_number.upper(),),
        ).fetchone()
        claims = conn.execute(
            "SELECT * FROM claims WHERE UPPER(policy_number) = ? ORDER BY created_at DESC LIMIT 3",
            (policy_number.upper(),),
        ).fetchall()

    cname = cust["full_name"] if cust else "Valued Policyholder"
    plan = pol["plan_name"] if pol else "Bima Saathi Policy"
    status = pol["status"] if pol else "active"
    sum_ins = f"INR {pol['sum_insured_inr']:,.0f}" if pol else "N/A"
    premium = float(pol["annual_premium_inr"]) if pol else 0.0
    ncb = int(pol["ncb_percent"]) if pol else 0
    renewal_date = pol["renewal_date"] if pol else "N/A"
    addons = ", ".join(json.loads(pol["addons_json"])) if pol else "None"

    if doc_type == "renewal_quote":
        break_in = (
            250.0
            if pol and status == "lapsed" and pol["product_type"] == "two_wheeler"
            else (500.0 if pol and status == "lapsed" else 0.0)
        )
        discount = round(premium * (ncb / 100.0), 2)
        payable = round(premium - discount + break_in, 2)
        subject = f"Bima Saathi Renewal Quote — {policy_number}"
        body = (
            f"Namaste {cname},\n\n"
            f"Here is your renewal quote for {plan} ({policy_number}):\n"
            f"- Policy Status: {status.upper()}\n"
            f"- Base Annual Premium: INR {premium:,.2f}\n"
            f"- No-Claim Bonus ({ncb}%): -INR {discount:,.2f}\n"
            f"- Break-in Inspection Fee: INR {break_in:,.2f}\n"
            f"- Total Payable: INR {payable:,.2f}\n"
            f"- Renewal Due Date: {renewal_date}\n"
            f"- Mock Payment Link: https://mock-pay.bima-saathi.local/{policy_number}\n\n"
            f"Warm regards,\nBima Saathi Support (Synthetic Demo)"
        )
    elif doc_type == "claim_checklist":
        subject = f"Bima Saathi Claim Documents Checklist — {policy_number}"
        body = (
            f"Namaste {cname},\n\n"
            f"Claim Documents Checklist (Clause DOC-CHK-01) for {policy_number}:\n"
            f"1. Duly signed Claim Form\n"
            f"2. Policy Schedule Copy\n"
            f"3. Valid Driving Licence (Motor) / Photo ID (Health)\n"
            f"4. Vehicle RC Copy (Motor) or Hospital Admission Notes (Health)\n"
            f"5. Original Repair Estimate / Final Hospital Itemized Bills\n"
            f"6. Police FIR Copy (mandatory for theft, fire, or third-party injury)\n\n"
            f"Warm regards,\nBima Saathi Support (Synthetic Demo)"
        )
    elif doc_type == "cashless_form":
        subject = f"Bima Saathi Cashless TPA Pre-Authorisation Guide — {policy_number}"
        body = (
            f"Namaste {cname},\n\n"
            f"Cashless Hospitalisation Process (Clauses HLT-CASH-01 & HLT-PREAUTH-02):\n"
            f"- Planned admission: notify network hospital TPA desk 48 hrs before admission.\n"
            f"- Emergency admission: notify within 24 hrs (TPA initial approval in 30 mins).\n"
            f"- Attach photo ID, policy number {policy_number}, doctor advice, and test reports.\n\n"
            f"Warm regards,\nBima Saathi Support (Synthetic Demo)"
        )
    elif doc_type == "claim_summary":
        claim_lines = [
            f"- {c['claim_id']}: {c['incident_type']} ({c['incident_date']}) | Status: {c['status']} | Est: INR {c['estimated_amount_inr']:,.0f}"
            for c in claims
        ] or ["- No claims recorded on this policy yet."]
        subject = f"Bima Saathi Claim Status Summary — {policy_number}"
        body = (
            f"Namaste {cname},\n\n"
            f"Latest claim records for policy {policy_number}:\n"
            + "\n".join(claim_lines)
            + "\n\nWarm regards,\nBima Saathi Support (Synthetic Demo)"
        )
    else:
        subject = f"Bima Saathi Policy Schedule — {policy_number}"
        body = (
            f"Namaste {cname},\n\n"
            f"Policy Schedule Summary:\n"
            f"- Policy Number: {policy_number}\n"
            f"- Plan: {plan} ({status.upper()})\n"
            f"- Sum Insured: {sum_ins}\n"
            f"- Active Add-ons: {addons}\n"
            f"- NCB Discount: {ncb}%\n"
            f"- Renewal Date: {renewal_date}\n\n"
            f"Warm regards,\nBima Saathi Support (Synthetic Demo)"
        )
    return subject, body


def send_document_via_gmail(
    db_path: Path | None,
    customer_id: str,
    policy_number: str,
    document_type: str,
    recipient_email: str,
) -> dict[str, Any]:
    settings = get_settings()
    subject, body = render_document_email(
        db_path=db_path,
        customer_id=customer_id,
        policy_number=policy_number,
        document_type=document_type,
    )
    email_id = f"EML-{uuid.uuid4().hex[:8].upper()}"
    delivery_mode = "mock_gmail_outbox"
    is_mock = 1
    smtp_error: str | None = None

    sender = settings.gmail_sender_email.strip()
    app_pw = settings.gmail_app_password.strip()
    if sender and app_pw:
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = sender
            msg["To"] = recipient_email
            msg.set_content(body)
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as server:
                server.login(sender, app_pw)
                server.send_message(msg)
            delivery_mode = "gmail_smtp"
            is_mock = 0
        except Exception as exc:
            smtp_error = str(exc)
            logger.warning("Gmail SMTP failed (%s); saved to mock outbox.", exc)

    masked_to = mask_email(recipient_email)
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO email_log
            (email_id, customer_id, recipient_masked, subject, document_type, body_preview, delivery_mode, status, is_mock)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'sent', ?)
            """,
            (
                email_id,
                customer_id,
                masked_to,
                subject,
                document_type,
                body[:1200],
                delivery_mode,
                is_mock,
            ),
        )

    res: dict[str, Any] = {
        "email_id": email_id,
        "recipient_masked": masked_to,
        "subject": subject,
        "document_type": document_type,
        "delivery_mode": delivery_mode,
        "is_mock": bool(is_mock),
    }
    if smtp_error:
        res["smtp_fallback_note"] = smtp_error
    return res
