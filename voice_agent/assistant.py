import os
import json
import asyncio
import tempfile
import threading
from datetime import datetime
import subprocess
import sounddevice as sd
import numpy as np
from openwakeword.model import Model
from faster_whisper import WhisperModel
import edge_tts
from sentence_transformers import SentenceTransformer

import sys
try:
    from voice_agent.config import supabase, groq_client, STUDENT_USER_ID
except ModuleNotFoundError:
    from config import supabase, groq_client, STUDENT_USER_ID

# ─── CONFIGURATION ─────────────────────────────────────────────────────────────
WAKE_WORD = "hey_jarvis"
SAMPLE_RATE = 16000
CHUNK_SIZE = 1280
USER_ID = STUDENT_USER_ID  # Fetched directly from .env

# ─── MODEL INITIALIZATION ──────────────────────────────────────────────────────
print("Loading Models... This might take a minute.")

# 1. Wake Word Model
try:
    oww_model = Model()
except Exception as e:
    print(f"Warning: Failed to load wake word model: {e}")
    oww_model = Model()

# 2. Speech-to-Text Model (Local)
stt_model = WhisperModel("tiny", device="cpu", compute_type="int8")

# 3. Embedding Model (Local for 384D vectors matching Supabase)
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

print("✅ Models Loaded.")

# ─── CORE FUNCTIONS ────────────────────────────────────────────────────────────

def play_audio(file_path: str):
    """Play generated audio using pygame."""
    import pygame
    pygame.mixer.init()
    pygame.mixer.music.load(file_path)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        pygame.time.Clock().tick(10)
    pygame.mixer.quit()

async def speak(text: str):
    """Generate and play speech from text."""
    if not text.strip():
        return
    print(f"Assistant: {text}")
    communicate = edge_tts.Communicate(text, "en-US-AriaNeural")
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
        tmp_path = f.name
    await communicate.save(tmp_path)
    play_audio(tmp_path)
    os.remove(tmp_path)

def record_audio(duration: int = 5) -> str:
    """Record audio for a fixed duration."""
    print("Listening...")
    recording = sd.rec(int(duration * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype='float32')
    sd.wait()
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
        tmp_path = f.name
        
    import soundfile as sf
    sf.write(tmp_path, recording, SAMPLE_RATE)
    return tmp_path

def transcribe(audio_path: str) -> str:
    """Transcribe audio to text."""
    segments, _ = stt_model.transcribe(audio_path, beam_size=5)
    text = " ".join([segment.text for segment in segments]).strip()
    return text

# ─── INTENT & EXECUTION ────────────────────────────────────────────────────────

def parse_intent(transcription: str) -> dict:
    """Use Groq to classify intent and extract parameters."""
    if not groq_client:
        return {"intent": "error", "message": "GROQ_API_KEY is not configured."}
        
    prompt = f"""
    You are the brain of StudentOS. The user just said: "{transcription}"
    Categorize the intent into exactly one of these:
    1. "schedule_check": User asks what they have to do today or checks their plan.
    2. "reminder_creation": User asks to set a reminder.
    3. "note_rag": User asks an academic/study question requiring you to check their notes.
    4. "os_control": User asks to control the computer (e.g., take screenshot, type text).
    5. "chat": General conversation.

    Respond ONLY with a valid JSON object. Do not include markdown formatting like ```json.
    Schema:
    {{
      "intent": "schedule_check" | "reminder_creation" | "note_rag" | "os_control" | "chat",
      "parameters": {{
         "reminder_text": "string (only if reminder_creation)",
         "reminder_time": "ISO datetime string (only if reminder_creation)",
         "search_query": "string (only if note_rag)",
         "action": "screenshot" | "type" (only if os_control),
         "payload": "string (only if os_control type)"
      }},
      "chat_response": "string (only if chat intent - respond directly)"
    }}
    """
    
    try:
        completion = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            response_format={"type": "json_object"}
        )
        return json.loads(completion.choices[0].message.content)
    except Exception as e:
        print(f"Error parsing intent: {e}")
        return {"intent": "error"}

def execute_schedule_check():
    """Fetch today's study plan from Supabase."""
    today = datetime.now().date().isoformat()
    try:
        res = supabase.table('study_plans').select('plan_json').eq('user_id', USER_ID).gte('week_start', today).limit(1).execute()
        if res.data:
            return "According to your study plan, you need to focus on " + str(res.data[0].get('plan_json', 'your scheduled tasks'))
        return "I couldn't find a study plan for today. You should generate one on the dashboard."
    except Exception as e:
        return f"Failed to access database: {e}"

