"""
scripts/predict_csv.py  — Batch CareCompass prediction from CSV.

Usage:
  python scripts/predict_csv.py input.csv output.csv
  python scripts/predict_csv.py input.csv output.csv --base-url http://localhost:8000

Input CSV columns (only 'message' is required):
  message, language, audience, age, conversation_id

Output CSV: all input columns + care_type, urgency, red_flags, reasoning,
            emergency, confidence, in_scope.

The script hits POST /api/v1/carecompass for each row, retries transient
failures with exponential back-off (3 attempts), and prints a summary.
Set --base-url to your deployed server URL or localhost for local testing.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import httpx

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)-8s  %(message)s")
logger = logging.getLogger("predict_csv")

# ─────────────────────────── Constants ────────────────────────────────────────
DEFAULT_BASE_URL = "http://localhost:8000"
ENDPOINT = "/api/v1/carecompass"
CONCURRENCY = 5          # max simultaneous HTTP requests
MAX_RETRIES = 3
BACKOFF_BASE = 1.5       # seconds

OUTPUT_COLUMNS = [
    "care_type", "urgency", "red_flags", "reasoning",
    "emergency", "confidence", "in_scope",
]


# ─────────────────────────── Helpers ──────────────────────────────────────────

def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    if not rows:
        logger.error("Input CSV %s is empty.", path)
        sys.exit(1)
    if "message" not in rows[0]:
        logger.error("Input CSV must have a 'message' column.")
        sys.exit(1)
    return rows


def write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    if not rows:
        logger.warning("No rows to write.")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    logger.info("Wrote %d rows → %s", len(rows), path)


def build_payload(row: Dict[str, str]) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"message": row["message"].strip()}
    if row.get("language"):
        payload["language"] = row["language"].strip()
    if row.get("audience"):
        payload["audience"] = row["audience"].strip()
    if row.get("age"):
        try:
            payload["age"] = int(row["age"])
        except ValueError:
            pass
    if row.get("conversation_id"):
        payload["conversation_id"] = row["conversation_id"].strip()
    return payload


# ─────────────────────── Async prediction ────────────────────────────────────

async def predict_one(
    client: httpx.AsyncClient,
    base_url: str,
    row: Dict[str, str],
    idx: int,
) -> Dict[str, Any]:
    """POST one row to /carecompass; retry on 5xx / connection errors."""
    payload = build_payload(row)
    url = base_url.rstrip("/") + ENDPOINT
    last_error: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = await client.post(url, json=payload, timeout=15.0)
            if resp.status_code == 200:
                data = resp.json()
                result = dict(row)
                for col in OUTPUT_COLUMNS:
                    val = data.get(col, "")
                    if isinstance(val, list):
                        val = "|".join(val)
                    elif isinstance(val, bool):
                        val = str(val).lower()
                    result[col] = val
                return result
            elif resp.status_code in (429, 500, 502, 503, 504):
                logger.warning("Row %d: HTTP %d on attempt %d/%d", idx, resp.status_code, attempt, MAX_RETRIES)
            else:
                logger.error("Row %d: HTTP %d — %s", idx, resp.status_code, resp.text[:200])
                break
        except (httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError) as exc:
            last_error = exc
            logger.warning("Row %d: Connection error on attempt %d/%d: %s", idx, attempt, MAX_RETRIES, exc)

        if attempt < MAX_RETRIES:
            await asyncio.sleep(BACKOFF_BASE ** attempt)

    # Fallback row on permanent failure
    result = dict(row)
    for col in OUTPUT_COLUMNS:
        result[col] = "ERROR" if col in ("care_type", "urgency", "reasoning") else ""
    result["reasoning"] = f"Prediction failed after {MAX_RETRIES} attempts. Last error: {last_error}"
    return result


async def predict_batch(rows: List[Dict[str, str]], base_url: str) -> List[Dict[str, Any]]:
    sem = asyncio.Semaphore(CONCURRENCY)
    results: List[Dict[str, Any]] = [{}] * len(rows)

    async def bounded(client: httpx.AsyncClient, row: Dict[str, str], idx: int) -> None:
        async with sem:
            results[idx] = await predict_one(client, base_url, row, idx)

    async with httpx.AsyncClient() as client:
        tasks = [bounded(client, row, i) for i, row in enumerate(rows)]
        for i, coro in enumerate(asyncio.as_completed(tasks)):
            await coro
            if (i + 1) % 50 == 0:
                logger.info("Progress: %d / %d rows processed…", i + 1, len(rows))

    return results


# ─────────────────────────── Main ─────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Batch CareCompass prediction from CSV")
    parser.add_argument("input_csv", type=Path, help="Input CSV file (requires 'message' column)")
    parser.add_argument("output_csv", type=Path, help="Output CSV file with predictions appended")
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"Base URL of the sva.ai backend (default: {DEFAULT_BASE_URL})",
    )
    args = parser.parse_args()

    logger.info("Reading input: %s", args.input_csv)
    rows = read_csv(args.input_csv)
    logger.info("Loaded %d rows. Sending to %s%s …", len(rows), args.base_url, ENDPOINT)

    t0 = time.perf_counter()
    results = asyncio.run(predict_batch(rows, args.base_url))
    elapsed = time.perf_counter() - t0

    # Summary stats
    n_emergency = sum(1 for r in results if str(r.get("emergency", "")).lower() == "true")
    n_error = sum(1 for r in results if r.get("care_type") == "ERROR")
    n_out_of_scope = sum(1 for r in results if str(r.get("in_scope", "true")).lower() == "false")
    logger.info(
        "Done: %d rows in %.1fs  |  emergency=%d  out_of_scope=%d  errors=%d",
        len(results), elapsed, n_emergency, n_out_of_scope, n_error,
    )

    write_csv(args.output_csv, results)

    # Non-zero exit if any errors
    if n_error:
        logger.error("%d rows failed prediction — check output for 'ERROR' values.", n_error)
        sys.exit(1)


if __name__ == "__main__":
    main()
