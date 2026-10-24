# ADR-001: Architecture Layout and Module Responsibilities (Single Backend Package)

## Status
**Accepted** (Oct 25, 2026)

## Context
Previously, the repository contained duplicate and competing code trees (`api/`, `engine/`, `service/`, and `db/` at the repository root alongside `backend/app/...`) stitched together by dynamic `try/except ImportError` shims. These root modules drifted over time, introduced hardcoded credentials, and made it difficult to enforce deterministic safety guarantees across platforms.

Furthermore, `sva.ai` is a care-navigation and emergency-escalation system operating in India's multilingual and high-stakes healthcare environment. To ensure reliability, safety invariants must be structurally enforced by code boundaries:
1. Deterministic safety and emergency paths must not depend on LLMs or external network I/O.
2. Clinical rules must be verifiable as structured data (`knowledge/`).
3. External side effects (outbound calls, WhatsApp, push) must be isolated behind interfaces and routed through an idempotent outbox.

## Decision
1. **Single Backend Package**:
   - The duplicated root-level directories (`api/`, `engine/`, `service/`, `db/`) are deleted.
   - `backend/app` is the single package and single source of truth for all backend logic.
   - Root `main.py`, `Procfile`, and `render.yaml` execute `uvicorn` using `backend/app`.
   - All `try/except ImportError` shims are removed in favor of clean `app.*` imports.

2. **Target Architecture Layout (`backend/app/`)**:
   Per `AGENTS.md` Section 3, the backend modules are organized into distinct layers:

   | Layer / Directory | Primary Modules | Responsibility & Safety Guarantees |
   |---|---|---|
   | `agents/` | `orchestrator.py`, `state.py`, `intent.py`, `intake.py`, `triage.py`, `matching.py`, `booking.py`, `emergency.py`, `verifier.py`, `followup.py` | **Pure logic only** `(state, input) -> (state, output)`. Zero network I/O or database calls inside agents to make them 100% unit-testable and deterministic. |
   | `safety/` | `gate.py`, `lexicon_*.py`, `negation.py`, `mental_health.py` | **Deterministic safety gate** (<10 ms execution). Handles red-flag keyword detection with negation awareness and dedicated mental health / self-harm safeguarding paths. LLMs may only escalate urgency, never clear red flags. |
   | `llm/` | `router.py`, `schemas.py`, `prompts/*.md` | Provider routing with strict fallbacks (`Groq` -> `Gemini` -> rules-based fallback). Enforces strict JSON-schema outputs, 4s timeouts, 1 retry, and deterministic fallback. |
   | `knowledge/` | `red_flags.yaml`, `question_bank.yaml`, `care_taxonomy.yaml`, `skill_ontology.yaml`, `helplines.yaml`, `audience_profiles.yaml`, `templates/*.j2` | **Clinical knowledge as DATA**. Decouples medical classification and outreach scripts from code; any change requires an accompanying clinical test case. Templates ensure no free-form LLM text is delivered to third parties. |
   | `integrations/` | `telephony/` (`base.py`, `twilio_provider.py`, `exotel_provider.py`), `messaging/` (`base.py`, `greenapi_provider.py`, `twilio_wa_provider.py`), `stt_tts/`, `push/` | Abstract provider interfaces and external client implementations for voice calls, WhatsApp messages, speech processing, and push notifications. |
   | `services/` | `emergency_service.py`, `caregiver_service.py`, `booking_service.py` | Business services orchestrating database state transitions, campaign lifecycles, atomic booking claims, and outbox event dispatch. |
   | `api/v1/` | `chat.py`, `sos.py`, `incidents.py`, `caregivers.py`, `bookings.py`, `contacts.py`, `carecompass.py` | FastAPI HTTP routing for patient mobile apps, caregiver dashboard, and the CareCompass hackathon schema contract. |
   | `api/webhooks/` | `whatsapp.py`, `twilio_voice.py`, `twilio_status.py` | Inbound webhooks from telephony and messaging providers with cryptographic signature/secret verification and idempotency. |
   | `jobs/` | `tick.py` | Cron-driven internal worker invoked via `POST /internal/tick` to advance outbox retries, caregiver timeouts, check-ins, and request expirations. |

## Consequences
- **Security**: No secrets or API credentials reside in code; all configuration is read from environment variables.
- **Maintainability**: Clear architectural boundaries with explicit dependencies. Agents are pure functions, allowing fast test execution and reliable mock testing.
- **Contract Adherence**: Enables automatic generation of `contracts/openapi.json` to keep client SDKs (Expo mobile app) synchronized with backend types.
- **Safety**: Architectural separation ensures that emergency detection, red-flag escalation, and emergency communications remain zero-LLM and fail-safe.
