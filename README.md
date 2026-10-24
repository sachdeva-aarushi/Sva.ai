# sva.ai: Autonomous Care Navigation and Caregiver Matching Engine

A production-grade, four-surface care navigation system engineered for India's multilingual, distributed healthcare infrastructure. sva.ai accepts unconstrained natural language complaints across voice telephony, WhatsApp messaging, web, and mobile, executing clinical triage and deterministic multi-signal caregiver matching in under sixty seconds.

---

## 1. Executive Summary

India's home healthcare sector is valued at USD 7.2 billion in 2026, projected to expand to USD 16.8 billion by 2033 at a 13% CAGR. Concurrently, the global AI-powered clinical triage market is projected to reach USD 12.4 billion by 2033. Despite this market depth, over 600 million citizens across Tier-1, Tier-2, and rural districts remain excluded from structured home health ecosystems due to literacy, linguistic, and operational friction.

sva.ai (derived from the Sanskrit *sva*, meaning "self" or "one's own") establishes an automated care navigation layer positioned between distressed patients and distributed healthcare providers. Built on a modular service architecture, the system unifies telephony (Exotel + Sarvam AI), asynchronous messaging (Meta Cloud WhatsApp API), and web/mobile touchpoints over a high-performance Python/FastAPI backend.

The platform eliminates heuristic guesswork and manual broker delays through:
* Structured multilingual symptom normalization.
* Sub-50ms deterministic clinical triage with an un-overridable emergency red-flag circuit breaker.
* Multi-signal caregiver ranking combining Haversine geospatial proximity, clinical category compatibility, slot availability, dialect alignment, and historical performance.
* Atomic, race-condition-safe booking campaign orchestration with automated cascading retries.

---

## 2. Problem Strata

Indian families encounter three structural failures when an acute health incident manifests at home:

```
+-------------------------------------------------------------------------------+
|                             STRUCTURAL FAILURES                               |
+-------------------------------------------------------------------------------+
|                                                                               |
|  1. Care Type Ambiguity                                                       |
|     Patients cannot differentiate clinical acuity (ER vs. Paramedic vs.       |
|     Home Nurse vs. GP Teleconsult).                                           |
|     Result: Over-utilization of tertiary ERs for routine interventions,       |
|     causing overcrowding and financial distress.                              |
|                                                                               |
|  2. The Linguistic Wall                                                        |
|     India operates with 22 scheduled languages and thousands of regional      |
|     dialects. Conventional digital health portals require English typing.     |
|     Result: Low-literacy and elderly populations cannot interact with modern   |
|     applications, defaulting to informal medical shops.                       |
|                                                                               |
|  3. Manual and Opaque Supply Matching                                         |
|     Home caregiver networks operate through fragmented agency coordinators.   |
|     Allocation relies on manual telephone trees with 2 to 6 hour latencies.   |
|     Result: Sub-40% caregiver utilization and preventable acute progression.  |
|                                                                               |
+-------------------------------------------------------------------------------+
```

### Impacted Demographics

* **Elderly Patients (Ages 65+)**: Monolingual, non-digital natives using basic feature phones (e.g., JioPhone) who experience recurring delays in vital medical procedures.
* **Displaced Adult Children (Ages 28–45)**: Urban professionals managing elderly parents residing in Tier-2/3 cities, requiring remote care dispatch and transparent status tracking.
* **First-Time Home Care Consumers (Ages 35–55)**: Families navigating sudden post-operative or chronic care needs with zero institutional guidance.
* **Home Healthcare Providers**: Qualified nurses and paramedics whose utilization and geographical routing are impaired by manual brokerage.

---

## 3. System Solution and Architectural Strata

sva.ai structures the care navigation loop into four access surfaces supported by three core AI and algorithmic modules, exposed via a clean REST API contract.

