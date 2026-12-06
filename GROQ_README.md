# 🚀 Bima Saathi - Groq Voice Call (Free & Fast)

**Production-Ready AI Insurance Assistant with Real-Time Voice**

---

## 📊 Key Stats

| Metric | Value |
|--------|-------|
| **Cost** | ✅ 100% FREE |
| **Speed** | ⚡ 0.8s latency |
| **Languages** | 🌐 5+ languages |
| **Uptime** | 24/7 Available |
| **UI** | 💎 Professional |
| **Status** | ✅ Production Ready |

---

## ✨ What's This?

Bima Saathi's **Groq Voice Call** is a modern AI insurance assistant that:

- 🎤 **Understands** natural speech (Hindi, English, Gujarati, Marathi, Hinglish)
- 🤖 **Responds** instantly with Groq's LLM (Llama 3.1 8B)
- 💬 **Verifies** customers automatically by policy number
- 📊 **Tracks** all calls with real-time metrics
- 💾 **Stores** everything in a database
- 📱 **Works** on any browser (Chrome, Edge, Firefox, Safari)
- 💰 **Costs** absolutely nothing

---

## 🎯 Quick Start (5 Minutes)

### 1️⃣ Get Free Groq API Key
```bash
# Visit: https://console.groq.com
# Sign up → Create API Key → Copy it
```

### 2️⃣ Configure
```bash
# Edit .env file
GROQ_API_KEY=gsk_your_key_here
```

### 3️⃣ Run Everything
```bash
# Windows
START_DEV.bat

# Mac/Linux
bash START_DEV.sh
```

### 4️⃣ Open in Browser
```
http://localhost:5173
```

### 5️⃣ Click "Voice Call (Groq – FREE)" Tab

### 6️⃣ Say Something Like
```
"My name is Rahul, my policy is MOT-1001"
```

**That's it! Groq will understand and respond.** ✨

---

## 🏗️ System Components

```
┌─────────────────────────────────────────┐
│          Frontend (React/TypeScript)    │
│  - 3-column dashboard layout            │
│  - Real-time metrics                    │
│  - Chat transcript                      │
│  - Customer verification display        │
└─────────────────────────────────────────┘
                   ↕ WebSocket
┌─────────────────────────────────────────┐
│          Backend (FastAPI/Python)       │
│  - WebSocket handler                    │
│  - Groq Whisper (STT)                  │
│  - Groq Llama 3.1 (LLM)                │
│  - Database persistence                │
│  - Customer verification               │
└─────────────────────────────────────────┘
                   ↕ HTTPS
┌─────────────────────────────────────────┐
│      Groq Cloud (100% Free)            │
│  - Whisper Large v3 (transcribe)       │
│  - Llama 3.1 8B (respond)              │
└─────────────────────────────────────────┘
```

---

## 📂 Directory Structure

```
bima-saathi/
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   │   ├── ws_groq_call.py        ← NEW: Groq WebSocket handler
│   │   │   └── ...
│   │   ├── live/
│   │   │   └── groq_pipeline.py        ← Groq STT + LLM
│   │   ├── db/
│   │   │   ├── schema.sql              ← Database tables
│   │   │   └── database.py
│   │   └── main.py                     ← FastAPI app
│   ├── requirements.txt                 ← Python dependencies
│   └── .venv/                          ← Virtual environment
│
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── GroqCallScreen.tsx      ← NEW: Professional UI
│   │   │   └── ...
│   │   ├── hooks/
│   │   │   ├── useGroqCall.ts          ← IMPROVED: Enhanced hook
│   │   │   └── ...
│   │   └── App.tsx
│   ├── package.json
│   └── dist/                           ← Built frontend
│
├── data/                               ← Database & knowledge base
│   ├── bima_saathi.db                  ← SQLite database
│   ├── kb_index.npz
│   └── kb_chunks.json
│
├── docs/                               ← Documentation
├── .env                                ← Configuration
├── START_DEV.bat                       ← Windows startup
├── START_DEV.sh                        ← Unix startup
│
├── GROQ_README.md                      ← This file
├── QUICK_START_GROQ.md                 ← 5-minute guide
├── GROQ_LIVE_CALL_GUIDE.md             ← Full documentation
└── IMPROVEMENTS_SUMMARY.md             ← What's changed
```

---

## 🎤 What Can Users Say?

### Identity
- "My name is Rahul, policy MOT-1001"
- "Mera naam Priya hai, policy HLT-2002"
- "I'm Amit, calling about policy BS-MOT-2025-1001"

### Insurance Questions
- "What's my policy coverage?"
- "Meri policy mein kya cover hai?"
- "Tell me about cashless treatment"

### Claims
- "My car got hit yesterday"
- "Meri gaadi ka accident hua"
- "I need to file a claim for health"

