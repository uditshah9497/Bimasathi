# Bima Saathi Live Demo Run-of-Show

## Pre-Flight (2 minutes before stage)
1. Click **Health** in top header → **Test Everything** (verify DB, KB, Mic, WebSocket, Gemini Ping).
2. Press `Ctrl+Shift+D` to enter **Demo Mode** (larger transcript fonts) and `Ctrl+Shift+O` to verify the hidden Operator Panel.
3. Put on headphones (prevents speaker-to-mic echo).

## Act 1 — Noisy Gujarati/Hinglish Motor Claim + Barge-in (Ramesh)
1. In **Noise Lab**, pick **Street** and raise slider to **60%** + enable **Phone line sim**.
2. Click **Start Live Call**.
3. Speak (or click **Ramesh** scenario button):
   > *"Kem cho, mari car no accident thayo chhe Ahmedabad ma, engine ma paani bharai gayu. Policy BS-MOT-2025-1001 chhe ane janma varsh 1982."*
4. Point out:
   - **Per-turn insight chips** (`GUJARATI`, `claim_fnol`, sentiment, confidence)
   - **Citation card** (`MOT-ADD-02`, badge `Source: EN · Answer: GUJARATI`) → click to show highlighted clause!
   - **Latency badge** (< 1 s green).
5. **Interrupt mid-sentence** while Saathi speaks:
   > *"Estimate 35,000 nahi, 42,000 chhe! Register karo Ahmedabad mate."*
   - Audio playback flushes instantly and `INTERRUPTED` marker appears.
6. Observe **Pending Confirmation Card** ("Awaiting caller Yes"). Say *"Haan ji, confirm karo"* → claim created + **Mock Phone SMS** arrives!
7. Optionally click **Damage Photo** to attach a sample accident photo and show the Vision Damage Assessment card in the timeline.

## Act 2 — Cross-Language Hindi Health Query + Assist Mode (Meena)
1. Click **Meena** scenario or speak in Hindi (`BS-HLT-2025-2002`, `1990`) asking about Cashless Hospitalisation SOP.
2. Switch to **Human Console** tab → show **Assist Mode Copilot** (silent playback, live suggested reply + policy clause).

## Act 3 — Lapsed Policy Guardrail + Angry Escalation (Imran)
1. Click **Imran** scenario (`BS-TW-2024-3003`, `1978`).
2. Guardrail blocks claim (`POLICY_LAPSED`), caller stays angry → `escalate_to_human` triggers.
3. Switch to **Human Console** → click **Accept Warm Transfer** to show AI summary, sentiment history, and suggested next steps.

## Act 4 — Metrics, ROI, Knowledge Capture, Evals & Trust
1. **Metrics & ROI**: adjust monthly volume / containment slider; highlight real `usage_metadata` cost/call & **Insights clusters**.
2. **Knowledge Admin**: dictate a field tip with **Capture by Voice** → **Approve & Index**.
3. **Evals**: run the **40-case golden suite** showing per-category accuracy & prompt-injection defense.
4. **Trust & Safety**: show live **Audit Log Viewer** with PII masking.
5. **Backup**: if Wi-Fi fails at any point, press `F2` (**Replay Last Session**).
