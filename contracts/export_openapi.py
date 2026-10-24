#!/usr/bin/env python3
"""
Export OpenAPI JSON schema from the FastAPI application.

Usage:
    python contracts/export_openapi.py
"""
import json
import sys
from pathlib import Path

# Ensure repo root and backend directory are in sys.path
repo_root = Path(__file__).resolve().parent.parent
backend_dir = repo_root / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.main import app  # noqa: E402


def export_openapi_schema(output_path: Path | None = None) -> Path:
    if output_path is None:
        output_path = repo_root / "contracts" / "openapi.json"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    schema = app.openapi()

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"Exported OpenAPI specification ({len(schema.get('paths', {}))} paths) to {output_path}")
    return output_path


if __name__ == "__main__":
    export_openapi_schema()
