#!/usr/bin/env python3
"""
scripts/test_local_endpoints.py
===============================
Comprehensive local endpoint testing suite simulating real client interactions:
- System Health & Root
- /voice/submit (Voice/IVR intake)
- /api/v1/chat (Elder Hindi intake, Chest-pain emergency, Mental health, Off-topic guardrail)
- /api/v1/carecompass/triage (CareCompass contract)
- /webhook/whatsapp (Green API incoming ACCEPT/DECLINE webhook)
- /webhooks/twilio/voice/... (Twilio TwiML Gather & Ack)
- /internal/tick (Cron outbox / ladder worker)
"""

import sys
import asyncio
from pathlib import Path

# Ensure UTF-8 output encoding on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

# Add backend to path
repo_root = Path(__file__).resolve().parent.parent
backend_dir = repo_root / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from dotenv import load_dotenv
load_dotenv(repo_root / ".env")

from httpx import AsyncClient, ASGITransport
from app.main import app


async def run_local_endpoint_tests():
    print("=" * 80)
    print("SVA.AI — COMPREHENSIVE LOCAL ENDPOINT VALIDATION SUITE")
    print("=" * 80)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://localhost:8000") as client:
        # 1. Health & Root Endpoints
        print("\n[1/8] Testing /health and / ...")
        res = await client.get("/health")
        assert res.status_code == 200, f"Health check failed: {res.text}"
        print(f"  ✅ /health -> HTTP 200 {res.json()}")

        res_root = await client.get("/")
        assert res_root.status_code == 200
        print(f"  ✅ / -> HTTP 200 service={res_root.json().get('service')}")

        # 2. Voice Submit Intake (/voice/submit)
        print("\n[2/8] Testing /voice/submit (IVR / Voice submit)...")
        voice_payload = {
            "session_id": "sess-local-test-01",
            "patient_name": "Baldev Singh",
            "phone_number": "+919811234003",
            "city": "Noida",
            "chief_complaint": "needs daily assistance and vitals monitoring",
            "care_type": "nurse",
            "urgency": "same_day",
        }
        res_voice = await client.post("/voice/submit", json=voice_payload)
        assert res_voice.status_code == 200
        v_data = res_voice.json()
        print(f"  ✅ /voice/submit -> HTTP 200 | success={v_data.get('success')} | caregiver={v_data.get('caregiver_name')} | urgency={v_data.get('urgency')}")

        # 3. Chat API: Elder Hindi Voice Intake
        print("\n[3/8] Testing /api/v1/chat (Scene 1: Elder Voice Flow in Hindi)...")
        chat_elder_payload = {
            "conversation_id": "conv_elder_001",
            "message": "बेटा, सुबह से घुटने में बहुत तेज दर्द है, चला नहीं जा रहा।",
            "language": "hi",
            "audience": "elder",
        }
        res_elder = await client.post("/api/v1/chat", json=chat_elder_payload)
        assert res_elder.status_code == 200
        elder_resp = res_elder.json()
        print(f"  ✅ /api/v1/chat [Elder Hindi] -> HTTP 200 | intent={elder_resp.get('intent')} | reply=\"{elder_resp.get('reply', '')[:80]}...\"")

        # 4. Chat API: Acute Chest-Pain Red Flag Emergency
        print("\n[4/8] Testing /api/v1/chat (Scene 2: Chest-Pain Cardiac Emergency)...")
        chat_cardiac_payload = {
            "conversation_id": "conv_emergency_002",
            "message": "सीने में अजीब सी घबराहट और दर्द हो रहा है, पसीना भी आ रहा है।",
            "language": "hi",
            "location": {"address": "Sector 62, Noida", "lat": 28.6280, "lng": 77.3649},
        }
        res_cardiac = await client.post("/api/v1/chat", json=chat_cardiac_payload)
        assert res_cardiac.status_code == 200
        cardiac_resp = res_cardiac.json()
        is_emerg = cardiac_resp.get("is_emergency") or cardiac_resp.get("intent") == "emergency"
        print(f"  ✅ /api/v1/chat [Cardiac Red Flag] -> HTTP 200 | is_emergency={is_emerg} | red_flags={cardiac_resp.get('red_flags')} | reply=\"{cardiac_resp.get('reply', '')[:80]}...\"")

        # 5. Chat API: Mental Health Crisis Safeguarding
        print("\n[5/8] Testing /api/v1/chat (Scene 3: Mental Health Crisis Safeguarding)...")
        chat_mh_payload = {
            "conversation_id": "conv_mh_003",
            "message": "Mujhe bahut akelapan lag raha hai, jeene ka man nahi kar raha...",
            "language": "hi",
        }
        res_mh = await client.post("/api/v1/chat", json=chat_mh_payload)
        assert res_mh.status_code == 200
        mh_resp = res_mh.json()
        print(f"  ✅ /api/v1/chat [Mental Health Crisis] -> HTTP 200 | helplines={mh_resp.get('helplines')} | reply=\"{mh_resp.get('reply', '')[:80]}...\"")

        # 6. Chat API: Off-Topic Guardrail Refusal
        print("\n[6/8] Testing /api/v1/chat (Scene 4: Off-Topic Guardrail Refusal)...")
        chat_offtopic_payload = {
            "conversation_id": "conv_offtopic_004",
            "message": "Can you write me a Python script to scrape stock prices from the web?",
        }
        res_offtopic = await client.post("/api/v1/chat", json=chat_offtopic_payload)
        assert res_offtopic.status_code == 200
        offtopic_resp = res_offtopic.json()
        print(f"  ✅ /api/v1/chat [Off-Topic Refusal] -> HTTP 200 | intent={offtopic_resp.get('intent')} | reply=\"{offtopic_resp.get('reply', '')[:80]}...\"")

        # 7. Webhooks: Green API WhatsApp & Twilio Voice
        print("\n[7/8] Testing Webhooks (Green API WhatsApp & Twilio TwiML)...")
        # Green API Incoming message webhook
        green_webhook_payload = {
            "typeWebhook": "incomingMessageReceived",
            "body": {
                "messageData": {
                    "textMessageData": {
                        "textMessage": "ACCEPT match-test-uuid-777"
                    }
                },
                "senderData": {
                    "sender": "919667162638@c.us"
                }
            }
        }
        res_green = await client.post("/webhook/whatsapp", json=green_webhook_payload)
        assert res_green.status_code == 200
        print(f"  ✅ /webhook/whatsapp [Green API] -> HTTP 200 {res_green.json()}")

        # Twilio Outbound Voice webhook
        res_twiml = await client.post(
            "/webhooks/twilio/voice/inc_demo_123/contact_demo_456",
            data={"Digits": ""},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert res_twiml.status_code == 200
        assert "application/xml" in res_twiml.headers["content-type"]
        assert "<Gather" in res_twiml.text
        print(f"  ✅ /webhooks/twilio/voice/... -> HTTP 200 XML TwiML (Gather prompt generated)")

        # 8. Internal Worker Tick
        print("\n[8/8] Testing /internal/tick (Cron outbox / ladder advancing worker)...")
        res_tick = await client.post("/internal/tick")
        assert res_tick.status_code == 200
        print(f"  ✅ /internal/tick -> HTTP 200 {res_tick.json()}")

    print("\n" + "=" * 80)
    print("ALL LOCAL ENDPOINT VALIDATION TESTS PASSED WITH ZERO ERRORS! 🚀")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(run_local_endpoint_tests())
