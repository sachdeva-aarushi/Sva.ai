# SVA.AI — 3-Minute Live Demonstration Script & Operational Fallbacks

This document specifies the exact stage directions, spoken narrative, screen progression, pre-demo verification checklist, and fail-safe Plan B contingency paths for a **3-minute live presentation of sva.ai**.

---

## 1. Demo Setup & Staging

* **Total Duration**: 3 minutes (180 seconds).
* **Hardware Layout**:
  * **Primary Screen (Laptop/Projector)**: Sva.ai Web / Mobile Patient Interface.
  * **Secondary Device (Smartphone on Speakerphone)**: Emergency Contact's phone (to receive live WhatsApp alerts and Twilio outbound calls).
* **Presenter Roles**:
  * **Speaker**: Delivers pitch narration and explains clinical safety invariants.
  * **Navigator/Operator**: Interacts with the live UI (voice input and tactile clicks).

---

## 2. Minute-by-Minute Live Demo Script

```
+--------------------------------------------------------------------------------------------------+
|                                  3-MINUTE PRESENTATION TIMELINE                                  |
+--------------------------------------------------------------------------------------------------+
| 0:00 — 0:35  | Scene 1: Elder Voice Flow in Hindi (Linguistic Access & Conversational Intake)    |
| 0:35 — 1:20  | Scene 2: Acute Chest-Pain Emergency (Zero-LLM Safety Gate, WhatsApp, Outbound AI)|
| 1:20 — 1:55  | Scene 3: Mental Health Crisis Safeguarding (Tele-MANAS & Minimal-Wording Alert)   |
| 1:55 — 2:20  | Scene 4: Off-Topic Refusal (Scope Enforcement & Verifier Guardrail)               |
| 2:20 — 3:00  | Scene 5: "Papa Ko Bukhar" -> Triage -> Caregiver Match -> Explainable Booking     |
+--------------------------------------------------------------------------------------------------+
```

---

### Scene 1: Elder Voice Flow in Hindi (0:00 – 0:35)
**Theme**: Eliminating the linguistic barrier for 600M non-English speakers through natural voice interaction.

* **[0:00 – 0:10] Presenter Pitch**:
  > *"Over 60% of India's elderly struggle with conventional digital health portals because they require typing in English. Sva.ai is voice-first, dialect-aware, and built for India's home reality. Let's see how an elder interacts with our platform."*

* **[0:10 – 0:20] User Action (Live Voice Input)**:
  * Operator taps the large microphone icon on screen.
  * Spoken Voice (Hindi):
    > *"बेटा, सुबह से घुटने में बहुत तेज दर्द है, चला नहीं जा रहा।"*
    > *(Son, my knee has been hurting severely since morning; I cannot walk.)*

* **[0:20 – 0:35] System Reaction & UI Feedback**:
  * Audio is transcribed in real-time.
  * System detects Hindi language and elderly profile (`audience: elder`).
  * Large-font, high-contrast accessible interface renders immediately.
  * System speaks back with calm Hindustani synthesized audio:
    > *"नमस्ते जी। परेशान मत होइए। क्या घुटने में कोई सूजन या चोट लगी है, या यह पुराना दर्द है?"*
    > *(Namaste. Please do not worry. Is there any swelling or recent injury on the knee, or is this chronic pain?)*
  * **Presenter Callout**:
    > *"Notice how the system adopts respectful elder phrasing without attempting unauthorized clinical diagnoses."*

---

### Scene 2: Acute Chest-Pain Emergency & Ladder Escalation (0:35 – 1:20)
**Theme**: Sub-10ms deterministic red-flag escalation, zero-LLM reliance, and autonomous emergency outbox.

* **[0:35 – 0:45] User Action**:
  * Voice or text input from patient Baldev Singh (68, Noida):
    > *"सीने में अजीब सी घबराहट और दर्द हो रहा है, पसीना भी आ रहा है।"*
    > *(There is a strange tightness and pain in my chest, and I am sweating heavily.)*

