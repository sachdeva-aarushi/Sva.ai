import os
import pytest
from unittest.mock import patch, MagicMock
from httpx import AsyncClient, ASGITransport

from app.main import app
from service.whatsapp import (
    send_whatsapp_caregiver_invite,
    send_whatsapp_patient_confirmation,
    run_outreach_loop,
)


@pytest.fixture
def whatsapp_env(monkeypatch):
    monkeypatch.setenv("WHATSAPP_TOKEN", "mock_wa_token_abc")
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "1234567890")
    monkeypatch.setenv("WHATSAPP_VERIFY_TOKEN", "test_verify_token")


def test_send_caregiver_invite_success(whatsapp_env):
    with patch("httpx.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"messages": [{"id": "wamid.123"}]}
        mock_client.post.return_value = mock_resp

        result = send_whatsapp_caregiver_invite(
            caregiver_phone="9876543210",
            caregiver_name="Priya Sharma",
            patient_name="Daadi Devi",
            care_type="nurse",
            city="South Delhi",
            urgency="same_day",
            match_id="match-uuid-123",
        )

        assert result is True
        mock_client.post.assert_called_once()
        args, kwargs = mock_client.post.call_args
        assert "1234567890/messages" in args[0]
        assert kwargs["headers"]["Authorization"] == "Bearer mock_wa_token_abc"
        payload = kwargs["json"]
        assert payload["template"]["name"] == "caregiver_invite"
        assert payload["to"] == "919876543210"
        components = payload["template"]["components"]
        body_params = components[0]["parameters"]
        assert body_params[0]["text"] == "Priya Sharma"
        assert body_params[1]["text"] == "Daadi Devi"
        assert components[1]["parameters"][0]["payload"] == "ACCEPT_match-uuid-123"
        assert components[2]["parameters"][0]["payload"] == "DECLINE_match-uuid-123"


def test_send_caregiver_invite_missing_env(monkeypatch):
    monkeypatch.delenv("WHATSAPP_TOKEN", raising=False)
    monkeypatch.delenv("META_WHATSAPP_TOKEN", raising=False)
    result = send_whatsapp_caregiver_invite(
        caregiver_phone="9876543210",
        caregiver_name="Priya Sharma",
        patient_name="Daadi Devi",
        care_type="nurse",
        city="South Delhi",
        urgency="same_day",
        match_id="match-uuid-123",
    )
    assert result is False


def test_send_caregiver_invite_api_error(whatsapp_env):
    with patch("httpx.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_resp = MagicMock()
        mock_resp.status_code = 400
        mock_resp.text = "Template does not exist"
        mock_client.post.return_value = mock_resp

        result = send_whatsapp_caregiver_invite(
            caregiver_phone="9876543210",
            caregiver_name="Priya Sharma",
            patient_name="Daadi Devi",
            care_type="nurse",
            city="South Delhi",
            urgency="same_day",
            match_id="match-uuid-123",
        )
        assert result is False


def test_send_patient_confirmation_success(whatsapp_env):
    with patch("httpx.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"messages": [{"id": "wamid.456"}]}
        mock_client.post.return_value = mock_resp

        result = send_whatsapp_patient_confirmation(
            patient_phone="919999999999",
            patient_name="Daadi Devi",
            caregiver_name="Priya Sharma",
            care_type="nurse",
            distance_km=2.45,
            session_id="sess-abc",
        )
        assert result is True
        mock_client.post.assert_called_once()
        args, kwargs = mock_client.post.call_args
        payload = kwargs["json"]
        assert payload["template"]["name"] == "patient_confirmation"
        assert payload["to"] == "919999999999"
        params = payload["template"]["components"][0]["parameters"]
        assert params[0]["text"] == "Daadi Devi"
        assert params[1]["text"] == "Priya Sharma"
        assert params[2]["text"] == "nurse"
        assert params[3]["text"] == "2.5"


@pytest.mark.asyncio
async def test_run_outreach_loop_accepted(whatsapp_env):
    mock_supabase = MagicMock()

    # Patient query mock
    mock_patients = MagicMock()
    mock_patients.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "p-1", "name": "Daadi Devi", "phone_number": "9999999999", "city": "Delhi", "care_type": "nurse"}]
    )

    # Caregivers query mock
    mock_caregivers = MagicMock()
    mock_caregivers.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "cg-1", "name": "Priya Sharma", "phone_number": "9876543210"}]
    )

    # Matches table mock
    mock_matches = MagicMock()
    # First poll status returns accepted
    mock_matches.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"status": "accepted"}]
    )

    def table_router(table_name):
        if table_name == "patients":
            return mock_patients
        elif table_name == "caregivers":
            return mock_caregivers
        elif table_name == "matches":
            return mock_matches
        return MagicMock()

    mock_supabase.table.side_effect = table_router

    matches_input = [
        {"id": "m-1", "patient_id": "p-1", "caregiver_id": "cg-1", "distance_km": 1.8, "name": "Priya Sharma"}
    ]

    with patch("db.supabase_client.get_supabase_client", return_value=mock_supabase), \
         patch("service.whatsapp.send_whatsapp_caregiver_invite", return_value=True) as mock_invite, \
         patch("service.whatsapp.send_whatsapp_patient_confirmation", return_value=True) as mock_confirm, \
         patch("asyncio.sleep", return_value=None):

        await run_outreach_loop(patient_id="p-1", matches=matches_input, urgency="immediate")

        mock_invite.assert_called_once()
        mock_confirm.assert_called_once()
        # Verify patient updated to matched
        mock_patients.update.assert_called_with({"status": "matched", "matched_caregiver_id": "cg-1"})