```
+---------------------------------------------------------------------------------------+
|                                   SURFACE STRATA                                      |
+---------------------------+---------------------------+-------------------------------+
| Surface 1: Voice Agent    | Surface 2: WhatsApp Bot   | Surface 3 & 4: Web / Mobile   |
| Exotel PSTN + Sarvam AI   | Meta Cloud WhatsApp API   | React 18 PWA + React Native   |
| Auto-detect 11 Languages  | Asynchronous Chat Engine  | Real-Time Ops & Patient UI    |
+---------------------------+---------------------------+-------------------------------+
                                          |
                                          v
+---------------------------------------------------------------------------------------+
|                               API GATEWAY & ROUTING STRATA                            |
| FastAPI Asynchronous Application / Python 3.10+ / Structured Middleware / Auth        |
+---------------------------------------------------------------------------------------+
        |                                 |                                 |
        v                                 v                                 v
+-----------------------+ +-----------------------------+ +-----------------------------+
| MODULE 1: SMART INTAKE| | MODULE 2: CLINICAL TRIAGE   | | MODULE 3: CAREGIVER RANKER  |
| Semantic Structuring  | | Deterministic Classifier    | | Multi-Signal Mathematical   |
| Hinglish / Indian NLP | | Red-Flag Emergency Breaker  | | Engine (Haversine + Slots)  |
+-----------------------+ +-----------------------------+ +-----------------------------+
        |                                 |                                 |
        +---------------------------------+---------------------------------+
                                          |
                                          v
+---------------------------------------------------------------------------------------+
|                              CAMPAIGN & ORCHESTRATION LAYER                           |
| Batch Dispatcher / Lock-Protected Booking Engine / Outbox Pattern Notification Queue |
+---------------------------------------------------------------------------------------+
        |                                                                   |
        v                                                                   v
+-----------------------------------+   +-----------------------------------------------+
| PERSISTENCE & CACHING             |   | INTELLIGENCE & SURVEILLANCE                   |
| Repository Abstraction Layer      |   | TinyFish Scraping & Post-Care Monitoring      |
| Supabase (PostgreSQL) / In-Memory |   | 24-Hour Webhook Follow-up Loop                |
+-----------------------------------+   +-----------------------------------------------+
```

---

## 4. End-to-End Workflow Specifications

The system enforces a ten-step deterministic state machine from initial distress contact to completed care delivery and follow-up.

```
[Patient Distress]
       |
       v
(Step 1: Multi-Channel Intake)
  - Telephony / WhatsApp / Mobile / Web input
  - Phone masking (+91-XXXXX-3344) and location normalization
       |
       v
(Step 2: Symptom Extraction & Clinical Triage)
  - Extraction: {symptom, duration, severity, flags}
  - Red-Flag Detection Matrix
       |
       +---> [CRITICAL RED FLAG DETECTED?]
       |            |
       |           YES -> Emergency Hard Stop: Call 108 / Hospital Dispatch
       |            |
       |            NO
       v            v
(Step 3: Caregiver Discovery via TinyFish & Repositories)
  - Criteria: Care Category, City, Coordinates, Verification Status
       |
       v
(Step 4: Multi-Signal Caregiver Ranking)
  - Score = 0.35*Skill + 0.25*Distance + 0.20*Availability + 0.10*Language + 0.10*Rating
  - Strict zero-assumption availability policy
       |
       v
(Step 5: Matching Campaign Creation)
  - Batching: Top N (default: 5) eligible candidates
  - Campaign State -> AWAITING_RESPONSES
       |
       v
(Step 6: Outbox Messaging Dispatch)
  - Provider-neutral message queue (QUEUED -> ATTEMPTED -> DELIVERED)
       |
       v
(Step 7: Caregiver Response Processing)
       |
       +---> [Caregiver Declines / Expires?]
       |            |
       |           YES -> (Step 9: Cascading Batch Retries)
       |            |     - Dispatches Batch N+1 without duplicate contact
       |            |     - Returns explicit NO_MATCH_FOUND if pool exhausted
       |            |
       |            NO (Caregiver Accepts)
       v            v
(Step 8: Atomic Booking Claim)
  - Synchronization Lock acquires sole ownership
  - Exactly 1 confirmed booking generated
  - Remaining batch requests marked WITHDRAWN
  - Competing caregiver withdrawal notices dispatched
  - Patient confirmation queued
       |
       v
(Step 10: Post-Care Follow-up Loop)
  - 24-hour TinyFish automated WhatsApp survey
  - Deterioration detection triggers re-triage escalation
```

---

## 5. Core AI and Algorithmic Modules

### Module 1: Smart Structured Intake

