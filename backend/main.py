import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent
backend_app_dir = backend_dir / "app"
repo_root = backend_dir.parent

for p in [str(backend_dir), str(backend_app_dir), str(repo_root)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from app.main import app, verify_whatsapp_webhook, receive_whatsapp_webhook  # noqa: F401
