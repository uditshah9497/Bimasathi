# Bima Saathi — Real-Time Voice Insurance & Frontline Copilot

> **Synthetic Mock Data Notice:** All policyholders, policies, claims, SMS alerts, and 200 historical calls in SQLite are 100% synthetic mock data created for hackathon demonstration.

Built for **Problem Statement 03 (Customer & Frontline Voice Agents in high-pressure, noisy, code-switched environments)** using the **Gemini Live API (native audio)** and `google-genai` Python SDK.

---

## Architecture

```mermaid
flowchart LR
  Mic["Browser Mic (16 kHz) + WebAudio Noise Lab"] -->|PCM16 binary WS| WS["FastAPI /ws/call"]
  WS <-->|Audio + Transcriptions + Tool Calls| Gemini["Gemini Live Native Audio"]
  Gemini -->|Function Calls| Tools["Python Tool Layer + Guardrails"]
  Tools --> DB["SQLite (Synthetic Insurance System + Audit)"]
  Tools --> RAG["Numpy Vector KB (25 EN + 4 HI Docs)"]
  WS -->|Turn Finished| Analyzer["Async Turn Analyzer (Gemini Flash-Lite)"]
  Analyzer -->|lang, intent, sentiment, conf| Bus["Typed JSON Event Bus"]
  WS --> Bus
  Bus --> UI["React Console (Orb, Transcript, Timeline, Citations, SMS, Checklist)"]
  UI -->|24 kHz PCM16 + instant flush on barge-in| Speaker["Browser Audio Output"]
```

---

## Fresh Clone to Running Demo (< 10 minutes)

### Prerequisites
- Python 3.11+
- Node.js 18+
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey) (or Vertex AI ADC)

### 1. Backend & Environment Setup
```bash
git clone <repo-url> bima-saathi
cd bima-saathi

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r backend/requirements.txt
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=...
```

### 2. Seed Synthetic Database & Build Vector Knowledge Index
```bash
make seed
# Or manually:
python -m backend.app.db.seed
python -m backend.app.kb.ingest
```

Verify cross-language vector retrieval:
```bash
python scripts/try_search.py "meri gaadi ka engine paani se kharab ho gaya"
```

### 3. Install & Start Frontend + Backend
```bash
cd frontend && npm install && cd ..
make dev
# On Windows PowerShell:
# .\scripts\dev.ps1 -Task dev
```
Open **http://localhost:5173**. Use **Replay Last Session (`F2`)** anytime to demo offline without Wi-Fi.

---

## Testing & Verification
```bash
# Unit tests (guardrails, 2-phase propose/confirm, undo window, PII masking, KB & REST API)
pytest backend/tests -v

# Scripted 3-scenario voice/text runner
python scripts/run_scenarios.py

# 40-case golden evaluation suite
python -m backend.app.kb.eval_runner
```

---

## Demo Screens
- **Live Call Console:** Voice orb, real-time Noise Lab (mixed directly into mic PCM before Gemini), code-switch language timeline, per-turn insight chips, clickable grounded citations (`Source: EN · Answer: GUJARATI`), server-enforced read-back confirmation card, vision damage photo intake, outbound renewal call simulator, mock SMS phone, auto-ticking Judge Checklist, and Replay backup.
- **Human Agent Console:** Incoming escalation queue with AI summary, sentiment history, warm-transfer animation, plus Silent **Staff Assist Mode** copilot.
- **Metrics & ROI:** Live + 200 seeded calls, real `usage_metadata` token cost estimator with editable rates, ROI comparison sliders, and post-call Insights theme clusters.
- **Knowledge Admin:** Document inventory, cross-language search, text/file upload, and **Capture by Voice** approval queue.
- **Evals:** 40-case golden test runner (`evals/golden.jsonl`) with per-category accuracy.
- **Trust & Safety:** Live server-side guardrails and filterable masked **Audit Log** viewer.

---

## Known Limitations
- **Synthetic Data Only:** Claims, payments, and SMS dispatches are local mocks (`is_synthetic=1` / `is_mock=1`).
- **Offline Fallback:** Without `GEMINI_API_KEY`, KB retrieval and evals use deterministic multilingual token hashing and **Replay Mode** runs a pre-recorded Ramesh flow; live voice requires valid Gemini API credentials.
- **Echo Control:** Speaker-to-mic bleed can trigger false VAD barge-ins — use headphones during live demos.
- **Browser Mic Permissions:** Production mic capture requires HTTPS (automatically provided on Cloud Run; `localhost` works without HTTPS).