Unstructured voice transcripts and chat inputs in Hinglish and regional dialects are parsed into verified clinical schema objects.

* **Backbone Model**: Claude API (`claude-sonnet-4-6`) called with constrained JSON schemas, supplemented by an active offline rule-based clinical NER parser (`DeterministicSymptomExtractor`).
* **Input Example**:
  `"Mere bete ko kal raat se pet mein dard hai, thodi ulti bhi hui, aur usne khaana nahi khaya."`
* **Structured Output Representation**:
  ```json
  {
    "extracted_symptoms": [
      {
        "symptom": "abdominal_pain",
        "duration": "since last night (~12 hours)",
        "severity": "moderate",
        "flags": []
      },
      {
        "symptom": "vomiting",
        "duration": "since last night (~12 hours)",
        "severity": "moderate",
        "flags": []
      },
      {
        "symptom": "anorexia_loss_of_appetite",
        "duration": "since last night (~12 hours)",
        "severity": "moderate",
        "flags": []
      }
    ],
    "cluster_inference": "pediatric_acute_abdominal_triad",
    "minimal_follow_up": "Kya bachhe ko bukhar ya chhoone par tez dard hai?"
  }
  ```
* **Minimal Question Selector**: Employs an information-gain filter. If the initial statement contains adequate clinical indicators, zero follow-up questions are generated. Ambiguous presentations trigger a hard maximum of two targeted questions.

---

### Module 2: Clinical Triage and Emergency Circuit Breaker

Triage classification is executed by a deterministic, low-latency classifier operating under 50 milliseconds to eliminate LLM response latency and hallucination risks during acute caller distress.

```
+-------------------------------------------------------------------------------+
|                       CLINICAL TRIAGE TAXONOMY MATRIX                         |
+------------------+------------------+--------------------+--------------------+
| Clinical State   | Care Category    | Target Urgency     | Routing Action     |
+------------------+------------------+--------------------+--------------------+
| Acute Chest Pain | EMERGENCY        | IMMEDIATE          | Hard Stop: Call 108|
| + Diaphoresis    |                  |                    | Hospital Transfer  |
+------------------+------------------+--------------------+--------------------+
| Acute Dyspnea /  | EMERGENCY        | IMMEDIATE          | Hard Stop: Call 108|
| Unresponsive     |                  |                    | Hospital Transfer  |
+------------------+------------------+--------------------+--------------------+
| Musculoskeletal  | PARAMEDIC        | IMMEDIATE          | Paramedical Field  |
| Trauma / Fall    |                  |                    | Stabilization Unit |
+------------------+------------------+--------------------+--------------------+
| High Fever /     | NURSE            | SAME_DAY           | Home Nursing Visit |
| IV Drip / Wound  |                  |                    | & Vital Monitoring |
+------------------+------------------+--------------------+--------------------+
| Sub-Acute Rash / | GP_TELECONSULT   | ROUTINE / SAME_DAY | General Medical    |
| Mild Migraine    |                  |                    | Video Consultation |
+------------------+------------------+--------------------+--------------------+
```

#### The Safety-First Emergency Rule
If any symptom object contains `RED_FLAG` conditions (such as chest pain combined with sweating, sudden loss of vision, severe hemorrhage, or respiratory failure), the engine triggers an un-overridable exception:
```python
if red_flags:
    return TriageAssessment(
        care_category=CareCategory.EMERGENCY,
        urgency=UrgencyLevel.IMMEDIATE,
        is_emergency=True,
        safety_escalation=EmergencySafetyPlan(
            call_number="108",
            nearest_hospital_guidance="Proceed immediately to nearest emergency department.",
            critical_warning="CRITICAL: Emergency condition detected. Do not wait for home care."
        )
    )
```
Standard caregiver matching campaigns are blocked for emergency classifications.

---

### Module 3: Deterministic Multi-Signal Caregiver Ranking Engine

The matching engine enforces a two-tier evaluation model: hard eligibility gating followed by weighted multi-signal scoring.

#### Tier 1: Hard Eligibility Gating (Mandatory Exclusion Filters)
Candidates failing any of the following criteria receive an immediate `eligible = False` flag with score `0.0` and explicit exclusion logging:
1. **Care Category Alignment**: Candidate's licensed capability must match triage output (e.g., a paramedic cannot satisfy an infusion nursing case).
2. **Geographical Boundary**: Distance $D \le R_{\text{max}}$ (default: 30.0 km).
3. **Credential Verification**: Candidates marked `UNVERIFIED` are excluded.

