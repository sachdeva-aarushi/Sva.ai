import pytest
import uuid
from datetime import datetime, timezone, timedelta
from app.services.emergency_service import EmergencyService, mask_phone
from app.integrations.telephony.fake_provider import FakeTelephonyProvider
from app.integrations.messaging.fake_provider import FakeMessagingProvider
from app.integrations.push.fake_provider import FakePushProvider


@pytest.fixture
def fake_providers():
    telephony = FakeTelephonyProvider()
    messaging = FakeMessagingProvider()
    push = FakePushProvider()
    return telephony, messaging, push


@pytest.fixture
def emergency_service(fake_providers):
    telephony, messaging, push = fake_providers
    service = EmergencyService(
        telephony_provider=telephony,
        messaging_provider=messaging,
        push_provider=push,
        supabase_client=None,
    )
    return service


@pytest.mark.asyncio
async def test_mask_phone():
    assert mask_phone("+919876543210") == "+91******10"
    assert mask_phone("9876543210") == "987******10"
    assert mask_phone("") == "******"
    assert mask_phone(None) == "******"


@pytest.mark.asyncio
async def test_unverified_contacts_are_never_contacted(emergency_service, fake_providers):
    telephony, messaging, push = fake_providers
    user_id = f"user_{uuid.uuid4().hex[:8]}"

    # Setup 1 verified contact and 1 unverified contact
    emergency_service._contacts[user_id] = [
        {
            "id": "c_unverified",
            "user_id": user_id,
            "name": "Neighbor",
            "phone": "+919111111111",
            "priority": 1,
            "verified": False,
        },
        {
            "id": "c_verified",
            "user_id": user_id,
            "name": "Daughter",
            "phone": "+919222222222",
            "priority": 2,
            "verified": True,
        },
    ]

    await emergency_service.start_incident(
        user_id=user_id,
        category="cardiac",
        severity="immediate",
        location={"address": "Connaught Place, Delhi"},
        source="app",
    )

    # WhatsApp must only be queued/sent for the verified contact
    wa_recipients = [m["to"] for m in messaging.sent_messages]
    assert "+919222222222" in wa_recipients
    assert "+919111111111" not in wa_recipients

    # Call ladder must only call the verified contact
    called_numbers = [c["to"] for c in telephony.placed_calls]
    assert "+919222222222" in called_numbers
    assert "+919111111111" not in called_numbers


@pytest.mark.asyncio
async def test_mental_health_uses_minimal_template(emergency_service, fake_providers):
    telephony, messaging, push = fake_providers
    user_id = f"user_{uuid.uuid4().hex[:8]}"

    emergency_service._contacts[user_id] = [
        {
            "id": "c1",
            "user_id": user_id,
            "name": "Friend",
            "phone": "+919333333333",
            "priority": 1,
            "verified": True,
        }
    ]

    await emergency_service.start_incident(
        user_id=user_id,
        category="mental_health",
        severity="immediate",
        location={"address": "Sector 62, Noida"},
    )

    assert len(messaging.sent_messages) >= 1
    sent_text = messaging.sent_messages[0]["body"]

    # Minimal template must mention Tele-MANAS helpline 14416 and safe check-in
    assert "Tele-MANAS" in sent_text or "14416" in sent_text
    # Invariant: Should NOT say "cardiac" or alarming diagnosis
    assert "cardiac" not in sent_text


@pytest.mark.asyncio
async def test_suspect_incident_waits_15s_cancel_window(emergency_service, fake_providers):
    telephony, messaging, push = fake_providers
    user_id = f"user_{uuid.uuid4().hex[:8]}"

    emergency_service._contacts[user_id] = [
        {
            "id": "c1",
            "user_id": user_id,
            "name": "Brother",
            "phone": "+919444444444",
            "priority": 1,
            "verified": True,
        }
    ]

    # Start incident with severity="suspect"
    incident = await emergency_service.start_incident(
        user_id=user_id,
        category="chest_discomfort",
        severity="suspect",
        location={"address": "Dwarka, Delhi"},
    )

    inc_id = incident["id"]

    # In the first 0 seconds, no WhatsApp or calls should have been dispatched yet
    assert len(messaging.sent_messages) == 0
    assert len(telephony.placed_calls) == 0

    # User cancels within 15 seconds (e.g. clicks "I'm OK" / false alarm)
    await emergency_service.false_alarm(incident_id=inc_id, user_id=user_id)

    # Advance incident (as would happen via tick)
    await emergency_service.advance_incident(inc_id)

    # Verify no messages or calls were dispatched after cancel
    assert len(messaging.sent_messages) == 0
    assert len(telephony.placed_calls) == 0

    updated = await emergency_service.get_incident(inc_id)
    assert updated["status"] == "false_alarm"


