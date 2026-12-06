# Bima Saathi – Quick Test Guide

## 🎯 How to Use Live Voice Call

1. **Open**: http://localhost:5173
2. **Click**: "Live Call" tab (should be default)
3. **Grant microphone permissions** when prompted
4. **Use headphones** to prevent echo
5. **Click**: "Start Live Call" button
6. **Speak naturally** in English, Hindi, Hinglish, or Gujarati

---

## 📋 Test Customer Data (For Voice Input)

### **Easy Policy Numbers** (Shorter for voice):

| **Name** | **Policy Number** | **DOB Year** | **City** | **Language** |
|----------|-------------------|--------------|----------|--------------|
| **Rahul Kumar** | **MOT-1001** | **1995** | Delhi | Hindi |
| **Anjali Singh** | **HLT-2002** | **1988** | Mumbai | English |

### **Full Policy Numbers** (Original format):

| **Name** | **Policy Number** | **DOB Year** | **City** | **Language** |
|----------|-------------------|--------------|----------|--------------|
| Rameshbhai Patel | BS-MOT-2025-1001 | 1982 | Ahmedabad | Gujarati |
| Priya Deshmukh | BS-HLT-2025-2002 | 1990 | Pune | Hinglish |

---

## 🎤 Sample Conversation Flow

**AI:** "Namaste, I am Saathi, your AI insurance assistant. May I have your first name and policy number please?"

**You:** "My name is Rahul and my policy number is MOT 1001"

**AI:** "Thank you Rahul. To verify your identity, please tell me your year of birth."

**You:** "1995"

**AI:** "Thank you, identity verified. How may I help you today?"

**You:** "I want to register a claim for my vehicle accident"

**AI:** "I understand, let me help you register the claim. Can you tell me when the accident happened and what damage occurred?"

**You:** "Yesterday, front bumper and headlight damaged"

**AI:** "I will register the claim for front bumper and headlight damage. The estimated amount is around 15000 rupees. Should I proceed?"

**You:** "Yes"

**AI:** "Claim CLM-XXXX has been registered successfully. Would you like me to book a surveyor visit?"

**You:** "Yes, tomorrow morning"

**AI:** "Let me check available slots... [shows slots]... Should I book the 10 AM slot?"

**You:** "Yes please"

**AI:** "Surveyor booked for tomorrow 10 AM. You will receive an SMS confirmation. Is there anything else I can help with?"

---

## ✅ What Gets Stored in Database

- ✅ **Customer name** (from voice input)
- ✅ **Policy number** (verified during call)
- ✅ **DOB year** (for verification)
- ✅ **Call transcript** (all events logged)
- ✅ **Claim details** (if registered)
- ✅ **Surveyor bookings** (if scheduled)
- ✅ **SMS notifications** (mock, stored in `sms_log` table)

---

## 🔍 Check Database After Call

```bash
# From the project root:
.venv\Scripts\python.exe -c "from backend.app.db.database import db_session; import json; conn = db_session().__enter__(); print('=== CUSTOMERS ==='); [print(dict(r)) for r in conn.execute('SELECT * FROM customers ORDER BY created_at DESC LIMIT 3').fetchall()]; print('\n=== CLAIMS ==='); [print(dict(r)) for r in conn.execute('SELECT * FROM claims ORDER BY created_at DESC LIMIT 3').fetchall()]"
```

---

## 🎯 Key Features

1. **Name + Policy Collection**: AI asks for first name and policy number at start of call
2. **DOB Verification**: AI asks year of birth to verify identity
3. **Session Memory**: Once verified, AI remembers your info for the entire call
4. **Claim Registration**: 2-step confirmation (propose → read-back → confirm → execute)
5. **Surveyor Booking**: Lists available slots and books based on your preference
6. **Database Storage**: All interactions, claims, and bookings are stored in SQLite

---

## 🚨 Common Issues

**Microphone not working?**
- Check browser permissions (Chrome/Edge work best)
- Try refreshing the page and granting permissions again
- Make sure no other app is using your microphone

**AI not understanding?**
- Speak clearly and pause between sentences
- Use simpler phrases: "MOT 1001" instead of "MOT dash 1001"
- For numbers, say digit by digit: "one nine nine five"

**Rate limit error?**
- Wait 10 seconds and try again
- The backend retries automatically

---

## 📊 View Data

**Check recent calls:**
http://localhost:8000/api/calls

**Check all claims:**
http://localhost:8000/api/claims

**View full API health:**
http://localhost:8000/api/health/full
