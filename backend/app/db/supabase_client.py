"""
Safe Supabase client initializer.
Reads credentials strictly from environment variables.
"""
import logging
import os
from typing import Optional

logger = logging.getLogger("sva.ai.db")

_supabase_client: Optional[object] = None
supabase: Optional[object] = None


def get_supabase_client():
    """
    Lazily obtain or return the initialized Supabase client.
    Reads from environment variables only; raises RuntimeError if missing.
    """
    global _supabase_client, supabase
    if _supabase_client is not None:
        return _supabase_client

    url = os.getenv("SUPABASE_URL") or os.getenv("NEXT_PUBLIC_SUPABASE_URL")
    key = (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_KEY")
        or os.getenv("SUPABASE_ANON_KEY")
        or os.getenv("SUPABASE_SECRET_KEY")
    )

    if not url or not key:
        raise RuntimeError(
            "Supabase configuration missing: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (or SUPABASE_KEY) "
            "must be set in environment variables."
        )

    try:
        from supabase import create_client

        _supabase_client = create_client(url, key)
        supabase = _supabase_client
        return _supabase_client
    except Exception as e:
        logger.error(f"Failed to initialize Supabase client: {e}")
        raise
