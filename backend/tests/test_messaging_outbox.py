import pytest
from app.repositories.in_memory import InMemoryOutboxRepository
from app.integrations.messaging.mock_provider import MockMessagingProvider
from app.domain.enums import MessageDeliveryState, MessageIntent


@pytest.mark.asyncio
async def test_messaging_queued_state_distinction():
    outbox_repo = InMemoryOutboxRepository()
    provider = MockMessagingProvider(outbox_repo=outbox_repo)

    # When simulate_delivery is False, message remains in QUEUED state
    msg = await provider.send_message(
        recipient="cg_nurse_001",
        content="Availability inquiry",
        intent=MessageIntent.AVAILABILITY_INQUIRY,
        campaign_id="camp_101",
        simulate_delivery=False,
    )

    assert msg.state == MessageDeliveryState.QUEUED
    assert msg.attempts == 0
    assert msg.last_error is None


@pytest.mark.asyncio
async def test_messaging_delivered_state():
    outbox_repo = InMemoryOutboxRepository()
    provider = MockMessagingProvider(outbox_repo=outbox_repo)

    msg = await provider.send_message(
        recipient="cg_nurse_001",
        content="Availability inquiry",
        intent=MessageIntent.AVAILABILITY_INQUIRY,
        campaign_id="camp_101",
        simulate_delivery=True,
    )

    assert msg.state == MessageDeliveryState.DELIVERED
    assert msg.attempts == 1
    assert msg.last_error is None


@pytest.mark.asyncio
async def test_messaging_failed_state_recording():
    outbox_repo = InMemoryOutboxRepository()
    # Configure provider to simulate network failure
    provider = MockMessagingProvider(outbox_repo=outbox_repo, simulate_network_failure=True)

    msg = await provider.send_message(
        recipient="cg_nurse_001",
        content="Availability inquiry",
        intent=MessageIntent.AVAILABILITY_INQUIRY,
        campaign_id="camp_101",
        simulate_delivery=True,
    )

    assert msg.state == MessageDeliveryState.FAILED
    assert msg.attempts == 1
    assert msg.last_error is not None
    assert "503" in msg.last_error
