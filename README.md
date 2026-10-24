# sva.ai — Backend Foundation & Caregiver Matching Engine

> **sva.ai** (Sanskrit: *sva* — self, one's own) is an AI-powered care navigation and caregiver matching platform built for India's home healthcare reality.

This repository contains the **complete production-ready backend foundation** for sva.ai, built with Python, FastAPI, and a modular domain-driven architecture.

---

## 1. System Architecture & Project Layout

```
backend/
├── app/
│   ├── main.py                     # FastAPI application entry point, lifecycle, error handlers
│   ├── core/
│   │   ├── config.py               # Pydantic Settings & matching weights
│   │   └── exceptions.py           # Domain exceptions (Emergency, Concurrency, State transitions)
│   ├── domain/
│   │   ├── enums.py                # CareCategory, CampaignStatus, RequestStatus, etc.
│   │   └── models.py               # PatientCase, CaregiverProfile, Campaign, Booking, etc.
│   ├── schemas/                    # Pydantic v2 API request/response schemas
│   │   ├── intake.py               # Intake and structured symptoms
│   │   ├── triage.py               # Triage assessments and safety escalations
│   │   ├── caregiver.py            # Caregiver profiles and criteria
│   │   ├── matching.py             # Match candidates and score breakdowns
│   │   ├── campaign.py             # Campaigns and availability requests
│   │   ├── booking.py              # Confirmed bookings
│   │   └── messaging.py            # Notification outbox tracking
│   ├── repositories/
│   │   ├── base.py                 # Abstract repository interfaces (Postgres/Supabase-ready)
│   │   └── in_memory.py            # Thread-safe in-memory repository implementations
│   ├── integrations/
│   │   ├── ai/
│   │   │   ├── symptom_extractor.py    # Interface
│   │   │   └── fallback_extractor.py   # Deterministic Indian healthcare symptom extractor
│   │   ├── discovery/
│   │   │   ├── base.py                 # Caregiver discovery interface
│   │   │   └── mock_provider.py        # Realistic fixtures with explicit provenance
│   │   └── messaging/
│   │       ├── base.py                 # Provider-neutral messaging interface
│   │       └── mock_provider.py        # Outbox tracker (QUEUED -> ATTEMPTED -> DELIVERED)
│   ├── algorithms/
│   │   ├── distance.py             # Haversine great-circle distance algorithm
│   │   └── matching_engine.py      # Deterministic multi-signal caregiver ranking engine
│   ├── services/
│   │   ├── intake_service.py       # Patient case creation and normalization
│   │   ├── triage_service.py       # Clinical triage classifier and red-flag router
│   │   ├── discovery_service.py    # Caregiver search and indexing
│   │   ├── matching_service.py     # Recommendation coordination
│   │   ├── campaign_service.py     # Campaign batching and retries
│   │   ├── response_service.py     # Caregiver responses (ACCEPT / DECLINE)
│   │   └── booking_service.py      # Atomic claims and duplicate booking prevention
│   └── api/
│       ├── deps.py                 # Dependency container and injection
│       └── v1/
│           ├── api.py              # Consolidated v1 router
│           └── endpoints/          # Thin REST route handlers
└── tests/                          # Full pytest test suite (30 passing tests)
```

---

## 2. Implemented End-to-End Workflow

### Step 1: Patient Intake
* **Endpoint**: `POST /api/v1/intake`
* Accepts patient reports via voice, WhatsApp, web, or mobile.
* Normalizes details, applies city coordinates defaults if GPS is omitted, masks phone numbers for privacy (`+91-XXXXX-3344`).
* Extracts structured clinical symptoms (`{symptom, duration, severity, flags}`).

### Step 2: Clinical Triage & Safety-First Emergency Routing
* **Endpoint**: `POST /api/v1/triage/assess`
* **Care Categories**: `paramedic`, `nurse`, `gp_teleconsult`, `specialist`, `emergency`.
* **Urgency Levels**: `routine`, `same_day`, `immediate`.
* **Emergency Red Flags**:
  * Chest pain + diaphoresis (sweating)
  * Acute shortness of breath
  * Sudden loss of vision
  * Unresponsive patient / loss of consciousness
  * Severe uncontrolled bleeding
* **Safety Mechanism**: Any emergency red flag halts regular caregiver matching and triggers the **108 emergency pathway** (`EmergencySafetyPlan`) advising immediate ambulance dispatch and hospital transfer.

### Step 3: Caregiver Discovery
* Provider-neutral `ICaregiverDiscoveryProvider` interface.
* Development fixtures provide realistic caregiver profiles across Delhi NCR (nurses, paramedics, GP doctors).
* Clear data provenance (`mock_development_fixtures`) — never claims unverified sources as verified credentials.

### Step 4: Caregiver Eligibility & Multi-Signal Ranking
* **Endpoint**: `POST /api/v1/matching/recommendations`
* **Hard Eligibility Filter**:
  1. Care category match (or required clinical skills).
  2. Geographic proximity within maximum serviceable radius (`30.0 km`).
  3. Verified credentials (unverified applicants are excluded).
* **Deterministic Weighted Scoring Formula** (Product Design Document page 6):
  $$\text{Score} = 0.35 \times \text{Skill} + 0.25 \times \text{Distance} + 0.20 \times \text{Availability} + 0.10 \times \text{Language} + 0.10 \times \text{Rating}$$
* **Distance**: Computed via Haversine great-circle formula with linear proximity decay.
* **Availability**: Missing availability is **never** assumed available (strictly scores 0.0).
* **Language**: Multilingual matching for Indian regional languages (Hindi, Hinglish, Bengali, Punjabi, Tamil, Malayalam, English).
* **Explainability**: Every candidate receives human-readable reasoning (e.g. *"Ritu Sharma is 2.1 km away, speaks Hindi, has a 4.9★ rating, and is available for today_2pm."*).

### Step 5 & 6: Matching Campaigns & Messaging Outbox
* **Endpoint**: `POST /api/v1/campaigns`
* Batched availability inquiries (default batch size: 5 caregivers).
* Tracks individual requests (`PENDING`, `ACCEPTED`, `DECLINED`, `EXPIRED`, `WITHDRAWN`).
* Provider-neutral messaging outbox explicitly separates `QUEUED`, `ATTEMPTED`, `DELIVERED`, and `FAILED` states.

### Step 7 & 8: Caregiver Response & Atomic Booking
* **Endpoint**: `POST /api/v1/requests/{request_id}/respond`
* Supports `ACCEPT` and `DECLINE`.
* **Atomic Claim**: An asynchronous lock protects booking creation. When a caregiver accepts:
  1. Validates the request is still `PENDING` and not expired.
  2. Atomically sets campaign status to `BOOKED` with `winning_caregiver_id`.
  3. Creates exactly **one** confirmed booking.
  4. Automatically marks all competing pending requests as `WITHDRAWN`.
  5. Queues withdrawal notices to competing caregivers and sends confirmation to the patient.
* **Concurrency Protection**: Concurrent acceptance attempts from competing caregivers are safely rejected with `ConcurrencyConflictException` (HTTP 409).
* Late acceptances cannot claim an already booked campaign.

### Step 9: Retry with Next Candidates
* If caregivers decline or requests expire without acceptance, the campaign automatically advances to the next batch of eligible candidates (`RETRYING` $\to$ `AWAITING_RESPONSES`).
* Prevents duplicate contact within the same campaign.
* If candidate pool is exhausted, sets status to `NO_MATCH_FOUND` with explicit failure outcomes:
  * `NO_ELIGIBLE_CAREGIVERS`
  * `CAREGIVERS_DECLINED`
  * `REQUESTS_EXPIRED`
  * `DISCOVERY_FAILURE`

---

## 3. Running the Backend Locally

### Prerequisites
* Python 3.10+
* Virtual environment (recommended)

### Installation
```bash
# Clone and enter workspace
cd sva.ai

# Install dependencies
pip install -r requirements.txt
```

### Starting the Server
```bash
python -m uvicorn backend.app.main:app --reload --port 8000
```

### Accessing Documentation
* **Swagger UI (Interactive API)**: [http://localhost:8000/docs](http://localhost:8000/docs)
* **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
* **Health Check**: [http://localhost:8000/health](http://localhost:8000/health)

---

## 4. Running Tests

The test suite covers all mandatory eligibility rules, Haversine calculations, multi-signal ranking, emergency routing, campaign state progression, booking concurrency, outbox states, and end-to-end API integration.

```bash
python -m pytest backend/tests -v
```

**Results**: 30 passed in <0.5s.

---

## 5. Transition to Production Database (Supabase / PostgreSQL)

The backend strictly adheres to the **Repository Pattern** (`IPatientCaseRepository`, `IMatchingCampaignRepository`, `IBookingRepository`, etc.).

To replace the in-memory store with Supabase / PostgreSQL:
1. Implement the repository interfaces using SQLAlchemy or asyncpg/PostgREST.
2. Replace the in-memory lock in `BookingService` with conditional database updates:
   ```sql
   UPDATE matching_campaigns
   SET status = 'BOOKED', winning_caregiver_id = :caregiver_id
   WHERE id = :campaign_id AND winning_caregiver_id IS NULL;
   ```
3. Inject the database repository implementations in `backend/app/api/deps.py`.
