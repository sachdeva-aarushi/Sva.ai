import pytest
from unittest.mock import patch, MagicMock
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.service.whatsapp import (
    send_whatsapp_caregiver_invite,
    send_whatsapp_patient_confirmation,
    run_outreach_loop,
)


@pytest.fixture
def green_api_env(monkeypatch):
    monkeypatch.setenv("GREEN_API_INSTANCE", "1101123456")
    monkeypatch.setenv("GREEN_API_TOKEN", "mockedgreentoken12345")
    monkeypatch.setenv("OVERRIDE_CAREGIVER_PHONE", "+917372508034")


def test_send_caregiver_invite_success(green_api_env):
    with patch("httpx.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        result = send_whatsapp_caregiver_invite(
            caregiver_phone="+917372508034",
            caregiver_name="Priya Sharma",
            patient_name="Daadi Devi",
            care_type="nurse",
            city="South Delhi",
            urgency="same_day",
            match_id="match-uuid-123",
        )

        assert result is True
        mock_post.assert_called_once()
        url = mock_post.call_args[0][0]
        assert "1101123456" in url
        assert "mockedgreentoken12345" in url
        json_body = mock_post.call_args[1]["json"]
        assert json_body["chatId"] == "917372508034@c.us"
        assert "Reply: ACCEPT match-uuid-123 or DECLINE match-uuid-123" in json_body["message"]
        assert "Priya Sharma" in json_body["message"]


def test_send_caregiver_invite_api_error(green_api_env):
    with patch("httpx.post") as mock_post:
        mock_post.side_effect = Exception("Green API Network Error")

        result = send_whatsapp_caregiver_invite(
            caregiver_phone="+917372508034",
            caregiver_name="Priya Sharma",
            patient_name="Daadi Devi",
            care_type="nurse",
            city="South Delhi",
            urgency="same_day",
            match_id="match-uuid-123",
        )
        assert result is False


def test_send_patient_confirmation_success(green_api_env):
    with patch("httpx.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        result = send_whatsapp_patient_confirmation(
            patient_phone="+919999999999",
            patient_name="Daadi Devi",
            caregiver_name="Priya Sharma",
            care_type="nurse",
            distance_km=2.5,
            session_id="sess-abc",
        )
        assert result is True
        mock_post.assert_called_once()
        url = mock_post.call_args[0][0]
        assert "1101123456" in url
        assert "mockedgreentoken12345" in url
        json_body = mock_post.call_args[1]["json"]
        assert json_body["chatId"] == "919999999999@c.us"
        assert "Your caregiver Priya Sharma has accepted and is on the way" in json_body["message"]
        assert "Daadi Devi" in json_body["message"]


@pytest.mark.asyncio
async def test_run_outreach_loop_accepted(green_api_env):
    mock_supabase = MagicMock()

    mock_patients = MagicMock()
    mock_patients.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "p-1", "name": "Daadi Devi", "phone_number": "9999999999", "city": "Delhi", "care_type": "nurse"}]
    )

    mock_caregivers = MagicMock()
    mock_caregivers.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "cg-1", "name": "Priya Sharma", "phone_number": "9876543210"}]
    )

    mock_matches = MagicMock()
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

    with patch("app.db.supabase_client.get_supabase_client", return_value=mock_supabase), \
         patch("app.service.whatsapp.send_whatsapp_caregiver_invite", return_value=True) as mock_invite, \
         patch("app.service.whatsapp.send_whatsapp_patient_confirmation", return_value=True) as mock_confirm, \
         patch("asyncio.sleep", return_value=None):

        await run_outreach_loop(patient_id="p-1", matches=matches_input, urgency="immediate")

        mock_invite.assert_called_once()
        mock_confirm.assert_called_once()
        mock_patients.update.assert_called_with({"status": "matched", "matched_caregiver_id": "cg-1"})


@pytest.mark.asyncio
async def test_run_outreach_loop_override_phone(green_api_env, monkeypatch):
    monkeypatch.setenv("OVERRIDE_CAREGIVER_PHONE", "+919999999999")
    mock_supabase = MagicMock()
    mock_patients = MagicMock()
    mock_patients.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "p-1", "name": "Daadi Devi", "phone_number": "9999999999", "city": "Delhi", "care_type": "nurse"}]
    )
    mock_caregivers = MagicMock()
    mock_caregivers.select.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "cg-1", "name": "Priya Sharma", "phone_number": "9876543210"}]
    )
    mock_matches = MagicMock()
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

    with patch("app.db.supabase_client.get_supabase_client", return_value=mock_supabase), \
         patch("app.service.whatsapp.send_whatsapp_caregiver_invite", return_value=True) as mock_invite, \
         patch("app.service.whatsapp.send_whatsapp_patient_confirmation", return_value=True), \
         patch("asyncio.sleep", return_value=None):

        await run_outreach_loop(patient_id="p-1", matches=matches_input, urgency="immediate")

        mock_invite.assert_called_once()
        assert mock_invite.call_args[1]["caregiver_phone"] == "+919999999999"


