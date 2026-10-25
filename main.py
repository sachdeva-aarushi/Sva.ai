import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent
backend_dir = root_dir / "backend"

if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from dotenv import load_dotenv
load_dotenv(root_dir / ".env")
load_dotenv()

from app.main import app, whatsapp_webhook, whatsapp_webhook_verify  # noqa: F401

__all__ = ["app", "whatsapp_webhook_verify", "whatsapp_webhook"]
