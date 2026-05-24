import os
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv
# pyrefly: ignore [missing-import]
from supabase import create_client, Client

load_dotenv()

supabase_url = 'https://djpiaveavmibmjngpheu.supabase.co'
supabase_publishable_key = 'sb_publishable_h1AKEGvGwk7V7B4OpFXMwg_g9mbhaSK'

if not supabase_url or not supabase_publishable_key:
    raise ValueError("Erro: SUPABASE_URL ou SUPABASE_PUBLISHABLE_KEY não foram fornecidos.")

supabase: Client = create_client(supabase_url, supabase_publishable_key)

