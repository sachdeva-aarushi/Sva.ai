import pytest
from app.db.supabase_client import get_supabase_client as get_db_client
from app.api.voice import get_supabase_client as get_voice_client
import app.db.supabase_client as db_module
import app.api.voice as voice_module


def test_db_supabase_client_raises_error_when_env_missing(monkeypatch):
    # Ensure cached client is cleared
    monkeypatch.setattr(db_module, "_supabase_client", None)
    monkeypatch.setattr(db_module, "supabase", None)

    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("NEXT_PUBLIC_SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_SECRET_KEY", raising=False)

    with pytest.raises(RuntimeError, match="Supabase configuration missing"):
        get_db_client()


def test_voice_supabase_client_raises_error_when_env_missing(monkeypatch):
    monkeypatch.setattr(voice_module, "_supabase_client", None)

    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("NEXT_PUBLIC_SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_SECRET_KEY", raising=False)

    with pytest.raises(RuntimeError, match="Supabase configuration missing"):
        get_voice_client()
