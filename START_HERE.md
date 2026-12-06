# 🚀 Quick Start Guide - Bima Saathi

## ⚡ Fast Setup (5 minutes)

### Step 1: Get API Keys (Choose ONE option)

#### Option A: Groq Free Tier (RECOMMENDED - Most Reliable)
1. Go to https://console.groq.com/keys
2. Sign up/Login (free)
3. Create API key
4. Copy the key

#### Option B: Gemini API (Alternative)
1. Go to https://aistudio.google.com/apikey
2. Create API key
3. Copy the key

### Step 2: Configure Environment

Open `.env` file and add your API key(s):

```env
# For Groq (recommended):
GROQ_API_KEY=your_groq_api_key_here

# For Gemini (optional):
GEMINI_API_KEY=your_gemini_api_key_here
```

### Step 3: Install Dependencies

```bash
# Backend (Python)
python -m venv .venv
.venv\Scripts\activate
pip install -r backend\requirements.txt

# Frontend (Node.js)
cd frontend
npm install
cd ..
```

### Step 4: Setup Database

```bash
# Seed database with sample data
python -m backend.app.db.seed

# Build knowledge base index
python -m backend.app.kb.ingest
```

### Step 5: Run Application

#### Windows (PowerShell):
```powershell
# Terminal 1 - Backend
.venv\Scripts\activate
python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 - Frontend
cd frontend
npm run dev
```

#### Command Prompt:
```cmd
REM Terminal 1 - Backend
.venv\Scripts\activate
python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

REM Terminal 2 - Frontend
cd frontend
npm run dev
```

### Step 6: Access Application

Open your browser to: **http://localhost:5173**

---

## 🎯 Application Modes

### 1. **Groq Mode** (Recommended - Most Stable)
- Uses **Groq Whisper** for speech recognition
- Uses **Groq Llama 3.1 8B** for conversation
- Uses **Browser Web Speech API** for text-to-speech
- **FREE tier**: 216x real-time transcription + 14,400 requests/day
- **Endpoint**: `/ws/call`
- ✅ **Most reliable connection**
- ✅ **Normal conversation flow** (AI initiates and responds naturally)

### 2. **Gemini Live Mode** (Advanced)
- Uses **Gemini 2.5 Flash Native Audio** for end-to-end audio
- Full duplex audio streaming
- **Endpoint**: `/ws/gemini-call`
- ⚠️ May have connection issues (now improved with 10 retries)

### 3. **Replay Mode** (Offline Demo)
- Press `F2` to replay last session
- Works without internet
- Great for demos

---

## 🔧 Troubleshooting

### "Gemini Live connection could not be maintained"

**Solution 1 - Use Groq (Recommended)**:
1. Get Groq API key from https://console.groq.com/keys
2. Add to `.env`: `GROQ_API_KEY=your_key_here`
3. Use the main interface (defaults to Groq mode)

**Solution 2 - Fix Gemini Connection**:
- Improved reconnection logic (10 retries with exponential backoff)
- Check your GEMINI_API_KEY is valid
- Try a different network
- Check API quota at https://aistudio.google.com

### "GROQ_API_KEY not set"

Add your Groq key to `.env` file or run in demo mode

### Port Already in Use

```bash
# Backend (port 8000)
netstat -ano | findstr :8000
taskkill /PID <process_id> /F

# Frontend (port 5173)
netstat -ano | findstr :5173
taskkill /PID <process_id> /F
```

### Database Errors

```bash
# Recreate database
del data\bima_saathi.db
python -m backend.app.db.seed
```

---

## 📱 Usage Examples

### Sample Test Scenarios

**Scenario 1: Motor Insurance Claim (Hindi)**
```
User: "Namaste, mera naam Ramesh hai. Meri policy MOT-2025-4001"
AI: [Verifies customer and asks about issue]
User: "Mere gaadi ka accident ho gaya"
AI: [Registers claim and offers surveyor booking]
```

**Scenario 2: Policy Lookup (English)**
```
User: "Hi, I'm Priya, policy TWO-2025-6002"
AI: [Verifies and shows policy details]
User: "When is my premium due?"
AI: [Provides premium information]
```

**Scenario 3: Claim Registration (Hinglish)**
```
User: "Hello, Amit bol raha hoon, policy HLT-2025-5001"
AI: [Verification]
User: "Mujhe claim file karna hai"
AI: [Guides through claim process]
```

---

## 🎮 Features to Test

- ✅ **Voice Recognition** - Speak naturally in Hindi, English, or Hinglish
- ✅ **Customer Verification** - Policy number lookup
- ✅ **Claim Registration** - File new claims
- ✅ **Surveyor Booking** - Schedule damage assessments
- ✅ **Knowledge Search** - Ask policy questions
- ✅ **Multi-language** - Code-switched conversations
- ✅ **Real-time Transcription** - See what you're saying
- ✅ **Dashboard** - View all calls and metrics

---

## 📊 Testing Tools

```bash
# Run unit tests
pytest backend/tests -v

# Test knowledge base search
python scripts/try_search.py "meri policy ka renewal kab hai"

# Run evaluation suite
python -m backend.app.kb.eval_runner
```

---

## 🆘 Need Help?

1. Check this guide first
2. Review `.env.example` for configuration
3. Check logs in terminal
4. Try Groq mode if Gemini fails
5. Use Replay mode (F2) for offline demo

---

## 🎯 Key Points

- **Groq mode is recommended** for most reliable performance
- **FREE tier available** for both Groq and Gemini
- **Works in Hindi, English, and Hinglish**
- **Synthetic data** - all policies and customers are mock data
- **Normal conversational AI** - speaks naturally like a human agent

**Ready? Get your API key and let's go!** 🚀
