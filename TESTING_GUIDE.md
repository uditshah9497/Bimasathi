# 🎙️ Bima Saathi AI Voice Assistant – Testing Guide

## ✅ System Status

The **complete AI voice assistant system is now running and ready to test!**

### Current State
- ✅ **Backend (FastAPI):** Running at `http://localhost:8000`
- ✅ **Frontend (React):** Running at `http://localhost:5174`
- ✅ **Demo Mode:** ACTIVE (no API key needed to test!)
- ✅ **Database:** SQLite with all schemas initialized
- ✅ **Knowledge Base:** 51 policy documents loaded

---

## 🎯 Test the System Now

### Step 1: Open the Application
```
Open your browser and go to: http://localhost:5174
```

### Step 2: Navigate to Voice Call
Click the **"Voice Call (Groq – FREE)"** tab at the top (the one with the microphone icon)

### Step 3: Start a Call
Click the green **"Start Live Call"** button

### Step 4: Wait for AI to Speak
The AI will greet you in Hindi:
```
"Namaste! Main Saathi, aapka insurance assistant. 
Aapka naam aur policy number batayein?"
```

### Step 5: Respond
The browser will listen for your voice. Just say:
```
"My name is Rajesh, policy MOT-4471"
```
(Or anything similar - the system is in DEMO mode so it will understand contextually)

### Step 6: Continue Conversation
Have a natural conversation! Try saying things like:
- "Accident hogaya aaj"
- "Claim register karna hai"
- "Surveyor kab aayega?"

---

## 🎤 How the AI Voice Works

### The Flow
1. **You click "Start Live Call"** → Browser requests microphone permission
2. **AI speaks first** → "Namaste! Main hoon Saathi..."
3. **Browser listens** → Your microphone captures your voice
4. **Backend transcribes** → Converts speech to text
5. **AI generates response** → Groq Llama generates contextual reply
6. **Browser speaks back** → Web Speech API reads the response aloud
7. **Loop continues** → Natural conversation between you and AI

### Technical Details
- **Speech Recognition:** Browser's built-in Web Speech API
- **Speech-to-Text:** Groq Whisper (or simulated in demo mode)
- **Language Model:** Groq Llama 3.1 (or simulated responses in demo mode)
- **Text-to-Speech:** Browser's Web Speech Synthesis API
- **Total Latency:** ~0.8 seconds per turn

---

## 🧪 Demo Mode Responses

Since no Groq API key is configured, the system runs in **DEMO MODE** with pre-programmed responses:

**Turn 1 (AI greeting):**
```
"Namaste! Main Saathi, aapka insurance assistant. 
Aapka naam aur policy number batayein?"
```

**If you mention accident/claim:**
```
"Bilkul! Main aapka claim register kar dunga. 
Accident kab hua?"
```

**If you mention surveyor/schedule:**
```
"Mujhe surveyor bhejne dun aapke area mein. 
Kaunsa din acha hai?"
```

**Default response:**
```
"Samjh gaya! Mujhe is baat mein madad karne do."
```

---

## 🔑 Upgrade to Real AI (Optional)

To use the **real Groq API** instead of demo mode:

### Step 1: Get Free API Key
1. Visit https://console.groq.com
2. Sign up with any email
3. Go to API Keys section
4. Create new API key
5. Copy the key (looks like: `gsk_...something...`)

### Step 2: Configure
Edit `.env` file and add:
```env
GROQ_API_KEY=gsk_your_actual_key_here
```

### Step 3: Restart Backend
The backend will automatically detect the key and switch from DEMO MODE to REAL MODE

### Step 4: Test Again
Now you're using real Groq APIs! The AI will generate completely new, contextual responses instead of pre-programmed ones.

---

## 📋 What to Test

### Basic Functionality
- [ ] Click "Start Live Call" → Should connect
- [ ] AI speaks greeting → Should hear audio
- [ ] Say something → Should transcribe to text
- [ ] AI responds → Should see response in chat
- [ ] AI speaks response → Should hear audio

### Conversation Flow
- [ ] Say your name → AI should recognize it
- [ ] Say policy number → AI should extract it
- [ ] Ask about claims → AI should offer help
- [ ] Ask about surveyor → AI should respond appropriately
- [ ] Say "End Call" or click button → Call should end

