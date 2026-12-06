# 🎙️ Bima Saathi - AI Insurance Voice Agent

> **Real-time Voice AI for Insurance Claims & Customer Support**
> 
> Built with Gemini Live API & Groq (Whisper + Llama 3.1) for natural Hindi/English/Hinglish conversations

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![React](https://img.shields.io/badge/react-18.3-blue.svg)](https://reactjs.org/)
[![FastAPI](https://img.shields.io/badge/fastapi-0.115-green.svg)](https://fastapi.tiangolo.com/)

---

## 🌟 Features

### 🗣️ Natural Voice Conversations
- **Multi-language Support**: Hindi, English, Hinglish (code-switching)
- **Real-time Transcription**: See conversations as they happen
- **AI-Driven Flow**: Natural conversation like talking to a human agent

### 🎯 Core Capabilities
- ✅ **Customer Verification**: Policy lookup with OTP/DOB verification
- ✅ **Claim Registration**: Motor, Health, Two-Wheeler claims with FNOL
- ✅ **Surveyor Booking**: Automatic appointment scheduling
- ✅ **Knowledge Search**: RAG-powered policy information retrieval
- ✅ **Document Generation**: Instant SMS, email with claim details
- ✅ **Sentiment Analysis**: Real-time emotion tracking

### 🔧 Technical Features
- **Dual AI Modes**: 
  - Gemini Live (native audio streaming)
  - Groq (Whisper STT + Llama LLM + Browser TTS)
- **WebSocket Real-time**: Low-latency bidirectional communication
- **Vector Knowledge Base**: 51 insurance documents (25 EN + 4 HI)
- **Comprehensive Dashboard**: Metrics, transcripts, analytics
- **Replay Mode**: Offline demo capability

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Groq API Key (free tier) OR Gemini API Key

### Installation

```bash
# Clone repository
git clone https://github.com/uditshah9497/Bimasathi.git
cd Bimasathi

# Backend setup
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
pip install -r backend/requirements.txt

# Frontend setup
cd frontend
npm install
cd ..

# Configure API keys
cp .env.example .env
# Edit .env and add your GROQ_API_KEY or GEMINI_API_KEY

# Seed database
python -m backend.app.db.seed

# Build knowledge base
python -m backend.app.kb.ingest
```

### Run Application

**Windows:**
```bash
# Terminal 1 - Backend
.venv\Scripts\activate
python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 - Frontend
cd frontend
npm run dev
```

**Linux/Mac:**
```bash
# Terminal 1 - Backend
source .venv/bin/activate
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 - Frontend
cd frontend
npm run dev
```

**Access Application:** http://localhost:5173

---

## 🎤 Usage

### Live Conversation

1. **Open App**: http://localhost:5173
2. **Start Call**: Click "Start Call" button
3. **Allow Microphone**: Grant browser permission
4. **Speak Naturally**:
   ```
   User: "Namaste, main Ramesh hoon, meri policy MOT-2025-4001"
   AI: "Namaste Ramesh ji! Aapki policy verify kar raha hoon..."
   ```
5. **See Transcript**: Real-time transcription on screen
6. **Complete Action**: Claim registered, surveyor booked, SMS sent

### Sample Test Cases

**Motor Claim (Hindi):**
```
Customer: Ramesh Kumar
Policy: MOT-2025-4001
Issue: "Meri gaadi ka accident ho gaya Ahmedabad mein"
```

**Health Claim (English):**
```
Customer: Priya Patel
Policy: HLT-2025-5001
Issue: "I was hospitalized, need to file a claim"
```

**Two-Wheeler Claim (Hinglish):**
```
Customer: Amit Sharma
Policy: TWO-2025-6002
Issue: "Bike ka accident hua, claim register karna hai"
```

---

## 📊 Dashboard Features

### Metrics & Analytics
- **Call Statistics**: Total calls, containment rate, FCR
- **Performance Metrics**: Latency (P50, P95), duration, interruptions
- **Cost Analysis**: Token usage, USD/INR cost per call
- **Language Distribution**: Hindi, English, Hinglish breakdown
- **Sentiment Tracking**: Per-call and trend analysis

### Call Details
- **Full Transcripts**: Every conversation recorded
- **Action Timeline**: Claims, bookings, SMS, emails
- **Customer Context**: Verified policies, history
- **Quality Scores**: Empathy, accuracy, compliance

### Admin Tools
- **Knowledge Base Management**: Add/edit documents
- **Voice Capture**: Create KB from spoken tips
- **Handoff Queue**: Human escalations
- **Audit Log**: All actions with PII masking

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Browser (React + TypeScript)            │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Voice Orb  │  │  Transcript  │  │  Dashboard   │      │
│  │   WebAudio  │  │   Real-time  │  │   Metrics    │      │
│  └─────────────┘  └──────────────┘  └──────────────┘      │
└────────────────────┬────────────────────────────────────────┘
                     │ WebSocket (Binary PCM + JSON Events)
┌────────────────────▼────────────────────────────────────────┐
│              FastAPI Backend (Python)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  WS Handler  │──│  Event Bus   │──│  Transcripts │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│         │                                                    │
│  ┌──────▼───────────────────────────────────────────┐      │
│  │          Groq Pipeline (Recommended)             │      │
│  │  ┌─────────┐  ┌────────┐  ┌──────────────┐     │      │
│  │  │ Whisper │─▶│ Llama  │─▶│ Browser TTS  │     │      │
│  │  │   STT   │  │ 3.1 8B │  │  Web Speech  │     │      │
│  │  └─────────┘  └────────┘  └──────────────┘     │      │
│  └──────────────────────────────────────────────────┘      │
│         │                                                    │
│  ┌──────▼─────────────────────┐  ┌──────────────────┐     │
│  │  Tool Layer + Guardrails   │  │  Vector KB (RAG) │     │
│  │  - verify_customer         │  │  - 51 docs       │     │
│  │  - register_claim          │  │  - Multilingual  │     │
│  │  - book_surveyor           │  │  - Semantic      │     │
│  │  - search_knowledge        │  └──────────────────┘     │
│  └────────────────────────────┘                            │
│         │                                                    │
│  ┌──────▼────────────────────────────────────────────┐     │
│  │  SQLite Database (Synthetic Mock Data)           │     │
│  │  - customers, policies, claims                    │     │
│  │  - calls, events, transcripts                     │     │
│  │  - surveyor_slots, handoffs, audit_log           │     │
│  └───────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔧 Configuration

### Environment Variables

```bash
# Groq API (Recommended - Free Tier)
GROQ_API_KEY=your_groq_api_key_here
GROQ_STT_MODEL=whisper-large-v3-turbo
GROQ_LLM_MODEL=llama-3.1-8b-instant

# Gemini API (Alternative)
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_LIVE_MODEL=gemini-2.5-flash-native-audio-preview
GEMINI_TEXT_MODEL=gemini-2.0-flash
GEMINI_EMBED_MODEL=gemini-embedding-001

# Database
DATABASE_PATH=data/bima_saathi.db
KB_INDEX_PATH=data/kb_index.npz
KB_CHUNKS_PATH=data/kb_chunks.json

# Optional: Gmail notifications
GMAIL_SENDER_EMAIL=your_email@gmail.com
GMAIL_APP_PASSWORD=your_app_password
```

### Get API Keys

**Groq (Free Tier - Recommended):**
- Visit: https://console.groq.com/keys
- Sign up with Google/GitHub
- Create API key
- Free: 216x real-time + 14,400 req/day

**Gemini (Alternative):**
- Visit: https://aistudio.google.com/apikey
- Create API key
- Free tier available

---

## 🧪 Testing

```bash
# Run unit tests
pytest backend/tests -v

# Test knowledge base search
python scripts/try_search.py "meri policy ka renewal kab hai"

# Run evaluation suite (40 golden test cases)
python -m backend.app.kb.eval_runner

# Test specific scenarios
python scripts/run_scenarios.py
```

---

## 📁 Project Structure

```
bima-saathi/
├── backend/
│   ├── app/
│   │   ├── db/              # Database schema, seed data
│   │   ├── kb/              # Knowledge base, vector store, RAG
│   │   ├── live/            # Gemini Live, Groq pipeline, event bus
│   │   ├── routers/         # FastAPI WebSocket & REST endpoints
│   │   ├── tools/           # Function tools, guardrails
│   │   └── main.py          # FastAPI app entry point
│   ├── prompts/             # System prompts
│   ├── requirements.txt
│   └── tests/               # Pytest unit tests
├── frontend/
│   ├── src/
│   │   ├── components/      # React components (Orb, Transcript, etc.)
│   │   ├── pages/           # Main pages (Call, Dashboard, Admin)
│   │   ├── hooks/           # Custom React hooks
│   │   └── types/           # TypeScript types
│   ├── package.json
│   └── vite.config.ts
├── data/                    # SQLite DB, vector index (gitignored)
├── docs/                    # Documentation
├── evals/                   # Golden test cases
├── scripts/                 # Utility scripts
├── .env.example             # Environment template
├── .gitignore
└── README.md
```

---

## 🛡️ Security & Privacy

- **API Keys**: Never committed (`.env` in `.gitignore`)
- **PII Masking**: Phone numbers, policy numbers masked in logs
- **Audit Trail**: All actions logged with timestamps
- **Synthetic Data**: All customer/policy data is mock data
- **Guardrails**: Server-side validation and approval workflows

---

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details

---

## 🙏 Acknowledgments

- **Google Gemini Live API**: Native audio streaming
- **Groq**: Ultra-fast Whisper & Llama inference
- **FastAPI**: Modern Python web framework
- **React + Vite**: Frontend development
- **SQLite**: Lightweight database

---

## 📞 Support

- **Issues**: https://github.com/uditshah9497/Bimasathi/issues
- **Discussions**: https://github.com/uditshah9497/Bimasathi/discussions
- **Email**: uditshah9497@gmail.com

---

## 🎯 Roadmap

- [ ] Multi-tenant support
- [ ] Advanced analytics dashboard
- [ ] Integration with real insurance APIs
- [ ] Mobile app (React Native)
- [ ] Voice biometric authentication
- [ ] Multilingual expansion (Gujarati, Marathi, Tamil)
- [ ] Real-time translation

---

**Made with ❤️ for the Insurance Industry**

*Transforming customer support with AI-powered voice conversations*
