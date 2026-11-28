from functools import lru_cache

from supabase import Client, create_client

from app.core.config import get_settings


@lru_cache
def get_db() -> Client:
    """Service key stays on the server. The browser never talks to Supabase."""
    s = get_settings()
    return create_client(s.supabase_url, s.supabase_service_key)
