# Quick Start - Groq Voice Call (5 Minutes)

## ⏱️ 5-Minute Setup

### Step 1: Get Free API Key (30 seconds)
1. Go to https://console.groq.com
2. Sign up with your Gmail
3. Create API key → Copy it

### Step 2: Configure (30 seconds)
1. Open `.env` file
2. Add: `GROQ_API_KEY=gsk_paste_your_key_here`
3. Save

### Step 3: Run Backend (1 minute)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

### Step 4: Run Frontend (1 minute)
In a new terminal:
```bash
cd frontend
npm install
npm run dev
```

### Step 5: Test (1.5 minutes)
1. Open http://localhost:5173
2. Click **"Voice Call (Groq – FREE)"** tab
3. Click **"Start Call"** button
4. Say: **"My name is Rahul, policy MOT-1001"**
5. Continue the conversation!

---

## 🎤 Test Phrases

Try any of these:

**Customer Verification:**
- "I'm Rahul, my policy is MOT-1001"
- "Mera naam Priya hai, policy HLT-2002"

**Insurance Questions:**
- "What's my policy coverage?"
- "Cashless treatment kaise milegi?"

**Claims:**
- "My car got in an accident"
- "Meri gaadi ka accident hua"

**General:**
- "What can you help with?"
- "Tell me about your services"

---

## ✅ You Should See

1. **Status**: "LIVE" (green)
2. **Listening**: "Listening..." (animated mic icon)
3. **Transcript**: Your words appearing in blue bubbles
4. **AI Response**: Saathi's response in gray bubbles
5. **Metrics**: Turn count, duration increasing

---

## 🐛 Common Issues

| Problem | Solution |
|---------|----------|
| "Groq API not configured" | Add GROQ_API_KEY to .env, restart backend |
| No mic access | Check browser permissions, use Chrome/Edge |
| No audio response | Check speakers, test Web Speech API in console |
| Backend won't start | Run: `pip install -r requirements.txt` |
| Port 8000 in use | Kill process: `netstat -ano \| find ":8000"` |

---

## 📊 What's Happening

```
[Your Speech] 
    ↓ (Groq Whisper - transcribes)
[Text "I'm Rahul..."]
    ↓ (Groq Llama - generates response)
[AI Text "Welcome Rahul..."]
    ↓ (Web Speech API - speaks)
[Audio played in browser]
```

**All of this in ~0.8 seconds. For FREE.** 🎉

---

## 📱 Browser Support

| Browser | Support |
|---------|---------|
| Chrome/Brave | ✅ Full support |
| Edge | ✅ Full support |
| Firefox | ✅ Works fine |
| Safari | ⚠️ Limited TTS |

---

## 📞 Still Stuck?

1. Check backend terminal for errors
2. Check browser console (F12 → Console)
3. Verify GROQ_API_KEY is correct
4. Try: `curl http://localhost:8000/api/health`
5. Reset DB: `rm data/bima_saathi.db`

---

**Everything working? 🎉 You're all set!**

Next: Try the "Live Call (Gemini)" tab to compare, or explore other features in the dashboard.
