# 🎤 Live Conversation Guide - Bima Saathi

## 🚨 Current Issue
Your Gemini API key appears to be invalid. The backend logs show:
```
API key not valid. Please pass a valid API key.
```

## ✅ Solution: Use Groq Mode (Recommended for Live Conversation)

### Why Groq?
- ✅ **More stable** connection
- ✅ **Better for real conversations** (Whisper STT + Llama LLM)
- ✅ **FREE tier**: 216x real-time + 14,400 requests/day
- ✅ **Normal conversation flow** - AI speaks naturally

---

## 🚀 Quick Setup (2 minutes)

### Step 1: Get Groq API Key
1. Open: https://console.groq.com/keys
2. Sign up (free - use Google/GitHub)
3. Click "Create API Key"
4. **Copy the entire key** (starts with `gsk_...`)

### Step 2: Add to .env File
1. Open `.env` file (already open in your editor)
2. Find this line:
   ```
   GROQ_API_KEY=
   ```
3. Paste your key after the `=`:
   ```
   GROQ_API_KEY=gsk_your_actual_key_here
   ```
4. **Save the file** (Ctrl+S)

### Step 3: Restart Backend
In your terminal, press `Ctrl+C` to stop the backend, then run:
```bash
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

Or simply restart both servers using the existing process manager.

---

## 🗣️ How to Have Live Conversation

### Once Groq key is added:

1. **Open the app**: http://localhost:5173

2. **Start a call** - Click the "Start Call" button

3. **Speak naturally**:
   ```
   You: "Namaste, main Ramesh hoon"
   AI: "Namaste Ramesh ji, main aapka insurance saathi..."
   ```

4. **The conversation flows naturally**:
   - AI greets you
   - You tell your name and policy number
   - AI verifies you
   - You explain your issue (claim, renewal, etc.)
   - AI helps you complete the action

5. **See transcript in real-time**:
   - Main screen shows live transcript
   - Dashboard at `/api/calls` shows all call records
   - Each turn appears as: `USER: "text"` and `AI: "text"`

---

## 📊 Where to See Transcripts

### Live Transcript (Real-time)
- **Main call interface** - Shows conversation as it happens
- Each message tagged as `USER` or `AI`

### Dashboard (After call)
1. Go to: http://localhost:5173 (dashboard view)
2. Click "Calls" section
3. Find your call in the list
4. Click on it to see:
   - Full transcript
   - Customer details
   - Actions taken
   - Sentiment analysis
   - Duration, latency, etc.

### API Endpoints
- **List all calls**: `GET http://localhost:8000/api/calls`
- **Call details**: `GET http://localhost:8000/api/calls/{call_id}`
- **Response includes**:
  ```json
  {
    "call": {...},
    "events": [
      {
        "event_type": "transcript",
        "payload": {
          "speaker": "user",
          "text": "Namaste, main Ramesh hoon"
        }
      },
      {
        "event_type": "transcript", 
        "payload": {
          "speaker": "agent",
          "text": "Namaste Ramesh ji..."
        }
      }
    ]
  }
  ```

---

## 🎯 Example Live Conversation Flow

```
========================================
Call Started: CALL-ABC123
========================================

AI: "Namaste! Main hoon Saathi, aapka insurance assistant. 
     Aapka naam kya hai?"

USER: "Main Ramesh hoon, meri policy MOT-2025-4001"

AI: "Namaste Ramesh ji, main aapki policy verify kar raha hoon...
     Aapka policy verify ho gaya! Aap kaise madad chahiye?"

USER: "Meri gaadi ka accident ho gaya hai"

AI: "Mujhe sunkar dukh hua Ramesh ji. Main aapka claim register 
     kar deta hoon. Accident kahan hua tha?"

USER: "Ahmedabad mein"

AI: "Theek hai. Main claim register kar raha hoon...
     Aapka claim CLM-XYZ789 register ho gaya hai.
     Surveyor ka appointment chahiye?"

USER: "Haan"

AI: "Main surveyor schedule kar deta hoon. Kal subah 11 baje 
     theek rahega?"

USER: "Haan theek hai"

AI: "Perfect! Surveyor booking SRV-ABC456 confirm ho gayi.
     SMS aapko details bhej diya hai. Aur kuch help chahiye?"

USER: "Nahi bas"

AI: "Dhanyavaad Ramesh ji. Aapka claim track kar sakte ho
     apne policy dashboard par. Namaste!"

========================================
Call Ended - Duration: 2m 34s
========================================

TRANSCRIPT SAVED TO DATABASE ✓
DASHBOARD UPDATED ✓
SMS SENT ✓
```

---

## 🔧 Troubleshooting

### "GROQ_API_KEY not set. Running in DEMO MODE"
- Add your Groq API key to `.env`
- Restart backend

### "Gemini API key not valid"
- Either fix Gemini key OR use Groq mode
- Groq mode is recommended for live conversations

### Can't hear AI voice?
- Make sure browser has microphone permission
- Check speaker/headphone connection
- Use Chrome/Edge (best compatibility)

### Transcript not showing?
- Check browser console for errors
- Refresh the page
- Verify WebSocket connection

---

## 🎮 Ready to Talk!

**After adding Groq API key:**
1. Restart backend server
2. Open http://localhost:5173
3. Click "Start Call"
4. **Start speaking!**

The transcript will appear in real-time on screen and be saved to the database for the dashboard.

---

## 💡 Pro Tips

- **Speak clearly** - Groq Whisper is very accurate
- **Use Hinglish** - Mix Hindi and English naturally
- **Be specific** - Mention policy numbers clearly
- **Watch the transcript** - See what AI understood
- **Check dashboard** - Review conversation after call ends

**You'll see the conversation happening live with transcripts updating in real-time!** 🚀
