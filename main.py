import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent
backend_dir = root_dir / "backend"
backend_app_dir = backend_dir / "app"

for p in [str(root_dir), str(backend_dir), str(backend_app_dir)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from app.main import app, verify_whatsapp_webhook, receive_whatsapp_webhook  # noqa: F401