@pytest.mark.asyncio
async def test_call_ladder_stops_on_acknowledgement(emergency_service, fake_providers):
    telephony, messaging, push = fake_providers
    user_id = f"user_{uuid.uuid4().hex[:8]}"

    contact1 = {
        "id": "c1",
        "user_id": user_id,
        "name": "Son",
        "phone": "+919555555551",
        "priority": 1,
        "verified": True,
    }
    contact2 = {
        "id": "c2",
        "user_id": user_id,
        "name": "Daughter",
        "phone": "+919555555552",
        "priority": 2,
        "verified": True,
    }
    emergency_service._contacts[user_id] = [contact1, contact2]

    # Start incident (explicit/immediate -> immediate ladder start)
    incident = await emergency_service.start_incident(
        user_id=user_id,
        category="fall",
        severity="immediate",
        location={"address": "Vasant Kunj"},
    )
    inc_id = incident["id"]

    # Priority 1 contact was called first
    assert len(telephony.placed_calls) == 1
    assert telephony.placed_calls[0]["to"] == "+919555555551"

    # Simulate Contact 1 no-answer by aging the call attempt past 25s ring timeout
    call_attempt_1 = emergency_service._call_attempts[0]
    call_attempt_1["created_at"] = (datetime.now(timezone.utc) - timedelta(seconds=30)).isoformat()

    # Advance incident -> ladder notices timeout, moves to Contact 2
    await emergency_service.advance_incident(inc_id)

    # Next contact was scheduled and called
    assert len(telephony.placed_calls) == 2
    assert telephony.placed_calls[1]["to"] == "+919555555552"

    # Contact 2 acknowledges by pressing 1 / answering
    await emergency_service.acknowledge_incident(
        incident_id=inc_id,
        acknowledged_by="c2",
        source="phone_digit_1",
    )

    inc_state = await emergency_service.get_incident(inc_id)
    assert inc_state["status"] == "acknowledged"
    assert inc_state["acknowledged_by"] == "c2"

    # Subsequent advance must NOT place any further calls
    await emergency_service.advance_incident(inc_id)
    assert len(telephony.placed_calls) == 2


@pytest.mark.asyncio
async def test_provider_outage_fallback_to_next_channel(emergency_service, fake_providers):
    telephony, messaging, push = fake_providers
    # Simulate messaging outage
    messaging.should_fail = True

    user_id = f"user_{uuid.uuid4().hex[:8]}"
    emergency_service._contacts[user_id] = [
        {
            "id": "c1",
            "user_id": user_id,
            "name": "Sister",
            "phone": "+919666666666",
            "priority": 1,
            "verified": True,
        }
    ]

    await emergency_service.start_incident(
        user_id=user_id,
        category="emergency",
        severity="immediate",
        location={"address": "Saket, Delhi"},
    )

    # WhatsApp outbox item should be marked failed
    failed_items = [i for i in emergency_service._outbox if i.get("channel") == "whatsapp" and i.get("status") == "failed"]
    assert len(failed_items) >= 1

    # Invariant: Fallback notification was enqueued for the next channel (push)
    fallback_items = [i for i in emergency_service._outbox if i.get("channel") == "push"]
    assert len(fallback_items) >= 1


@pytest.mark.asyncio
async def test_server_never_calls_112_or_108(emergency_service, fake_providers):
    telephony, messaging, push = fake_providers
    user_id = f"user_{uuid.uuid4().hex[:8]}"

    emergency_service._contacts[user_id] = [
        {
            "id": "c1",
            "user_id": user_id,
            "name": "Contact",
            "phone": "+919777777777",
            "priority": 1,
            "verified": True,
        }
    ]

    await emergency_service.start_incident(
        user_id=user_id,
        category="severe_bleeding",
        severity="critical",
        location={"address": "Kailash Colony"},
    )

    # Invariant: The server must NEVER call 112 or 108
    for call in telephony.placed_calls:
        assert "112" not in call["to"]
        assert "108" not in call["to"]
