"""Synthetic mock insurance database seeder.

All customers, policies, claims, calls, and SMS records seeded here are
100% synthetic mock data created for the Bima Saathi hackathon prototype.
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.app.config import get_settings
from backend.app.db.database import db_session, get_db_path, init_schema
from backend.app.logging_utils import get_logger, mask_phone

logger = get_logger(__name__)


CUSTOMERS = [
    {
        "customer_id": "CUST-001",
        "full_name": "Rameshbhai Patel",
        "phone": "+919825011223",
        "email": "ramesh.patel@example.com",
        "dob_year": 1982,
        "otp_code": "4829",
        "city": "Ahmedabad",
        "state": "Gujarat",
        "preferred_language": "gujarati",
    },
    {
        "customer_id": "CUST-002",
        "full_name": "Priya Deshmukh",
        "phone": "+919822044556",
        "email": "priya.deshmukh@example.com",
        "dob_year": 1990,
        "otp_code": "7314",
        "city": "Pune",
        "state": "Maharashtra",
        "preferred_language": "hinglish",
    },
    {
        "customer_id": "CUST-003",
        "full_name": "Mahesh Jadeja",
        "phone": "+919898133445",
        "email": "mahesh.jadeja@example.com",
        "dob_year": 1978,
        "otp_code": "5501",
        "city": "Rajkot",
        "state": "Gujarat",
        "preferred_language": "gujarati",
    },
    {
        "customer_id": "CUST-004",
        "full_name": "Sunita Sharma",
        "phone": "+919829077889",
        "email": "sunita.sharma@example.com",
        "dob_year": 1987,
        "otp_code": "9162",
        "city": "Jaipur",
        "state": "Rajasthan",
        "preferred_language": "hindi",
    },
    {
        "customer_id": "CUST-005",
        "full_name": "Kiranbhai Shah",
        "phone": "+919879566778",
        "email": "kiran.shah@example.com",
        "dob_year": 1985,
        "otp_code": "2640",
        "city": "Surat",
        "state": "Gujarat",
        "preferred_language": "gujarati",
    },
    {
        "customer_id": "CUST-006",
        "full_name": "Neha Amin",
        "phone": "+919824099112",
        "email": "neha.amin@example.com",
        "dob_year": 1993,
        "otp_code": "8045",
        "city": "Vadodara",
        "state": "Gujarat",
        "preferred_language": "english",
    },
    {
        "customer_id": "CUST-101",
        "full_name": "Rahul Kumar",
        "phone": "+919876543210",
        "email": "rahul@example.com",
        "dob_year": 1995,
        "otp_code": "1234",
        "city": "Delhi",
        "state": "Delhi",
        "preferred_language": "hindi",
    },
    {
        "customer_id": "CUST-102",
        "full_name": "Anjali Singh",
        "phone": "+919988776655",
        "email": "anjali@example.com",
        "dob_year": 1988,
        "otp_code": "5678",
        "city": "Mumbai",
        "state": "Maharashtra",
        "preferred_language": "english",
    },
]

POLICIES = [
    {
        "policy_number": "BS-MOT-2025-1001",
        "customer_id": "CUST-001",
        "product_type": "motor",
        "plan_name": "Bima Suraksha Motor Comprehensive",
        "status": "active",
        "vehicle_reg": "GJ-01-KP-4421",
        "vehicle_model": "Maruti Suzuki Swift VXi (2023)",
        "sum_insured_inr": 620000.0,
        "annual_premium_inr": 14800.0,
        "ncb_percent": 25,
        "addons": ["zero_depreciation", "engine_protect", "roadside_assistance"],
        "clauses": ["MOT-OD-01", "MOT-ADD-01", "MOT-ADD-02", "MOT-SURV-01"],
        "renewal_date": "2027-03-15",
        "grace_period_end": None,
    },
    {
        "policy_number": "BS-HLT-2025-2002",
        "customer_id": "CUST-002",
        "product_type": "health",
        "plan_name": "Arogya Kavach Family Floater",
        "status": "active",
        "vehicle_reg": None,
        "vehicle_model": None,
        "sum_insured_inr": 500000.0,
        "annual_premium_inr": 11900.0,
        "ncb_percent": 20,
        "addons": ["consumables_cover", "daily_hospital_cash"],
        "clauses": ["HLT-CASH-01", "HLT-PREAUTH-02", "HLT-EXCL-01"],
        "renewal_date": "2027-01-22",
        "grace_period_end": None,
    },
    {
        "policy_number": "BS-TW-2024-3003",
        "customer_id": "CUST-003",
        "product_type": "two_wheeler",
        "plan_name": "Two-Wheeler Shield Comprehensive",
        "status": "lapsed",  # Required: 1 lapsed policy
        "vehicle_reg": "GJ-03-MN-8912",
        "vehicle_model": "Honda Activa 6G (2022)",
        "sum_insured_inr": 68000.0,
        "annual_premium_inr": 2350.0,
        "ncb_percent": 20,
        "addons": ["zero_depreciation"],
        "clauses": ["REN-GRACE-01", "REN-NCB-02", "MOT-TP-01"],
        "renewal_date": "2026-11-05",
        "grace_period_end": "2026-12-05",
    },
    {
        "policy_number": "BS-MOT-2025-4004",
        "customer_id": "CUST-004",
        "product_type": "motor",
        "plan_name": "Bima Suraksha Motor Comprehensive",
        "status": "active",
        "vehicle_reg": "RJ-14-CV-3310",
        "vehicle_model": "Hyundai Creta SX (2024)",
        "sum_insured_inr": 1150000.0,
        "annual_premium_inr": 24600.0,
        "ncb_percent": 35,
        "addons": ["zero_depreciation", "return_to_invoice"],
        "clauses": ["MOT-OD-01", "MOT-ADD-01", "CLM-SOP-01"],
        "renewal_date": "2027-06-10",
        "grace_period_end": None,
    },
    {
        "policy_number": "BS-MOT-2025-5005",
        "customer_id": "CUST-005",
        "product_type": "motor",
        "plan_name": "Bima Suraksha Motor Standard",
        "status": "active",
        "vehicle_reg": "GJ-05-RT-7704",
        "vehicle_model": "Tata Nexon XZ+ (2023)",
        "sum_insured_inr": 890000.0,
        "annual_premium_inr": 18200.0,
        "ncb_percent": 0,
        "addons": ["engine_protect"],
        "clauses": ["MOT-OD-01", "MOT-ADD-02", "MOT-EXCL-01"],
        "renewal_date": "2027-04-02",
        "grace_period_end": None,
    },
    {
        "policy_number": "BS-HLT-2025-6006",
        "customer_id": "CUST-006",
        "product_type": "health",
        "plan_name": "Arogya Kavach Individual Gold",
        "status": "active",
        "vehicle_reg": None,
        "vehicle_model": None,
        "sum_insured_inr": 1000000.0,
        "annual_premium_inr": 16400.0,
        "ncb_percent": 30,
        "addons": ["maternity_cover", "no_room_rent_cap"],
        "clauses": ["HLT-CASH-01", "HLT-PREAUTH-02", "DOC-CHK-01"],
        "renewal_date": "2027-02-18",
        "grace_period_end": None,
    },
    # Simpler policy numbers for easier voice input
    {
        "policy_number": "MOT-1001",
        "customer_id": "CUST-101",
        "product_type": "motor",
        "plan_name": "Bima Suraksha Motor",
        "status": "active",
        "vehicle_reg": "DL-01-AB-1234",
        "vehicle_model": "Maruti Alto (2024)",
        "sum_insured_inr": 450000.0,
        "annual_premium_inr": 9800.0,
        "ncb_percent": 20,
        "addons": ["zero_depreciation"],
        "clauses": ["MOT-OD-01", "CLM-SOP-01"],
        "renewal_date": "2027-05-01",
        "grace_period_end": None,
    },
    {
        "policy_number": "HLT-2002",
        "customer_id": "CUST-102",
        "product_type": "health",
        "plan_name": "Arogya Basic",
        "status": "active",
        "vehicle_reg": None,
        "vehicle_model": None,
        "sum_insured_inr": 300000.0,
        "annual_premium_inr": 8500.0,
        "ncb_percent": 10,
        "addons": ["consumables_cover"],
        "clauses": ["HLT-PREAUTH-02", "DOC-CHK-01"],
        "renewal_date": "2027-04-15",
        "grace_period_end": None,
    },
]

SURVEYORS_BY_CITY = [
    ("Ahmedabad", "Vikram Solanki", "+919825100101"),
    ("Surat", "Harshil Desai", "+919879100202"),
    ("Rajkot", "Jayesh Gohil", "+919898100303"),
    ("Vadodara", "Nilesh Parmar", "+919824100404"),
    ("Pune", "Sandeep Kulkarni", "+919822100505"),
    ("Jaipur", "Rajendra Rathore", "+919829100606"),
    ("Delhi", "Amit Verma", "+919811200707"),
    ("Mumbai", "Rohit Nair", "+919820100808"),
]


def seed_database(db_path: Path | None = None, reset: bool = True) -> dict[str, int]:
    """Create schema and populate synthetic mock data."""
    target_path = db_path or get_db_path()
    init_schema(target_path)

    now = datetime.now(timezone.utc)
    rng = random.Random(42)

    with db_session(target_path) as conn:
        if reset:
            for tbl in (
                "events",
                "audit_log",
                "handoffs",
                "email_log",
                "sms_log",
                "tickets",
                "payments",
                "claim_events",
                "claims",
                "surveyor_slots",
                "policies",
                "customers",
                "calls",
            ):
                conn.execute(f"DELETE FROM {tbl}")

        for c in CUSTOMERS:
            conn.execute(
                """
                INSERT INTO customers
                (customer_id, full_name, phone, email, dob_year, otp_code, city, state, preferred_language, is_synthetic)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    c["customer_id"],
                    c["full_name"],
                    c["phone"],
                    c["email"],
                    c["dob_year"],
                    c["otp_code"],
                    c["city"],
                    c["state"],
                    c["preferred_language"],
                ),
            )

        for p in POLICIES:
            conn.execute(
                """
                INSERT INTO policies
                (policy_number, customer_id, product_type, plan_name, status, vehicle_reg, vehicle_model,
                 sum_insured_inr, annual_premium_inr, ncb_percent, addons_json, clauses_json, renewal_date,
                 grace_period_end, is_synthetic)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    p["policy_number"],
                    p["customer_id"],
                    p["product_type"],
                    p["plan_name"],
                    p["status"],
                    p["vehicle_reg"],
                    p["vehicle_model"],
                    p["sum_insured_inr"],
                    p["annual_premium_inr"],
                    p["ncb_percent"],
                    json.dumps(p["addons"]),
                    json.dumps(p["clauses"]),
                    p["renewal_date"],
                    p["grace_period_end"],
                ),
            )

        # Surveyor slots for next 7 days in all 6 cities
        slot_windows = ["09:30-11:30", "12:00-14:00", "15:00-17:00"]
        slot_count = 0
        for day_offset in range(0, 7):
            slot_date = (now + timedelta(days=day_offset)).strftime("%Y-%m-%d")
            for city, s_name, s_phone in SURVEYORS_BY_CITY:
                for idx, window in enumerate(slot_windows, start=1):
                    slot_id = f"SLOT-{city[:3].upper()}-{slot_date.replace('-', '')}-{idx}"
                    conn.execute(
                        """
                        INSERT INTO surveyor_slots
                        (slot_id, city, surveyor_name, surveyor_phone, slot_date, slot_window, is_booked, booked_claim_id, is_synthetic)
                        VALUES (?, ?, ?, ?, ?, ?, 0, NULL, 1)
                        """,
                        (slot_id, city, s_name, s_phone, slot_date, window),
                    )
                    slot_count += 1

        # Required: 1 existing open claim
        open_claim_id = "CLM-2026-8801"
        open_claim_date = (now - timedelta(days=2)).strftime("%Y-%m-%d")
        conn.execute(
            """
            INSERT INTO claims
            (claim_id, policy_number, customer_id, incident_date, incident_type, description,
             city, estimated_amount_inr, severity, status, requires_human_approval, assigned_surveyor_id, is_synthetic)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, 1)
            """,
            (
                open_claim_id,
                "BS-MOT-2025-4004",
                "CUST-004",
                open_claim_date,
                "rear_bumper_collision",
                "Minor rear bumper damage near Tonk Road traffic signal; vehicle drivable at workshop.",
                "Jaipur",
                28500.0,
                "medium",
                "surveyor_assigned",
                "Rajendra Rathore",
            ),
        )
        conn.execute(
            """
            INSERT INTO claim_events (claim_id, status, notes, actor)
            VALUES (?, ?, ?, ?), (?, ?, ?, ?)
            """,
            (
                open_claim_id,
                "registered",
                "Synthetic FNOL registered via voice support.",
                "system",
                open_claim_id,
                "surveyor_assigned",
                "Surveyor Rajendra Rathore assigned for Jaipur workshop inspection.",
                "system",
            ),
        )

        # Mark one Jaipur slot booked for the existing open claim
        conn.execute(
            """
            UPDATE surveyor_slots
            SET is_booked = 1, booked_claim_id = ?
            WHERE slot_id = (
                SELECT slot_id FROM surveyor_slots WHERE city = 'Jaipur' AND is_booked = 0 LIMIT 1
            )
            """,
            (open_claim_id,),
        )

        # Sample payment & ticket & SMS records
        conn.execute(
            """
            INSERT INTO payments (payment_id, policy_number, customer_id, amount_inr, payment_type, payment_link, status)
            VALUES ('PAY-9001', 'BS-MOT-2025-1001', 'CUST-001', 14800.0, 'paid', 'https://mock-pay.bima-saathi.local/PAY-9001', 'settled')
            """
        )
        conn.execute(
            """
            INSERT INTO tickets (ticket_id, customer_id, policy_number, category, subject, description, priority, status, is_synthetic)
            VALUES ('TKT-7001', 'CUST-002', 'BS-HLT-2025-2002', 'cashless_preauth',
                    'Network hospital TPA desk query', 'Customer asked for pre-authorization checklist at Sahyadri Hospital Pune.',
                    'medium', 'resolved', 1)
            """
        )
        conn.execute(
            """
            INSERT INTO sms_log (sms_id, customer_id, phone_masked, message, category, is_mock)
            VALUES ('SMS-1001', 'CUST-004', ?, '[MOCK SMS] Bima Saathi: Claim CLM-2026-8801 surveyor assigned for Jaipur.', 'claim_update', 1)
            """,
            (mask_phone("+919829077889"),),
        )

        # Required: 200 historical synthetic calls for Metrics & ROI dashboard
        languages = ["gujarati", "hindi", "hinglish", "english"]
        lang_weights = [0.30, 0.28, 0.30, 0.12]
        intents = [
            "claim_fnol",
            "claim_status",
            "policy_coverage",
            "renewal_quote",
            "surveyor_booking",
            "cashless_hospital",
            "complaint",
        ]
        intent_weights = [0.22, 0.18, 0.20, 0.16, 0.10, 0.09, 0.05]

        settings = get_settings()
        for i in range(1, 201):
            days_ago = rng.randint(0, 29)
            started = now - timedelta(
                days=days_ago, hours=rng.randint(0, 23), minutes=rng.randint(0, 59)
            )
            cust = rng.choice(CUSTOMERS)
            lang = rng.choices(languages, weights=lang_weights, k=1)[0]
            intent = rng.choices(intents, weights=intent_weights, k=1)[0]
            mode = "assist" if i % 10 == 0 else "customer"

            # Escalation ~18%, Contained ~82%, FCR ~78%
            escalated = intent == "complaint" or rng.random() < 0.15
            contained = 0 if escalated else 1
            fcr = 1 if (contained and rng.random() < 0.94) else 0
            outcome = "escalated_human" if escalated else ("resolved_fcr" if fcr else "followup_scheduled")

            sentiment = round(
                rng.uniform(-0.75, 0.15) if escalated else rng.uniform(-0.15, 0.85), 2
            )
            duration = round(rng.uniform(75.0, 260.0), 1)
            wait_sec = round(rng.uniform(0.5, 2.1), 2)
            p50 = round(rng.uniform(520.0, 940.0), 1)
            p95 = round(p50 + rng.uniform(180.0, 480.0), 1)

            in_audio = rng.randint(1800, 5200)
            in_text = rng.randint(600, 1400)
            out_audio = rng.randint(1500, 4400)
            out_text = rng.randint(300, 900)
            analyzer_tok = rng.randint(400, 1100)

            cost_usd = (
                (in_audio / 1_000_000) * settings.price_live_audio_input_per_1m
                + (in_text / 1_000_000) * settings.price_live_text_input_per_1m
                + (out_audio / 1_000_000) * settings.price_live_audio_output_per_1m
                + (out_text / 1_000_000) * settings.price_live_text_output_per_1m
                + (analyzer_tok / 1_000_000) * settings.price_analyzer_input_per_1m
            )
            cost_inr = round(cost_usd * settings.usd_to_inr, 2)
            ended = started + timedelta(seconds=duration)

            conn.execute(
                """
                INSERT INTO calls
                (call_id, customer_id, policy_number, mode, language, intent, sentiment, outcome,
                 contained, fcr, wait_seconds, duration_seconds, p50_latency_ms, p95_latency_ms,
                 input_audio_tokens, input_text_tokens, output_audio_tokens, output_text_tokens,
                 analyzer_tokens, cost_usd, cost_inr, interruption_count, noise_level, is_synthetic,
                 started_at, ended_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (
                    f"CALL-HIST-{i:04d}",
                    cust["customer_id"],
                    POLICIES[CUSTOMERS.index(cust)]["policy_number"],
                    mode,
                    lang,
                    intent,
                    sentiment,
                    outcome,
                    contained,
                    fcr,
                    wait_sec,
                    duration,
                    p50,
                    p95,
                    in_audio,
                    in_text,
                    out_audio,
                    out_text,
                    analyzer_tok,
                    round(cost_usd, 5),
                    cost_inr,
                    rng.choices([0, 1, 2], weights=[0.45, 0.4, 0.15], k=1)[0],
                    rng.choice(["low", "medium", "high"]),
                    started.isoformat(),
                    ended.isoformat(),
                ),
            )

        # Seed one historical queued handoff so Human Console has an example immediately
        conn.execute(
            """
            INSERT INTO handoffs
            (handoff_id, call_id, customer_id, policy_number, reason, urgency, ai_summary, suggested_next_steps_json, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'queued')
            """,
            (
                "HND-SEED-01",
                "CALL-HIST-0199",
                "CUST-003",
                "BS-TW-2024-3003",
                "Lapsed policy breakdown assistance + grace period dispute",
                "high",
                "[SYNTHETIC DEMO] Caller Mahesh Jadeja (Rajkot) requested claim for lapsed Two-Wheeler policy BS-TW-2024-3003. System blocked claim per guardrail and offered renewal within 30-day grace window; caller requested supervisor callback.",
                json.dumps(
                    [
                        "Verify NCB retention eligibility within grace period ending 2026-12-05",
                        "Send break-in inspection + renewal payment link",
                        "Confirm vehicle condition before policy reactivation",
                    ]
                ),
            ),
        )

    counts = {
        "customers": len(CUSTOMERS),
        "policies": len(POLICIES),
        "surveyor_slots": slot_count,
        "claims": 1,
        "historical_calls": 200,
    }
    logger.info("Seeded synthetic database at %s: %s", target_path, counts)
    return counts


if __name__ == "__main__":
    result = seed_database(reset=True)
    print("Seed complete (synthetic mock data):", json.dumps(result))
