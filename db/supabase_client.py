"""
Safe Supabase client initializer
"""
import logging
import os
from typing import Optional

logger = logging.getLogger("sva.ai.db")

DEFAULT_SUPABASE_URL = "https://aplbdeccfqppbizikdbi.supabase.co"
DEFAULT_SUPABASE_KEY = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFwbGJkZWNjZnFwcGJpemlrZGJpIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5MjgxOTMxNiwiZXhwIjoyMTA4Mzk1MzE2fQ."
    "GcLaleXN8s8bIqqkGm5tHq9KMCED4EI5ZaCypnrUnZU"
)

supabase: Optional[object] = None

try:
    url = (
        os.getenv("SUPABASE_URL")
        or os.getenv("NEXT_PUBLIC_SUPABASE_URL")
        or DEFAULT_SUPABASE_URL
    )
    key = (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_KEY")
        or os.getenv("SUPABASE_ANON_KEY")
        or DEFAULT_SUPABASE_KEY
    )
    if url and key:
        from supabase import create_client
        supabase = create_client(url, key)
except Exception as e:
    logger.warning(f"Failed to initialize Supabase client at import time: {e}")
    supabase = None


def get_supabase_client():
    """Lazily obtain or return the initialized Supabase client."""
    global supabase
    if supabase is not None:
        return supabase

    url = (
        os.getenv("SUPABASE_URL")
        or os.getenv("NEXT_PUBLIC_SUPABASE_URL")
        or DEFAULT_SUPABASE_URL
    )
    key = (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_KEY")
        or os.getenv("SUPABASE_ANON_KEY")
        or DEFAULT_SUPABASE_KEY
    )
    from supabase import create_client
    supabase = create_client(url, key)
    return supabase
