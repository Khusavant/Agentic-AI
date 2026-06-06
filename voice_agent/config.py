import os
from supabase import create_client, Client
from groq import Groq

# Attempt to load from parent directory .env if missing
if not os.getenv("SUPABASE_URL"):
    try:
        from dotenv import load_dotenv
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
        load_dotenv(env_path)
    except ImportError:
        pass

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
STUDENT_USER_ID = os.getenv("STUDENT_USER_ID", "00000000-0000-0000-0000-000000000000")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("⚠️ WARNING: SUPABASE_URL or SUPABASE_KEY missing from environment.")

if not GROQ_API_KEY:
    print("⚠️ WARNING: GROQ_API_KEY missing from environment.")

# Initialize Supabase client
supabase: Client = create_client(
    SUPABASE_URL or "https://placeholder.supabase.co", 
    SUPABASE_KEY or "placeholder_key"
)

# Initialize Groq client
groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