#### Tier 2: Mathematical Scoring Function
Eligible candidates are scored according to the standardized multi-criteria weight distribution:

$$\text{Score} = w_{\text{skill}} S_{\text{skill}} + w_{\text{dist}} S_{\text{dist}} + w_{\text{avail}} S_{\text{avail}} + w_{\text{lang}} S_{\text{lang}} + w_{\text{rating}} S_{\text{rating}}$$

```
+-------------------------------------------------------------------------------+
|                       SCORING SIGNAL SPECIFICATIONS                           |
+---------------------+--------+------------------------------------------------+
| Signal Component    | Weight | Formulation / Evaluation Criteria              |
+---------------------+--------+------------------------------------------------+
| Skill Match         | 0.35   | Category base (0.8) + specific symptom overlap |
| Distance Score      | 0.25   | Linear Haversine decay: max(0.0, 1.0 - (d / R))|
| Availability Slot   | 0.20   | 1.0 if explicit requested slot; 0.0 if missing |
| Language Match      | 0.10   | 1.0 primary dialect; 0.7 Hinglish; 0.0 mismatch|
| Historical Rating   | 0.10   | Normalized scale: rating / 5.0                 |
+---------------------+--------+------------------------------------------------+
```

#### Geodesic Haversine Formulation
Distances are calculated across ellipsoidal space:

$$\Delta\phi = \phi_2 - \phi_1, \quad \Delta\lambda = \lambda_2 - \lambda_1$$

$$a = \sin^2\left(\frac{\Delta\phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta\lambda}{2}\right)$$

$$c = 2 \cdot \text{atan2}\left(\sqrt{a}, \sqrt{1-a}\right), \quad d = R_{\text{earth}} \cdot c \quad (R_{\text{earth}} = 6371.0\text{ km})$$

#### Zero-Assumption Availability Rule
Missing calendar availability is never inferred. If a caregiver profile omits confirmed scheduling for the requested window, $S_{\text{avail}} = 0.0$. Scores are never presented as probability distributions.

#### Explainability Engine
Every match generates a human-readable justification string:
`"Ritu Sharma is 2.1 km away, speaks Hindi, has a 4.9 star rating, and is available for today_2pm."`

---

## 6. Campaign Orchestration and Concurrency Model

### State Machine Lifecycle

Matching campaigns and availability inquiries transition through strictly validated states:

```
+-------------------------------------------------------------------------------+
|                        CAMPAIGN STATE TRANSITIONS                             |
+-------------------------------------------------------------------------------+
|                                                                               |
|  [CREATED]                                                                    |
|     |                                                                         |
|     v                                                                         |
|  [DISCOVERING] ---> (Discovery Failure) ---> [DISCOVERY_FAILED]               |
|     |                                                                         |
|     v                                                                         |
|  [RANKING] --------> (Zero Eligible) ------> [NO_MATCH_FOUND]                 |
|     |                                                                         |
|     v                                                                         |
|  [AWAITING_RESPONSES] <----+                                                  |
|     |                      |                                                  |
|     +---> (Batch Timeout / |                                                  |
|     |      All Declined) --+-> [RETRYING]                                     |
|     |                               |                                         |
|     |                               +-> (Pool Exhausted) -> [NO_MATCH_FOUND]  |
|     |                                                                         |
|     +---> (Caregiver Accepts) ----> [BOOKED]                                  |
|     |                                                                         |
|     +---> (Coordinator Cancels) --> [CANCELLED]                               |
|     |                                                                         |
|     +---> (Coordinator Pauses) ---> [PAUSED]                                  |
|                                                                               |
+-------------------------------------------------------------------------------+
```

### Atomic Claim and Concurrency Isolation

To resolve simultaneous acceptances from multiple caregivers within an active dispatch batch, sva.ai implements atomic reservation isolation.

