"""
backend/app/llm/router.py

Tiered LLM Router adhering to AGENTS.md conventions:
  1. Groq (llama-3.1-8b-instant or llama-3.3-70b-versatile) — primary fast tier
  2. Gemini (gemini-1.5-flash / gemini-2.0-flash) — secondary fallback tier
  3. Deterministic rules fallback — safety net when quota is exhausted or offline

Invariants:
  - 4.0 second timeout per provider call
  - 1 retry per tier
  - Structured JSON schema output parsed to Pydantic
  - Logs prompt_version and latency_ms
  - Zero unhandled exceptions: failures return None so caller invokes deterministic rules
"""
from __future__ import annotations

import json
import time
import logging
from typing import Optional, Type, TypeVar
import httpx
from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMRouter:
    def __init__(
        self,
        groq_api_key: Optional[str] = None,
        gemini_api_key: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
    ):
        self.groq_api_key = groq_api_key if groq_api_key is not None else settings.GROQ_API_KEY
        self.gemini_api_key = gemini_api_key if gemini_api_key is not None else settings.GEMINI_API_KEY
        self.timeout = timeout_seconds or settings.LLM_TIMEOUT_SECONDS

    async def complete_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        prompt_version: str = "v1",
        groq_model: str = "llama-3.1-8b-instant",
        gemini_model: str = "gemini-1.5-flash",
    ) -> Optional[T]:
        """
        Attempts structured completion via Groq -> Gemini -> None (rules fallback).
        """
        # Tier 1: Groq
        if self.groq_api_key:
            res = await self._call_groq_with_retry(
                prompt=prompt,
                response_model=response_model,
                system_prompt=system_prompt,
                prompt_version=prompt_version,
                model=groq_model,
            )
            if res is not None:
                return res

        # Tier 2: Gemini
        if self.gemini_api_key:
            res = await self._call_gemini_with_retry(
                prompt=prompt,
                response_model=response_model,
                system_prompt=system_prompt,
                prompt_version=prompt_version,
                model=gemini_model,
            )
            if res is not None:
                return res

        logger.debug("All LLM tiers skipped or failed for prompt_version=%s. Falling back to rules.", prompt_version)
        return None

    async def _call_groq_with_retry(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str],
        prompt_version: str,
        model: str,
    ) -> Optional[T]:
        for attempt in range(2):  # 1 initial + 1 retry
            start_t = time.perf_counter()
            try:
                messages = []
                schema_json = json.dumps(response_model.model_json_schema())
                sys_msg = (system_prompt or "") + f"\n\nYou MUST respond with valid JSON matching this schema:\n{schema_json}"
                messages.append({"role": "system", "content": sys_msg})
                messages.append({"role": "user", "content": prompt})

                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    resp = await client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {self.groq_api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": model,
                            "messages": messages,
                            "temperature": 0.0,
                            "response_format": {"type": "json_object"},
                        },
                    )

                latency_ms = (time.perf_counter() - start_t) * 1000
                if resp.status_code == 200:
                    payload = resp.json()
                    content = payload["choices"][0]["message"]["content"]
                    data = json.loads(content)
                    validated = response_model.model_validate(data)
                    logger.info(
                        "LLM success provider=groq model=%s version=%s latency=%.1fms attempt=%d",
                        model, prompt_version, latency_ms, attempt + 1,
                    )
                    return validated
                else:
                    logger.warning(
                        "Groq call failed status=%d body=%s latency=%.1fms attempt=%d",
                        resp.status_code, resp.text[:200], latency_ms, attempt + 1,
                    )
            except Exception as exc:
                latency_ms = (time.perf_counter() - start_t) * 1000
                logger.warning(
                    "Groq error: %s latency=%.1fms attempt=%d",
                    exc, latency_ms, attempt + 1,
                )
        return None

    async def _call_gemini_with_retry(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str],
        prompt_version: str,
        model: str,
    ) -> Optional[T]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={self.gemini_api_key}"
        for attempt in range(2):
            start_t = time.perf_counter()
            try:
                schema_json = json.dumps(response_model.model_json_schema())
                combined_prompt = (
                    f"System instructions:\n{system_prompt or ''}\n\n"
                    f"User message:\n{prompt}\n\n"
                    f"Respond ONLY with valid JSON matching schema:\n{schema_json}"
                )

                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    resp = await client.post(
                        url,
                        headers={"Content-Type": "application/json"},
                        json={
                            "contents": [{"parts": [{"text": combined_prompt}]}],
                            "generationConfig": {
                                "temperature": 0.0,
                                "responseMimeType": "application/json",
                            },
                        },
                    )

                latency_ms = (time.perf_counter() - start_t) * 1000
                if resp.status_code == 200:
                    payload = resp.json()
                    raw_text = payload["candidates"][0]["content"]["parts"][0]["text"]
                    data = json.loads(raw_text)
                    validated = response_model.model_validate(data)
                    logger.info(
                        "LLM success provider=gemini model=%s version=%s latency=%.1fms attempt=%d",
                        model, prompt_version, latency_ms, attempt + 1,
                    )
                    return validated
                else:
                    logger.warning(
                        "Gemini call failed status=%d body=%s latency=%.1fms attempt=%d",
                        resp.status_code, resp.text[:200], latency_ms, attempt + 1,
                    )
            except Exception as exc:
                latency_ms = (time.perf_counter() - start_t) * 1000
                logger.warning(
                    "Gemini error: %s latency=%.1fms attempt=%d",
                    exc, latency_ms, attempt + 1,
                )
        return None