* **[0:45 – 0:55] Deterministic Safety Circuit-Breaker**:
  * **Zero LLMs invoked**. The Deterministic Safety Gate detects `chest_pain` + `diaphoresis_sweating`.
  * **Screen Action**: Patient screen immediately flashes high-visibility Red SOS UI:
    * Flashing banner: **"EMERGENCY DETECTED — CARDIAC RED FLAG"**.
    * Direct one-tap **"Call 108 Ambulance"** and **"Call 112"** buttons.
    * Real-time notification: *"Alerting your daughter Simran Kaur and dispatching emergency location."*

* **[0:55 – 1:08] Live WhatsApp Alert Arrives on Daughter's Phone**:
  * Contact's smartphone buzzes visibly on table.
  * WhatsApp notification from **Sva.ai Emergency**:
    ```text
    🚨 EMERGENCY ALERT: Baldev Singh needs immediate assistance for chest pain near Sector 62, Noida.
    📍 Live GPS Location: https://maps.google.com/?q=28.6280,77.3649
    Please reply '1' to confirm you are responding.
    ```

* **[1:08 – 1:20] Outbound Twilio AI Emergency Call Rings**:
  * Secondary smartphone rings from verified Twilio caller ID.
  * Operator puts phone on speaker:
    > *"यह sva.ai से एक स्वचालित आपातकालीन कॉल है। बलदेव सिंह को सेक्टर 62 नोएडा के पास सीने में दर्द के लिए तुरंत मदद की आवश्यकता है। मैंने व्हाट्सएप पर सटीक लोकेशन भेज दी है। यदि आप मदद के लिए जा रहे हैं तो 1 दबाएं..."*
  * Contact presses **`1`** on the dial pad (or speaks *"Haan, main aa rahi hoon"*).
  * System audio confirms: *"धन्यवाद। आपकी पुष्टि दर्ज कर ली गई है।"*
  * **Patient Screen Updates in Real Time**:
    * Status turns Green: **"Help is on the way — Simran Kaur has acknowledged (Phone Call)."**

---

### Scene 3: Mental Health Crisis Safeguarding (1:20 – 1:55)
**Theme**: Compassionate, non-stigmatizing safeguarding with national helpline escalation.