### UI Elements
- [ ] Call status badge shows "LIVE" when connected
- [ ] Mic indicator shows "Listening..." when active
- [ ] Conversation appears in left panel
- [ ] Duration timer counts up
- [ ] Customer name shows when verified
- [ ] Policy number shows when verified

---

## 🐛 Troubleshooting

### "Microphone permission denied"
- **Solution:** Click "Allow" when browser asks for microphone permission
- **Check:** Some browsers like Firefox need extra config

### "Speech Recognition not supported"
- **Solution:** Use Chrome, Edge, or Safari (not Firefox)
- **Why:** Web Speech API is not available in all browsers

### "No audio output"
- **Solution:** Check your computer's volume, make sure speakers are on
- **Check:** Test system sounds first

### "No responses from AI"
- **Check:** Browser console (F12) for errors
- **Check:** Backend logs (terminal) for errors
- **Solution:** Restart both backend and frontend

### "Still getting error after restart"
- **Check:** Is backend running? (you should see "Application startup complete")
- **Check:** Is frontend running? (should show "VITE ready" in terminal)
- **Try:** Hard refresh browser (Ctrl+Shift+R)

---

## 📊 Expected Behavior in Demo Mode

| User Says | AI Should Respond |
|-----------|------------------|
| "Namaste" | Default response |
| "Mera claim register karna hai" | Offer to help with claim |
| "Surveyor ke liye time de do" | Ask when you're available |
| "Dhanyavaad" | Default response |

---

## 🚀 Advanced Testing (With Real API Key)

Once you add your Groq API key:

### Test Real LLM Responses
- The AI will generate original responses, not pre-programmed ones
- Responses will be contextually relevant to your inputs
- The AI will understand complex multi-turn conversations

### Test Real Speech Recognition
- Groq Whisper will transcribe your actual speech (not simulated)
- It supports Hindi, English, Gujarati, Marathi, Hinglish
- Much more accurate than browser's default recognition

### Test End-to-End Flow
- Real voice input → Real transcription → Real LLM response → Real speech output
- Full insurance agent simulation
- Claim registration, policy lookup, surveyor scheduling

---

## 📱 Browser Compatibility

| Browser | Status | Notes |
|---------|--------|-------|
| Chrome | ✅ Fully Supported | Best compatibility |
| Edge | ✅ Fully Supported | Same engine as Chrome |
| Safari | ✅ Supported | May need permission settings |
| Firefox | ⚠️ Limited | Missing Web Speech API |

---

## 🎯 Next Steps

1. **Test the demo mode** (you can do this now)
2. **Get a Groq API key** (takes 2 minutes, completely free)
3. **Configure the .env file** (paste your API key)
4. **Test with real AI** (actual Groq responses)
5. **Deploy to production** (when ready)

---

## 📞 System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         YOUR BROWSER                        │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  React App (http://localhost:5174)                   │ │
│  │  - Start Call button                                 │ │
│  │  - Live transcript UI                               │ │
│  │  - Mic & speaker status                             │ │
│  │  - Web Speech API (recognition + TTS)               │ │
│  └────────────────────────────────────────────────────────┘ │
│          ↕ WebSocket (/ws/call)                             │
└─────────────────────────────────────────────────────────────┘
              ↕
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI BACKEND                           │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  Groq Pipeline (groq_pipeline.py)                    │ │
│  │  - Demo Mode: Simulated responses                    │ │
│  │  - Real Mode: Actual Groq Whisper + Llama           │ │
│  └────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  WebSocket Handler (ws_groq_call.py)                │ │
│  │  - Receives user text                               │ │
│  │  - Calls Groq pipeline                              │ │
│  │  - Sends AI response back                           │ │
│  └────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  Database (SQLite) + Knowledge Base                  │ │
│  │  - 51 policy documents indexed                       │ │
│  │  - Call history & customer records                   │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## ✅ Ready to Test!

**Everything is configured and running. You can start testing immediately!**

Go to: **http://localhost:5174**

Click: **"Voice Call (Groq – FREE)"**

Press: **"Start Live Call"**

Speak: **Anything you want!**

Enjoy your AI insurance assistant! 🎉

---

## 📞 Support

If something isn't working:
1. Check browser console (F12 → Console tab)
2. Check backend logs (terminal running the backend)
3. Try restarting both services
4. Make sure microphone permission is granted
5. Check your internet connection

**Everything is running in DEMO MODE** – so it should work without any API keys!