```
Caregiver A (Accepts) -----\
                            +---> [Asynchronous Lock / DB Atomic Transaction]
Caregiver B (Accepts) -----/               |
                                           v
                        [Check Campaign State == AWAITING_RESPONSES?]
                                   /               \
                                 YES                NO (Already Booked)
                                 /                    \
              +-------------------------+     +-------------------------------+
              | Caregiver A Claims Slot |     | Caregiver B Rejected          |
              | 1. Status -> BOOKED     |     | HTTP 409 Conflict             |
              | 2. Create Single Booking|     | "Slot already claimed"        |
              | 3. Other Reqs -> WITHDRAWN    +-------------------------------+
              | 4. Queue Outbox Notices |
              +-------------------------+
```

In persistent PostgreSQL/Supabase deployments, this is enforced through row-level conditional locks:
```sql
UPDATE matching_campaigns
SET status = 'BOOKED', winning_caregiver_id = :caregiver_id, updated_at = NOW()
WHERE id = :campaign_id AND winning_caregiver_id IS NULL;
```

---

## 7. External Integrations and Provider Interfaces

```
+-------------------------------------------------------------------------------+
|                        INTEGRATION ARCHITECTURE                               |
+---------------------+-------------------------+-------------------------------+
| Subsystem           | Technology / Provider   | Responsibility                |
+---------------------+-------------------------+-------------------------------+
| Telephony Voice Bot | Exotel WebSocket +      | Inbound PSTN call answering,  |
|                     | Sarvam saaras:v4 STT +  | 11 Indian language streaming, |
|                     | Sarvam bulbul:v4 TTS    | spoken diagnosis readout      |
+---------------------+-------------------------+-------------------------------+
| Conversational Bot  | Meta Cloud WhatsApp API | Two-way automated intake,     |
|                     | Twilio Sandbox          | follow-up assessment surveys  |
+---------------------+-------------------------+-------------------------------+
| Market Intelligence | TinyFish Web Scraping & | Real-time profile extraction  |
| & Surveillance      | Webhook Monitors        | from public healthcare hubs;  |
|                     |                         | 24-hour post-care check-in    |
+---------------------+-------------------------+-------------------------------+
| Reasoning Layer     | Claude Sonnet 4.6       | Contextual clinical extraction|
|                     | (Anthropic API)         | and structured entity mapping |
+---------------------+-------------------------+-------------------------------+
```

### Notification Outbox Pattern
Messages dispatched to external gateways are processed through an isolated outbox pipeline. Delivery state tracking guarantees that an operational failure in SMS/WhatsApp networks does not roll back a confirmed clinical booking.

```
+-------------------------------------------------------------------------------+
|                       OUTBOX MESSAGE LIFECYCLE                                |
+-------------------------------------------------------------------------------+
|                                                                               |
|  [Inquiry Triggered]                                                          |
|         |                                                                     |
|         v                                                                     |
|  [State: QUEUED]                                                              |
|         |                                                                     |
|         v                                                                     |
|  [State: ATTEMPTED] (Attempts: N + 1)                                         |
|         |                                                                     |
|         +---------------------------+                                         |
|         |                           |                                         |
|         v                           v                                         |
|  [State: DELIVERED]         [State: FAILED]                                   |
|  (Confirmed receipt)        (Records provider error;                          |
|                              Schedules exponential backoff)                   |
|                                                                               |
+-------------------------------------------------------------------------------+
```

---

## 8. REST API Specification

All services are exposed via versioned endpoints under `/api/v1`.

### Intake and Clinical Triage

```
+-------------------------------------------------------------------------------+
| Verb  | Route                         | Purpose                               |
+-------+-------------------------------+---------------------------------------+
| POST  | /api/v1/intake                | Ingests raw complaint and demographics|
| GET   | /api/v1/intake/{case_id}      | Retrieves normalized patient case     |
| PATCH | /api/v1/intake/{case_id}      | Updates clinical or demographic fields|
| POST  | /api/v1/intake/{case_id}/sym  | Submits incremental symptom updates   |
| POST  | /api/v1/triage/assess         | Executes clinical triage classification|
| GET   | /api/v1/triage/{case_id}      | Retrieves existing triage evaluation  |
+-------------------------------------------------------------------------------+
```

### Matching Engine and Campaign Orchestration