@pytest.mark.asyncio
async def test_run_outreach_loop_all_exhausted(whatsapp_env):
    mock_supabase = MagicMock()

    mock_patients = MagicMock()
    mock_patients.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "p-1", "name": "Daadi Devi", "phone_number": "9999999999"}]
    )
    mock_caregivers = MagicMock()
    mock_caregivers.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "cg-1", "name": "Priya Sharma", "phone_number": "9876543210"}]
    )
    mock_matches = MagicMock()
    # Status returns declined
    mock_matches.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"status": "declined"}]
    )

    def table_router(table_name):
        if table_name == "patients":
            return mock_patients
        elif table_name == "caregivers":
            return mock_caregivers
        elif table_name == "matches":
            return mock_matches
        return MagicMock()

    mock_supabase.table.side_effect = table_router

    matches_input = [
        {"id": "m-1", "patient_id": "p-1", "caregiver_id": "cg-1", "distance_km": 1.8}
    ]

    with patch("db.supabase_client.get_supabase_client", return_value=mock_supabase), \
         patch("service.whatsapp.send_whatsapp_caregiver_invite", return_value=True), \
         patch("service.whatsapp.send_whatsapp_patient_confirmation") as mock_confirm, \
         patch("asyncio.sleep", return_value=None):

        await run_outreach_loop(patient_id="p-1", matches=matches_input, urgency="routine")

        # Confirmation should NOT be sent
        mock_confirm.assert_not_called()
        # Patient status updated to no_caregiver_found
        mock_patients.update.assert_called_with({"status": "no_caregiver_found"})


@pytest.mark.asyncio
async def test_webhook_verify_get(whatsapp_env):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Valid handshake
        res = await client.get("/webhook/whatsapp?hub.mode=subscribe&hub.verify_token=test_verify_token&hub.challenge=test_challenge_xyz")
        assert res.status_code == 200
        assert res.text == "test_challenge_xyz"

        # Invalid token
        res_bad = await client.get("/webhook/whatsapp?hub.mode=subscribe&hub.verify_token=bad_token&hub.challenge=test_challenge_xyz")
        assert res_bad.status_code == 403


@pytest.mark.asyncio
async def test_webhook_post_accept(whatsapp_env):
    mock_supabase = MagicMock()
    mock_matches = MagicMock()
    mock_matches.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "match-123", "patient_id": "pat-456", "caregiver_id": "cg-789"}]
    )
    mock_caregivers = MagicMock()
    mock_caregivers.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "cg-789", "name": "Ritu Sharma"}]
    )
    mock_patients = MagicMock()
    mock_patients.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "pat-456", "name": "Aarav", "phone_number": "918888888888", "care_type": "nurse", "session_id": "s-1"}]
    )

    def table_router(table_name):
        if table_name == "matches":
            return mock_matches
        elif table_name == "caregivers":
            return mock_caregivers
        elif table_name == "patients":
            return mock_patients
        return MagicMock()

    mock_supabase.table.side_effect = table_router

    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "type": "button",
                                    "button": {
                                        "payload": "ACCEPT_match-123"
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }

    transport = ASGITransport(app=app)
    with patch("db.supabase_client.get_supabase_client", return_value=mock_supabase), \
         patch("service.whatsapp.send_whatsapp_patient_confirmation") as mock_confirm:
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post("/webhook/whatsapp", json=payload)
            assert res.status_code == 200
            assert res.json() == {"status": "ok"}

            mock_matches.update.assert_called()
            mock_confirm.assert_called_once_with(
                patient_phone="918888888888",
                patient_name="Aarav",
                caregiver_name="Ritu Sharma",
                care_type="nurse",
                distance_km=2.5,
                session_id="s-1",
            )
            mock_patients.update.assert_called_with({
                "status": "matched",
                "matched_caregiver_id": "cg-789",
            })


@pytest.mark.asyncio
async def test_webhook_post_decline(whatsapp_env):
    mock_supabase = MagicMock()
    mock_matches = MagicMock()
    mock_supabase.table.return_value = mock_matches

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "type": "interactive",
                                    "interactive": {
                                        "button_reply": {
                                            "id": "DECLINE_match-999"
                                        }
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }

    transport = ASGITransport(app=app)
    with patch("db.supabase_client.get_supabase_client", return_value=mock_supabase):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post("/webhook/whatsapp", json=payload)
            assert res.status_code == 200
            assert res.json() == {"status": "ok"}
            mock_matches.update.assert_called()