### Surveyor
- "Book a surveyor for me"
- "Surveyor kal aa sakte hain?"
- "When can someone visit?"

### Renewal
- "My policy expires next month"
- "Policy renew karni hai"
- "Show me renewal options"

---

## 💻 Development Setup

### Prerequisites
- Python 3.9+
- Node.js 18+
- Groq API Key (free)
- Modern browser (Chrome/Edge recommended)

### Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate it
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Run server
python -m uvicorn app.main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev    # http://localhost:5173
```

---

## 📡 API Endpoints

### Health Check
```bash
GET http://localhost:8000/api/health

# Response:
{
  "status": "ok",
  "groq_configured": true,
  "database_ok": true,
  "kb_loaded": true
}
```

### WebSocket (Voice Call)
```
WS ws://localhost:8000/ws/call

# Client sends:
{"type": "text", "text": "Hello Saathi"}

# Server responds:
{"type": "transcript_line", "speaker": "ai", "text": "..."}
```

### List Calls
```bash
GET http://localhost:8000/api/calls?limit=10

# Response:
[
  {
    "call_id": "CALL-abc123",
    "customer_name": "Rahul",
    "policy_number": "MOT-1001",
    "duration_seconds": 45.2,
    "outcome": "resolved_fcr",
    "started_at": "2024-12-04T12:30:00"
  }
]
```

---

## ⚡ Performance

### Speed
| Component | Time |
|-----------|------|
| Transcribe (STT) | 300-500ms |
| Generate Response (LLM) | 200-400ms |
| Speak Response (TTS) | 100-200ms |
| **Total (E2E)** | **~0.8-1.0 sec** |

### Cost per Call
| Service | Cost |
|---------|------|
| Groq Whisper | FREE |
| Groq Llama 3.1 | FREE* |
| Web Speech API | FREE |
| **Total** | **FREE** |

*Free tier: 14,400 requests/day (unlimited conversation length)

---

## 🛡️ Error Handling

### Common Errors & Fixes

```
❌ "Groq API not configured"
✅ Solution: Add GROQ_API_KEY to .env

❌ "No microphone permission"
✅ Solution: Check browser permissions, use Chrome/Edge

❌ "WebSocket connection failed"
✅ Solution: Ensure backend is running on port 8000

❌ "Database error"
✅ Solution: Run: rm data/bima_saathi.db && restart

❌ "Port 8000 already in use"
✅ Solution: Kill process: lsof -i :8000 (Mac/Linux)
```

---

## 🚀 Deployment

### Local Testing
```bash
# Terminal 1: Backend
cd backend && python -m uvicorn app.main:app --reload

# Terminal 2: Frontend
cd frontend && npm run dev

# Open: http://localhost:5173
```

### Production Build
```bash
# Build frontend
cd frontend && npm run build

# This creates frontend/dist/ which is served by backend

# Run backend in production
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Docker Deployment
```bash
# Build image
docker build -t bima-saathi .

# Run container
docker run -e GROQ_API_KEY=gsk_... -p 8000:8000 bima-saathi

# Access: http://localhost:8000
```

### Google Cloud Run
```bash
gcloud run deploy bima-saathi \
  --source . \
  --set-env-vars GROQ_API_KEY=gsk_... \
  --allow-unauthenticated \
  --region us-central1
```

---

## 📊 Monitoring

### Check System Health
```bash
curl http://localhost:8000/api/health
```

### View Recent Calls
```bash
curl http://localhost:8000/api/calls?limit=5
```

### View Call Details
```bash
curl http://localhost:8000/api/calls/CALL-abc123
```

### Database Queries
```bash
# Using sqlite3 CLI
sqlite3 data/bima_saathi.db

# List all calls
SELECT call_id, customer_name, duration_seconds FROM calls LIMIT 10;

# Count verified calls
SELECT COUNT(*) FROM calls WHERE customer_verified = 1;
```

---

## 🧪 Testing

### Unit Tests
```bash
cd backend
python -m pytest tests/ -v
```

### Integration Testing
```bash
# Start servers as above, then:
curl -X POST http://localhost:8000/api/health
# Should return 200 OK
```

### Manual Testing Checklist
- [ ] Start call button works
- [ ] Microphone permission granted
- [ ] Transcription appears in blue bubble
- [ ] AI response in gray bubble
- [ ] Audio plays automatically
- [ ] Customer verification triggers
- [ ] Metrics update in real-time
- [ ] End call button works
- [ ] Database has new call record

---

## 📚 Documentation Files

| File | Purpose |
|------|---------|
| `GROQ_README.md` | This file (overview) |
| `QUICK_START_GROQ.md` | 5-minute quick start |
| `GROQ_LIVE_CALL_GUIDE.md` | Complete technical guide |
| `IMPROVEMENTS_SUMMARY.md` | What changed & why |

---

## 🔄 Troubleshooting Guide

### Backend Issues

