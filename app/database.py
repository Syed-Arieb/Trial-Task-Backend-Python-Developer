import os
from supabase import create_client, Client
from dotenv import load_dotenv

# Read environment variables
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Supabase credentials not found in .env file")

# Setup the Supabase connection instance
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)