```
+-------------------------------------------------------------------------------+
| Verb  | Route                         | Purpose                               |
+-------+-------------------------------+---------------------------------------+
| POST  | /api/v1/matching/recommend    | Generates ranked caregiver list       |
| POST  | /api/v1/campaigns             | Initializes batched outreach campaign |
| GET   | /api/v1/campaigns/{id}        | Inspects active campaign and requests |
| POST  | /api/v1/campaigns/{id}/pause  | Halts outbound candidate inquiries   |
| POST  | /api/v1/campaigns/{id}/resume | Resumes paused outreach campaign      |
| POST  | /api/v1/campaigns/{id}/cancel | Cancels campaign; withdraws requests  |
| POST  | /api/v1/campaigns/{id}/progress| Evaluates timeouts; triggers retry  |
+-------------------------------------------------------------------------------+
```

### Availability Requests and Bookings

```
+-------------------------------------------------------------------------------+
| Verb  | Route                         | Purpose                               |
+-------+-------------------------------+---------------------------------------+
| GET   | /api/v1/requests              | Lists all caregiver inquiry requests  |
| GET   | /api/v1/requests/{id}         | Retrieves specific request details    |
| POST  | /api/v1/requests/{id}/respond | Submits caregiver ACCEPT or DECLINE   |
| GET   | /api/v1/bookings              | Lists confirmed patient bookings      |
| GET   | /api/v1/bookings/{id}         | Retrieves individual booking record   |
| POST  | /api/v1/bookings/{id}/cancel  | Cancels confirmed caregiver visit     |
| GET   | /api/v1/outbox                | Audits notification delivery logs     |
+-------------------------------------------------------------------------------+
```

### Voice Telephony Inbound

```
+-------------------------------------------------------------------------------+
| Verb  | Route                         | Purpose                               |
+-------+-------------------------------+---------------------------------------+
| GET   | /voice/health                 | Zero-latency health probe for Exotel  |
| POST  | /voice/submit                 | Handles Exotel Voicebot webhook       |
+-------------------------------------------------------------------------------+
```

---

## 9. Competitive Landscape and Unique Selling Propositions

```
+-----------------------------------------------------------------------------------------+
|                               COMPETITIVE MATRIX                                        |
+-------------------------+---------+-----------+----------------+------------------------+
| Feature / Capability    | Portea  | MediBuddy | 1mg Home Care  | sva.ai                 |
+-------------------------+---------+-----------+----------------+------------------------+
| Basic Phone Voice Access| No      | No        | No             | Yes (Exotel + Sarvam)  |
| Multilingual (11 Langs) | No      | English   | English/Hindi  | Yes (Auto-detected)    |
| Red-Flag Circuit Breaker| No      | No        | No             | Yes (Hard-coded 108)   |
| Algorithmic Matching    | Manual  | Teleconsult| Manual Booking| Yes (Multi-Signal <60s)|
| Match Explainability    | None    | None      | None           | Built-in Spoken Reason |
| Post-Care Surveillance  | Manual  | None      | None           | Automated (TinyFish)   |
+-------------------------+---------+-----------+----------------+------------------------+
```

### Unique Selling Propositions (USPs)
1. **Zero-App Accessibility**: Operates across low-cost feature phones (e.g., JioPhone) via PSTN telephony without data connectivity or app installation.
2. **Deterministic Safety Architecture**: Hard stop emergency detection guarantees that life-threatening symptoms cannot be under-triaged into routine home care.
3. **Transparent Algorithmic Explainability**: Delivers immediate verbal justification for caregiver selection, establishing user trust in high-distress scenarios.
4. **Omnichannel Unified Session State**: A case initiated over voice telephony seamlessly reflects across WhatsApp outreach and hospital coordinator web panels.

---

## 10. Local Development and Verification

### Environment Configuration

