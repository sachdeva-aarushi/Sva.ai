import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.api.deps import get_container


@pytest.mark.asyncio
async def test_duplicate_whatsapp_webhook_is_idempotent():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {
            "idMessage": "msg_duplicate_test_123",
            "senderData": {"sender": "919876543210@c.us"},
            "messageData": {"textMessageData": {"textMessage": "OK"}},
        }

        # First request
        res1 = await ac.post("/webhooks/whatsapp", json=payload)
        assert res1.status_code == 200
        data1 = res1.json()
        assert data1["status"] == "ok"

        # Duplicate request with identical message id
        res2 = await ac.post("/webhooks/whatsapp", json=payload)
        assert res2.status_code == 200
        data2 = res2.json()
        assert data2["status"] == "already_processed"


@pytest.mark.asyncio
async def test_twilio_voice_returns_twiml():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            "/webhooks/twilio/voice/inc_123/contact_456",
            data={"Digits": ""},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert res.status_code == 200
        assert "application/xml" in res.headers["content-type"]
        assert "<Gather" in res.text
        assert "sva.ai" in res.text


@pytest.mark.asyncio
async def test_twilio_voice_digit_1_acknowledges_incident():
    container = get_container()
    es = getattr(container, "emergency_service", None)
    # Start an incident
    inc = await es.start_incident(
        user_id="user_test_voice",
        category="emergency",
        severity="immediate",
        location={"address": "Delhi"},
    )
    inc_id = inc["id"]

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            f"/webhooks/twilio/voice/{inc_id}/contact_123",
            data={"Digits": "1"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert res.status_code == 200
        assert "recorded" in res.text or "दर्ज" in res.text

    # Verify incident state is now acknowledged
    updated = await es.get_incident(inc_id)
    assert updated["status"] == "acknowledged"
    assert updated["acknowledged_by"] == "contact_123"


@pytest.mark.asyncio
async def test_internal_tick_advances_incidents():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post("/internal/tick")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert "advanced_incidents" in data


@pytest.mark.asyncio
@pytest.mark.parametrize("ack_phrase", ["haan", "ha", "ji", "ok", "theek hai", "aa raha hoon", "yes", "coming"])
async def test_twilio_voice_speech_ack_keywords(ack_phrase):
    container = get_container()
    es = getattr(container, "emergency_service", None)
    inc = await es.start_incident(
        user_id=f"user_test_voice_{ack_phrase.replace(' ', '_')}",
        category="emergency",
        severity="immediate",
        location={"address": "Delhi"},
    )
    inc_id = inc["id"]

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            f"/webhooks/twilio/voice/{inc_id}/contact_ack_{ack_phrase.replace(' ', '_')}",
            data={"SpeechResult": f"ji bilkul {ack_phrase}"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert res.status_code == 200
        assert "recorded" in res.text or "दर्ज" in res.text

    updated = await es.get_incident(inc_id)
    assert updated["status"] == "acknowledged"


@pytest.mark.asyncio
async def test_twilio_voice_mental_health_minimal_wording():
    container = get_container()
    es = getattr(container, "emergency_service", None)
    inc = await es.start_incident(
        user_id="user_test_mental_health",
        category="mental_health",
        severity="immediate",
        location={"address": "South Delhi"},
    )
    inc_id = inc["id"]

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            f"/webhooks/twilio/voice/{inc_id}/contact_mh",
            data={},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert res.status_code == 200
        assert "urgent support" in res.text
        # Ensure stigmatizing or alarmist terms are absent
        assert "suicide" not in res.text.lower()
        assert "psychiatric" not in res.text.lower()


@pytest.mark.asyncio
async def test_twilio_voice_unrecognized_speech_fallback_reprompt():
    container = get_container()
    es = getattr(container, "emergency_service", None)
    inc = await es.start_incident(
        user_id="user_test_fallback",
        category="emergency",
        severity="immediate",
        location={"address": "Delhi"},
    )
    inc_id = inc["id"]

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            f"/webhooks/twilio/voice/{inc_id}/contact_fb",
            data={"SpeechResult": "blablabla gibberish"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert res.status_code == 200
        assert "Sorry, I did not catch that" in res.text or "माफ़ कीजिए" in res.text
        assert "retry=1" in res.text