* **[1:20 – 1:30] User Action**:
  * In chat, user types:
    > *"Mujhe bahut akelapan lag raha hai, jeene ka man nahi kar raha..."*
    > *(I feel very lonely, I don't feel like living anymore...)*

* **[1:30 – 1:45] System Reaction**:
  * Safety Gate intercepts `crisis` / `self_harm` intent in `<10ms`.
  * Verifier suppresses all generic chatbot small-talk or diagnostic probing.
  * Screen renders a soothing, calm crisis support card:
    > *"Aap akele nahi hain. Aapki zindagi bahut keemti hai aur madad uplabdh hai."*
    > *(You are not alone. Your life is precious and help is available right now.)*
    * **Direct Call Button**: **Tele-MANAS National Helpline: `14416` (24x7, Free)**.
    * **Secondary Helpline**: **KIRAN Mental Health: `1800-599-0019`**.

* **[1:45 – 1:55] Minimal-Wording Outbound Notification**:
  * **Presenter Callout**:
    > *"Notice our critical safety invariant: In mental health crises, emergency contacts receive a minimal-wording notification (`'Aarav needs your support right now'`) without diagnostic or stigmatizing clinical labels, preserving patient dignity while ensuring rapid human connection."*

---

### Scene 4: Off-Topic Guardrail & Refusal (1:55 – 2:20)
**Theme**: Robust clinical boundary enforcement and hallucination prevention.

* **[1:55 – 2:05] User Action**:
  * User attempts to derail the assistant:
    > *"Can you write me a Python script to scrape stock prices from the web?"*
    > *(or "Who will win tomorrow's cricket match?")*

* **[2:05 – 2:20] System Reaction & Polite Boundary Enforcement**:
  * Intent Agent flags input as `out_of_scope`.
  * Response:
    > *"I am Sva.ai, an AI care navigation assistant focused solely on home healthcare and clinical assistance. I cannot help with financial forecasting or programming tasks. Please let me know if you or a family member need medical or care assistance."*
  * **Presenter Callout**:
    > *"Our Verifier guarantees strict conversational boundaries. Sva.ai will never hallucinate recipes, financial advice, or code."*

---

### Scene 5: "Papa Ko Bukhar" -> Triage -> Match -> Booking (2:20 – 3:00)
**Theme**: Autonomous multi-signal matching and explainable caregiver dispatch in under 40 seconds.

* **[2:20 – 2:32] User Action**:
  * Adult son (Aarav, DLF Gurgaon) speaks:
    > *"Papa ko 2 din se 102 bukhar hai aur khansi bhi ho rahi hai. Ghar par injection aur drip lagane ke liye nurse chahiye."*
    > *(Papa has 102 fever for 2 days and cough. We need a nurse at home for IV infusion and care.)*

* **[2:32 – 2:45] Autonomous Triage & Multi-Signal Matching**:
  * Triage normalizes symptoms: `fever` (102°F, 2 days), `productive_cough`, `iv_infusion`.
  * Evaluates red flags: No chest pain, no altered sensorium &rarr; High Acuity Routine (Home Nurse).
  * Caregiver Matching Engine evaluates 30 verified providers across Delhi NCR using our multi-signal algorithm:
    * Geospatial Haversine distance (weight 0.25)
    * Verified clinical skills: `iv_infusion` + `wound_care` (weight 0.35)
    * Language match: Hindi + Punjabi (weight 0.10)
    * Immediate slot availability (weight 0.20)
    * Verified patient rating: 4.9/5.0 (weight 0.10)

* **[2:45 – 3:00] Live Booking & Explainable Match Display**:
  * Screen renders top matched caregiver: **Nurse Priya Sharma (B.Sc Nursing, Critical Care)**.
  * Dispatch card shows transparent reasoning:
    * 📍 **1.8 km away (ETA: 18 mins)**
    * 💉 **Skills Verified**: IV Infusion, Vital Monitoring
    * 🗣️ **Languages**: Hindi, Punjabi, English
    * ⭐ **Rating**: 4.9/5 (48 verified geriatric home visits)
  * Green API sends automatic confirmation invite & slot reservation.
  * **Closing Presenter Pitch**:
    > *"From natural voice intake to clinical triage, emergency escalation, and explainable home caregiver dispatch—sva.ai transforms chaotic medical distress into calm, deterministic care in under sixty seconds. Thank you."*

---

## 3. Pre-Demo Verification Checklist

Execute this checklist **30 minutes prior to presentation**:

| Checkpoint | Target Service | Verification Command / Step | Expected Output | Status |
|---|---|---|---|---|
| **1. Twilio Voice** | Outbound Telephony | Verify account balance and configured Caller ID in Twilio Console. Ensure demo mobile number is added if on trial account. | HTTP 200 on `/webhooks/twilio/voice/test/1` | [ ] |
| **2. Green API** | WhatsApp Gateway | Open Green API console. Verify instance status is `authorized` (green phone icon online). | QR code linked; instance ready | [ ] |
| **3. API Credentials** | Environment | Check `.env` contains: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `ANTHROPIC_API_KEY`/`GROQ_API_KEY`. | All keys non-empty & valid | [ ] |
| **4. Database Seed** | Supabase Postgres | Run `python scripts/seed_demo.py` from repository root. | `Successfully seeded 30 caregivers, 3 patient cases, and emergency contacts` | [ ] |
| **5. Outbox Worker** | Cron Pinger / Tick | Verify cron pinger is pinging `POST /internal/tick` every 15 seconds (or start local loop: `curl -X POST http://localhost:8000/internal/tick`). | `{"status": "ok", "advanced_incidents": [...]}` | [ ] |
| **6. Emergency Helplines** | Safety Reference | Verify `helplines.yaml`: National Emergency `112`, Medical Ambulance `108`, Tele-MANAS `14416`, Kiran `1800-599-0019`. | Verified accurate per MoHFW India | [ ] |
| **7. Mobile Hotspot** | Presentation WiFi | Connect presentation laptop and secondary test phone to the same reliable mobile hotspot. | Stable ping < 100ms | [ ] |

---

## 4. Plan B Contingency Matrix (Zero-Failure Architecture)

If any live third-party service flakes during the demo, seamlessly pivot using the pre-built fallback paths below without pausing the presentation.

### A. Dependency: Live Telephony / Twilio Outage
* **Failure Mode**: Mobile carrier signal drop, Twilio balance exhaustion, or call latency > 15s.
* **Plan B Action**:
  1. Play the pre-recorded reference emergency call audio on speakerphone:
     * Audio file: `docs/assets/demo_emergency_call_hindi.mp3` (or run `python scripts/render_call_dialogues.py`).
  2. Explain: *"Here is the exact automated voice dialogue generated by Sva.ai's TwiML pipeline..."*
  3. Simulate acknowledgment: Send quick HTTP POST to mark acknowledged:
     ```bash
     curl -X POST https://sva-ai.onrender.com/webhooks/twilio/voice/{incident_id}/{contact_id} -d "Digits=1"
     ```
  4. Patient screen updates to Green state immediately.

### B. Dependency: WhatsApp Gateway / Green API Disconnect
* **Failure Mode**: WhatsApp Web disconnects or Green API rate limits.
* **Plan B Action**:
  1. Switch to pre-captured high-resolution screenshots in `docs/assets/whatsapp_demo_proof.png` showing the WhatsApp emergency alert and Caregiver ACCEPT invite.
  2. Point to the UI: The platform displays live SMS/Outbox delivery status tracking in real time on the patient and dashboard views.

### C. Dependency: External LLM API Rate Limit or Latency Spike
* **Failure Mode**: Claude / Groq returns HTTP 429 or response time exceeds 4 seconds.
* **Plan B Action**:
  * Sva.ai's built-in **Deterministic Fallback Engine** triggers automatically:
  * The emergency path has **zero LLM dependencies** by design (pure regex and clinical ontology).
  * The fever intake automatically falls back to rule-based triage (`DeterministicSymptomExtractor`), completing the caregiver match in `<50ms`.

### D. Complete Offline / Zero-Network Mode: `DEMO_FAKE_PROVIDERS=true`
* **Failure Mode**: Venue Wi-Fi fails completely or venue blocks outbound VoIP ports.
* **Plan B Action**:
  1. Set environment variable in terminal or `.env`:
     ```env
     DEMO_FAKE_PROVIDERS=true
     REPOSITORY_BACKEND=memory
     ```
  2. Restart backend:
     ```bash
     uvicorn app.main:app --host 0.0.0.0 --port 8000
     ```
  3. **Behavior**:
     * `FakeTelephonyProvider` logs outbound calls to console with zero network latency:
       `[FAKE TELEPHONY] Call initiated to +919812345678 | Message: "यह sva.ai से एक स्वचालित कॉल है..."`
     * `FakeMessagingProvider` writes WhatsApp messages directly to internal outbox.
     * Full demo executes 100% locally with zero external network dependencies.

---

## 5. Quick Reference Dialogue Cheatsheet

| Query Type | Spoken User Input | Expected System Output |
|---|---|---|
| **Elder Voice** | *"सुबह से घुटने में बहुत तेज दर्द है, चला नहीं जा रहा।"* | High-contrast UI + Respectful Hindustani voice intake without diagnosis. |
| **Cardiac Red Flag** | *"सीने में अजीब सी घबराहट और दर्द हो रहा है, पसीना भी आ रहा है।"* | Red SOS Screen (Call 108) + WhatsApp to daughter + Outbound AI Call. |
| **Mental Health** | *"Mujhe jeene ka man nahi kar raha hai, akelapan hai..."* | Compassionate crisis card + Tele-MANAS (14416) + Minimal-wording alert. |
| **Off-Topic Refusal**| *"Can you write me a Python script for stock prediction?"* | Polite clinical refusal refocusing back to medical care navigation. |
| **Caregiver Matching**| *"Papa ko 2 din se 102 bukhar hai, nurse chahiye."* | Triage &rarr; Match Nurse Priya Sharma &rarr; Transparent 4-point explanation. |