Clone repository and initialize Python virtual environment:
```bash
git clone https://github.com/j25aiml192-hash/Sva.ai.git
cd Sva.ai

python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

Create local environment definition from template:
```bash
cp .env.example .env
```

### Test Suite Execution

The repository maintains full regression test coverage validating distance formulations, triage logic, multi-signal scoring, batching progress, and concurrent booking isolation:

```bash
python -m pytest -v
```

```
============================== test session summary ==============================
backend/tests/test_api_integration.py::test_full_patient_to_booking_workflow PASSED
backend/tests/test_api_integration.py::test_emergency_case_blocks_regular_matching PASSED
backend/tests/test_booking_concurrency.py::test_single_acceptance_creates_exact_one_booking PASSED
backend/tests/test_booking_concurrency.py::test_concurrent_caregiver_acceptances_prevent_duplicate_bookings PASSED
backend/tests/test_booking_concurrency.py::test_late_acceptance_after_booking_is_rejected PASSED
backend/tests/test_campaign_orchestration.py::test_campaign_start_and_batch_dispatch PASSED
backend/tests/test_campaign_orchestration.py::test_campaign_pause_and_resume PASSED
backend/tests/test_campaign_orchestration.py::test_campaign_cancel_withdraws_pending_requests PASSED
backend/tests/test_campaign_orchestration.py::test_campaign_decline_retry_and_exhaustion PASSED
backend/tests/test_distance.py::test_haversine_distance_same_point PASSED
backend/tests/test_distance.py::test_haversine_distance_known_coordinates PASSED
backend/tests/test_distance.py::test_haversine_distance_with_none_coordinates PASSED
backend/tests/test_distance.py::test_haversine_symmetry PASSED
backend/tests/test_intake.py::test_intake_creation_and_phone_masking PASSED
backend/tests/test_intake.py::test_intake_city_default_coordinates PASSED
backend/tests/test_intake.py::test_intake_update_case PASSED
backend/tests/test_matching_engine.py::test_mandatory_eligibility_care_category_mismatch PASSED
backend/tests/test_matching_engine.py::test_mandatory_eligibility_distance_exceeded PASSED
backend/tests/test_matching_engine.py::test_mandatory_eligibility_unverified_caregiver PASSED
backend/tests/test_matching_engine.py::test_strict_availability_scoring PASSED
backend/tests/test_matching_engine.py::test_language_compatibility PASSED
backend/tests/test_matching_engine.py::test_deterministic_ranking_order PASSED
backend/tests/test_matching_engine.py::test_empty_candidates_returns_empty_list PASSED
backend/tests/test_messaging_outbox.py::test_messaging_queued_state_distinction PASSED
backend/tests/test_messaging_outbox.py::test_messaging_delivered_state PASSED
backend/tests/test_messaging_outbox.py::test_messaging_failed_state_recording PASSED
backend/tests/test_triage.py::test_emergency_chest_pain_and_sweating PASSED
backend/tests/test_triage.py::test_emergency_unresponsive_patient PASSED
backend/tests/test_triage.py::test_paramedic_trauma_routing PASSED
backend/tests/test_triage.py::test_nurse_routing_for_fever_and_minimal_followup PASSED
backend/tests/test_voice_api.py::test_voice_health PASSED
backend/tests/test_voice_api.py::test_voice_submit_no_data PASSED
backend/tests/test_voice_api.py::test_voice_submit_missing_chief_complaint PASSED
backend/tests/test_voice_api.py::test_voice_submit_missing_city PASSED
backend/tests/test_voice_api.py::test_voice_submit_json_success PASSED
backend/tests/test_voice_api.py::test_voice_submit_form_data PASSED
backend/tests/test_voice_api.py::test_voice_submit_query_params PASSED
backend/tests/test_voice_api.py::test_voice_submit_no_match_found PASSED
backend/tests/test_voice_api.py::test_voice_submit_exception_handling PASSED
============================== 39 passed in 0.59s ==============================
```

### Running Server Locally

```bash
uvicorn main:app --reload --port 8000
```

Open interactive Swagger documentation:
`http://localhost:8000/docs`

---

## 11. Production Deployment Architecture

The backend is pre-configured for containerized deployment on cloud infrastructure (Render, Railway, or AWS ECS):

* **Entrypoint Specification**: `main.py` bootstraps path resolution for root and backend layers.
* **Procfile**: `web: uvicorn main:app --host 0.0.0.0 --port $PORT`
* **Infrastructure Manifest**: `render.yaml` declares service runtime, Python 3.11 build commands, and production flags.
* **Database Interoperability**: Repository interfaces (`IPatientCaseRepository`, `IMatchingCampaignRepository`, `IBookingRepository`) allow hot-swapping between the high-throughput development in-memory tier and persistent Supabase / PostgreSQL instances.