@pytest.mark.asyncio
async def test_run_outreach_loop_all_exhausted(green_api_env):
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

    with patch("app.db.supabase_client.get_supabase_client", return_value=mock_supabase), \
         patch("app.service.whatsapp.send_whatsapp_caregiver_invite", return_value=True), \
         patch("app.service.whatsapp.send_whatsapp_patient_confirmation") as mock_confirm, \
         patch("asyncio.sleep", return_value=None):

        await run_outreach_loop(patient_id="p-1", matches=matches_input, urgency="routine")

        mock_confirm.assert_not_called()
        mock_patients.update.assert_called_with({"status": "no_caregiver_found"})


@pytest.mark.asyncio
async def test_webhook_verify_get(green_api_env):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/webhook/whatsapp")
        assert res.status_code == 200
        assert res.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_webhook_post_accept_form(green_api_env):
    mock_supabase = MagicMock()
    mock_matches = MagicMock()
    mock_matches.select.return_value.eq.return_value.single.return_value.execute.return_value = MagicMock(
        data={
            "id": "match-123",
            "patient_id": "pat-456",
            "caregiver_id": "cg-789",
            "care_type": "nurse",
            "patients": {"name": "Aarav", "phone_number": "+918888888888"},
            "caregivers": {"name": "Ritu Sharma", "distance_km": 2.1},
        }
    )
    mock_patients = MagicMock()

    def table_router(table_name):
        if table_name == "matches":
            return mock_matches
        elif table_name == "patients":
            return mock_patients
        return MagicMock()

    mock_supabase.table.side_effect = table_router

    form_data = {
        "Body": "ACCEPT match-123",
        "From": "whatsapp:+917372508034",
        "To": "whatsapp:+14155238886",
    }

    transport = ASGITransport(app=app)
    with patch("app.db.supabase_client.get_supabase_client", return_value=mock_supabase), \
         patch("app.service.whatsapp.send_whatsapp_patient_confirmation") as mock_confirm:
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post("/webhook/whatsapp", data=form_data)
            assert res.status_code == 200
            assert res.json() == {"status": "ok"}

            mock_matches.update.assert_called_with({"status": "accepted"})
            mock_confirm.assert_called_once_with(
                patient_phone="+918888888888",
                patient_name="Aarav",
                caregiver_name="Ritu Sharma",
                care_type="nurse",
                distance_km=2.1,
                session_id="match-123",
            )
            mock_patients.update.assert_called_with({"status": "matched"})


@pytest.mark.asyncio
async def test_webhook_post_decline_form(green_api_env):
    mock_supabase = MagicMock()
    mock_matches = MagicMock()
    mock_supabase.table.return_value = mock_matches

    form_data = {
        "Body": "DECLINE match-123",
        "From": "whatsapp:+917372508034",
        "To": "whatsapp:+14155238886",
    }

    transport = ASGITransport(app=app)
    with patch("app.db.supabase_client.get_supabase_client", return_value=mock_supabase):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post("/webhook/whatsapp", data=form_data)
            assert res.status_code == 200
            assert res.json() == {"status": "ok"}
            mock_matches.update.assert_called_with({"status": "declined"})


@pytest.mark.asyncio
async def test_webhook_post_green_api_json_accept(green_api_env):
    mock_supabase = MagicMock()
    mock_matches = MagicMock()
    mock_matches.select.return_value.eq.return_value.single.return_value.execute.return_value = MagicMock(
        data={
            "id": "match-green-1",
            "patient_id": "pat-1",
            "caregiver_id": "cg-1",
            "care_type": "nurse",
            "patients": {"name": "Test Patient", "phone_number": "+919667162638"},
            "caregivers": {"name": "Ritu Sharma", "distance_km": 2.1},
        }
    )
    mock_patients = MagicMock()

    def table_router(table_name):
        if table_name == "matches":
            return mock_matches
        elif table_name == "patients":
            return mock_patients
        return MagicMock()

    mock_supabase.table.side_effect = table_router

    green_payload = {
        "typeWebhook": "incomingMessageReceived",
        "body": {
            "messageData": {
                "typeMessage": "textMessage",
                "textMessageData": {
                    "textMessage": "ACCEPT match-green-1"
                }
            },
            "senderData": {
                "sender": "919667162638@c.us"
            }
        }
    }

    transport = ASGITransport(app=app)
    with patch("app.db.supabase_client.get_supabase_client", return_value=mock_supabase), \
         patch("app.service.whatsapp.send_whatsapp_patient_confirmation") as mock_confirm:
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post("/webhook/whatsapp", json=green_payload)
            assert res.status_code == 200
            assert res.json() == {"status": "ok"}
            mock_matches.update.assert_called_with({"status": "accepted"})
            mock_confirm.assert_called_once()
            mock_patients.update.assert_called_with({"status": "matched"})


@pytest.mark.asyncio
async def test_webhook_post_green_api_json_decline(green_api_env):
    mock_supabase = MagicMock()
    mock_matches = MagicMock()
    mock_supabase.table.return_value = mock_matches

    green_payload = {
        "body": {
            "messageData": {
                "textMessageData": {
                    "textMessage": "DECLINE match-green-2"
                }
            },
            "senderData": {
                "sender": "919667162638@c.us"
            }
        }
    }

    transport = ASGITransport(app=app)
    with patch("app.db.supabase_client.get_supabase_client", return_value=mock_supabase):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post("/webhook/whatsapp", json=green_payload)
            assert res.status_code == 200
            assert res.json() == {"status": "ok"}
            mock_matches.update.assert_called_with({"status": "declined"})

