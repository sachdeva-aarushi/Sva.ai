import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent
for p in [str(root_dir), str(root_dir / "backend"), str(root_dir / "backend" / "app")]:
    if p not in sys.path:
        sys.path.insert(0, p)

from backend.app.main import app  # noqa: F401
