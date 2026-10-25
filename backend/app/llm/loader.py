"""
backend/app/llm/loader.py

Loads versioned prompt markdown files from backend/app/llm/prompts/.
"""
from pathlib import Path
from functools import lru_cache

PROMPTS_DIR = Path(__file__).parent / "prompts"


@lru_cache(maxsize=32)
def load_prompt(name: str) -> str:
    """
    Loads prompt by filename (e.g., 'system_v1.md' or 'system_v1').
    Raises FileNotFoundError if prompt does not exist.
    """
    if not name.endswith(".md"):
        name = f"{name}.md"
    path = PROMPTS_DIR / name
    if not path.is_file():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8").strip()