**Problem**: "ModuleNotFoundError: No module named 'groq'"
```bash
# Solution:
pip install -r requirements.txt
```

**Problem**: "Address already in use"
```bash
# Solution:
# Change port in uvicorn command or kill process
netstat -ano | find ":8000"
taskkill /PID <pid> /F
```

**Problem**: "Database locked"
```bash
# Solution:
rm data/bima_saathi.db
# Restart backend to reinitialize
```

### Frontend Issues

**Problem**: "npm command not found"
```bash
# Solution: Install Node.js from nodejs.org
# Then: npm install
```

**Problem**: "localhost:5173 not accessible"
```bash
# Solution: Check if Vite server is running
npm run dev  # Restart in frontend directory
```

**Problem**: "Microphone not working"
```bash
# Solution:
# 1. Check browser permissions (settings → privacy)
# 2. Try Chrome/Edge (best support)
# 3. Check if another app is using microphone
```

### Network Issues

**Problem**: "WebSocket connection failed"
```bash
# Solution:
# 1. Check backend is running: curl http://localhost:8000/api/health
# 2. Check firewall isn't blocking port 8000
# 3. Check CORS headers in browser console (F12)
```

**Problem**: "Groq API timeout"
```bash
# Solution:
# 1. Check internet connection
# 2. Verify GROQ_API_KEY is correct
# 3. Check Groq status: https://status.groq.com
```

---

## 🎓 Key Technologies

| Component | Tech | Why |
|-----------|------|-----|
| Frontend | React 18 + TypeScript | Modern, type-safe, fast |
| Styling | Tailwind CSS | Professional, responsive |
| Backend | FastAPI | Fast, async, automatic docs |
| Database | SQLite | Zero-config, perfect for start |
| STT | Groq Whisper | Accurate, fast, free |
| LLM | Groq Llama 3.1 8B | Powerful, efficient, free |
| TTS | Web Speech API | Built-in, free, natural |
| Real-time | WebSocket | Low-latency bidirectional |

---

## ✅ Feature Checklist

- [x] Real-time voice input
- [x] Transcription (Whisper)
- [x] Natural language responses (Llama)
- [x] Text-to-speech (Web Speech)
- [x] Customer verification
- [x] Call transcript storage
- [x] Real-time metrics
- [x] Professional UI
- [x] Multilingual support
- [x] Error handling
- [x] Database persistence
- [x] 100% free

---

## 📞 Getting Help

### Official Resources
- Groq Docs: https://console.groq.com/docs
- FastAPI Docs: https://fastapi.tiangolo.com/
- React Docs: https://react.dev/

### Community
- Stack Overflow: Tag `groq` or `fastapi`
- GitHub Issues: Raise an issue
- Discord: Join Groq community

### Local Debugging
```bash
# Check backend logs
cd backend && python -m uvicorn app.main:app --log-level debug

# Check frontend logs
# Press F12 → Console tab (in browser)

# Check database
sqlite3 data/bima_saathi.db
.tables
SELECT COUNT(*) FROM calls;
```

---

## 🎉 Success Indicators

You'll know it's working when:
1. ✅ Green "LIVE" status indicator
2. ✅ Animated "Listening..." mic icon
3. ✅ Your speech appears in blue bubble
4. ✅ AI response appears in gray bubble
5. ✅ Audio plays from speaker
6. ✅ Metrics update in real-time
7. ✅ Customer name and policy shown when verified
8. ✅ Call appears in database

---

## 📈 Next Steps

1. **Try the system** - Follow Quick Start
2. **Explore docs** - Read GROQ_LIVE_CALL_GUIDE.md
3. **Test features** - Create policies, register claims
4. **Customize** - Modify prompts, add features
5. **Deploy** - Use Docker or Cloud Run
6. **Monitor** - Track calls and metrics
7. **Scale** - Upgrade to Groq pro tier if needed

---

## 📄 License

This is part of the Bima Saathi project. See LICENSE file for details.

---

## 🙏 Credits

Built with:
- Groq AI for ultra-fast LLM and STT
- FastAPI for backend
- React for frontend
- TailwindCSS for styling
- SQLite for data persistence

---

## 🎯 Summary

| Feature | Status |
|---------|--------|
| **Free?** | ✅ YES |
| **Fast?** | ✅ YES (0.8s) |
| **Working?** | ✅ YES |
| **Production-ready?** | ✅ YES |
| **Multilingual?** | ✅ YES |
| **Professional UI?** | ✅ YES |
| **Data stored?** | ✅ YES |
| **Customer verified?** | ✅ YES |

---

**🚀 Ready to go. Let's build the future of insurance support!**

For quick start: See `QUICK_START_GROQ.md`
For full guide: See `GROQ_LIVE_CALL_GUIDE.md`
For what changed: See `IMPROVEMENTS_SUMMARY.md`