def execute_reminder(params: dict):
    """Insert a reminder into Supabase."""
    try:
        supabase.table('reminders').insert({
            'user_id': USER_ID,
            'message': params.get('reminder_text', 'Reminder'),
            'type': 'voice_command',
            'scheduled_at': params.get('reminder_time', datetime.now().isoformat())
        }).execute()
        return "I have saved that reminder to your database."
    except Exception as e:
        return f"Failed to set reminder: {e}"

def execute_note_rag(params: dict):
    """Embed query, search Supabase pgvector, synthesize answer."""
    query = params.get('search_query', '')
    if not query:
        return "I'm not sure what to search for."
        
    try:
        # 1. Embed Query
        vector = embedding_model.encode(query).tolist()
        
        # 2. Search Supabase via RPC
        res = supabase.rpc('match_note_chunks', {
            'query_embedding': vector,
            'match_threshold': 0.5,
            'match_count': 3,
            'p_user_id': USER_ID
        }).execute()
        
        chunks = res.data
        if not chunks:
            return "I couldn't find any information about that in your notes."
            
        # 3. Synthesize Answer
        context = "\\n".join([c.get('chunk_text', '') for c in chunks])
        prompt = f"Context from student's notes:\\n{context}\\n\\nQuestion: {query}\\nAnswer concisely based ONLY on the context."
        
        completion = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2
        )
        return completion.choices[0].message.content
        
    except Exception as e:
        return f"Database query failed. Did you run the SQL migrations? {e}"

def execute_os_control(params: dict):
    """Control the OS natively on Linux."""
    action = params.get('action')
    try:
        import subprocess
        if action == 'screenshot':
            # Use gnome-screenshot for typical Linux DEs
            subprocess.run(["gnome-screenshot"], check=False)
            return "Screenshot taken via system utility."
        elif action == 'type':
            text = params.get('payload', '')
            # xdotool requires X11, but is widely used.
            subprocess.run(["xdotool", "type", "--delay", "50", text], check=False)
            return "I've typed the text for you."
        return "I don't know how to perform that OS action yet."
    except Exception as e:
        return f"Failed to execute OS command: {e}"

# ─── EVENT LOOP ────────────────────────────────────────────────────────────────

def run_assistant():
    print("\\n🎙️ StudentOS Voice Assistant is running. Say 'Hey Jarvis' to wake me up.")
    
    audio_stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype='int16')
    audio_stream.start()
    
    try:
        while True:
            audio_chunk, _ = audio_stream.read(CHUNK_SIZE)
            
            # openWakeWord expects a flat numpy int16 array
            audio_data = audio_chunk[:, 0]
            
            prediction = oww_model.predict(audio_data)
            
            # Simple threshold check for hey_jarvis
            score = max(
                (v for k, v in prediction.items() if k.startswith(WAKE_WORD)),
                default=0.0
            )
            if score > 0.5:
                print("\\n🔔 Wake word detected!")
                audio_stream.stop() # Pause listening while processing
                
                # Acknowledge
                asyncio.run(speak("I'm listening."))
                
                # Record & Transcribe
                audio_path = record_audio(duration=5)
                transcription = transcribe(audio_path)
                os.remove(audio_path)
                
                print(f"You said: {transcription}")
                
                if transcription:
                    # Parse Intent
                    intent_data = parse_intent(transcription)
                    intent = intent_data.get('intent')
                    params = intent_data.get('parameters', {})
                    
                    print(f"Intent parsed: {intent}")
                    
                    response_text = ""
                    if intent == "schedule_check":
                        response_text = execute_schedule_check()
                    elif intent == "reminder_creation":
                        response_text = execute_reminder(params)
                    elif intent == "note_rag":
                        response_text = execute_note_rag(params)
                    elif intent == "os_control":
                        response_text = execute_os_control(params)
                    elif intent == "chat":
                        response_text = intent_data.get('chat_response', 'I understand.')
                    else:
                        response_text = intent_data.get('message', "I'm not sure how to handle that.")
                        
                    asyncio.run(speak(response_text))
                
                # Resume listening
                print("\\n👂 Waiting for wake word...")
                audio_stream.start()
                
    except KeyboardInterrupt:
        print("\\n🛑 Shutting down Voice Assistant.")
    finally:
        audio_stream.stop()
        audio_stream.close()

if __name__ == "__main__":
    run_assistant()
