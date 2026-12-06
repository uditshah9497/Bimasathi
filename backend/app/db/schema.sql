-- Bima Saathi Synthetic Mock Insurance System Schema (SQLite)
-- NOTE: All records stored in these tables are synthetic mock data for hackathon demonstration.

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    dob_year INTEGER NOT NULL,
    otp_code TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL,
    preferred_language TEXT NOT NULL,
    is_synthetic INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS policies (
    policy_number TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    product_type TEXT NOT NULL CHECK (product_type IN ('motor', 'health', 'two_wheeler')),
    plan_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('active', 'lapsed', 'cancelled')),
    vehicle_reg TEXT,
    vehicle_model TEXT,
    sum_insured_inr REAL NOT NULL,
    annual_premium_inr REAL NOT NULL,
    ncb_percent INTEGER NOT NULL DEFAULT 0,
    addons_json TEXT NOT NULL DEFAULT '[]',
    clauses_json TEXT NOT NULL DEFAULT '[]',
    renewal_date TEXT NOT NULL,
    grace_period_end TEXT,
    is_synthetic INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    policy_number TEXT NOT NULL REFERENCES policies(policy_number),
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    incident_date TEXT NOT NULL,
    incident_type TEXT NOT NULL,
    description TEXT NOT NULL,
    city TEXT NOT NULL,
    estimated_amount_inr REAL NOT NULL DEFAULT 0,
    severity TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    status TEXT NOT NULL CHECK (status IN ('pending_approval', 'registered', 'surveyor_assigned', 'under_review', 'approved', 'settled', 'rejected', 'cancelled')),
    requires_human_approval INTEGER NOT NULL DEFAULT 0,
    assigned_surveyor_id TEXT,
    damage_assessment_json TEXT,
    is_synthetic INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS claim_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL REFERENCES claims(claim_id),
    status TEXT NOT NULL,
    notes TEXT NOT NULL,
    actor TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS surveyor_slots (
    slot_id TEXT PRIMARY KEY,
    city TEXT NOT NULL,
    surveyor_name TEXT NOT NULL,
    surveyor_phone TEXT NOT NULL,
    slot_date TEXT NOT NULL,
    slot_window TEXT NOT NULL,
    is_booked INTEGER NOT NULL DEFAULT 0,
    booked_claim_id TEXT,
    is_synthetic INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id TEXT PRIMARY KEY,
    policy_number TEXT NOT NULL REFERENCES policies(policy_number),
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    amount_inr REAL NOT NULL,
    payment_type TEXT NOT NULL CHECK (payment_type IN ('renewal_quote', 'renewal_link_sent', 'paid', 'refund')),
    payment_link TEXT,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    policy_number TEXT,
    category TEXT NOT NULL,
    subject TEXT NOT NULL,
    description TEXT NOT NULL,
    priority TEXT NOT NULL CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    status TEXT NOT NULL CHECK (status IN ('open', 'in_progress', 'resolved', 'escalated', 'cancelled')),
    is_synthetic INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS handoffs (
    handoff_id TEXT PRIMARY KEY,
    call_id TEXT NOT NULL,
    customer_id TEXT,
    policy_number TEXT,
    reason TEXT NOT NULL,
    urgency TEXT NOT NULL CHECK (urgency IN ('low', 'medium', 'high', 'critical')),
    ai_summary TEXT NOT NULL,
    suggested_next_steps_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL CHECK (status IN ('queued', 'accepted', 'resolved')),
    assigned_agent TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS sms_log (
    sms_id TEXT PRIMARY KEY,
    customer_id TEXT,
    phone_masked TEXT NOT NULL,
    message TEXT NOT NULL,
    category TEXT NOT NULL,
    is_mock INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS email_log (
    email_id TEXT PRIMARY KEY,
    customer_id TEXT,
    recipient_masked TEXT NOT NULL,
    subject TEXT NOT NULL,
    document_type TEXT NOT NULL,
    body_preview TEXT NOT NULL,
    delivery_mode TEXT NOT NULL DEFAULT 'mock_gmail_outbox',
    status TEXT NOT NULL DEFAULT 'sent',
    is_mock INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS calls (
    call_id TEXT PRIMARY KEY,
    customer_id TEXT,
    policy_number TEXT,
    mode TEXT NOT NULL DEFAULT 'customer' CHECK (mode IN ('customer', 'assist')),
    language TEXT NOT NULL DEFAULT 'hinglish',
    intent TEXT NOT NULL DEFAULT 'general_inquiry',
    sentiment REAL NOT NULL DEFAULT 0.0,
    outcome TEXT NOT NULL DEFAULT 'resolved_fcr',
    contained INTEGER NOT NULL DEFAULT 1,
    fcr INTEGER NOT NULL DEFAULT 1,
    wait_seconds REAL NOT NULL DEFAULT 1.2,
    duration_seconds REAL NOT NULL DEFAULT 140.0,
    p50_latency_ms REAL,
    p95_latency_ms REAL,
    input_audio_tokens INTEGER NOT NULL DEFAULT 0,
    input_text_tokens INTEGER NOT NULL DEFAULT 0,
    output_audio_tokens INTEGER NOT NULL DEFAULT 0,
    output_text_tokens INTEGER NOT NULL DEFAULT 0,
    analyzer_tokens INTEGER NOT NULL DEFAULT 0,
    cost_usd REAL NOT NULL DEFAULT 0.0,
    cost_inr REAL NOT NULL DEFAULT 0.0,
    interruption_count INTEGER NOT NULL DEFAULT 0,
    noise_level TEXT DEFAULT 'low',
    is_synthetic INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    ended_at TEXT
);

CREATE TABLE IF NOT EXISTS call_summaries (
    call_id TEXT PRIMARY KEY,
    summary TEXT NOT NULL,
    disposition TEXT NOT NULL,
    next_steps_json TEXT NOT NULL DEFAULT '[]',
    sms_text TEXT NOT NULL DEFAULT '',
    sms_language TEXT NOT NULL DEFAULT 'hinglish',
    qa_empathy REAL NOT NULL DEFAULT 0.0,
    qa_accuracy REAL NOT NULL DEFAULT 0.0,
    qa_compliance REAL NOT NULL DEFAULT 0.0,
    tags_json TEXT NOT NULL DEFAULT '[]',
    themes_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    call_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    call_id TEXT,
    actor TEXT NOT NULL,
    action_type TEXT NOT NULL,
    target_id TEXT,
    details_masked_json TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS kb_docs (
    doc_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    source_language TEXT NOT NULL CHECK (source_language IN ('en', 'hi', 'gu')),
    content TEXT NOT NULL,
    chunks_count INTEGER NOT NULL DEFAULT 0,
    approved INTEGER NOT NULL DEFAULT 1,
    is_synthetic INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS kb_pending (
    pending_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'operations',
    source_language TEXT NOT NULL DEFAULT 'en',
    body TEXT NOT NULL,
    tags_json TEXT NOT NULL DEFAULT '[]',
    raw_transcript TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_policies_customer ON policies(customer_id);
CREATE INDEX IF NOT EXISTS idx_claims_policy ON claims(policy_number);
CREATE INDEX IF NOT EXISTS idx_claims_incident ON claims(policy_number, incident_date);
CREATE INDEX IF NOT EXISTS idx_slots_city_date ON surveyor_slots(city, slot_date, is_booked);
CREATE INDEX IF NOT EXISTS idx_calls_started ON calls(started_at);
CREATE INDEX IF NOT EXISTS idx_events_call ON events(call_id);
CREATE INDEX IF NOT EXISTS idx_audit_call ON audit_log(call_id);
