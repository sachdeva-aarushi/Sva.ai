import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_full_patient_to_booking_workflow(async_client: AsyncClient):
    # 1. Step 1: Patient Intake
    intake_payload = {
        "channel": "voice_call",
        "patient_name": "Dadi Ji",
        "patient_age": 70,
        "patient_phone": "9811223344",
        "city": "Delhi",
        "location_address": "Connaught Place, New Delhi",
        "latitude": 28.6315,
        "longitude": 77.2167,
        "preferred_language": "Hindi",
        "symptom_text": "Do din se tez bukhar hai aur khansi bhi hai",
        "scheduling_preference": "same_day",
    }
    intake_resp = await async_client.post("/api/v1/intake", json=intake_payload)
    assert intake_resp.status_code == 201
    case_data = intake_resp.json()
    case_id = case_data["case_id"]
    assert case_id.startswith("case_")
    assert case_data["patient_phone"] == "+91-XXXXX-3344"

    # 2. Step 2: Clinical Triage
    triage_resp = await async_client.post("/api/v1/triage/assess", json={"case_id": case_id})
    assert triage_resp.status_code == 200
    triage_data = triage_resp.json()
    assert triage_data["is_emergency"] is False
    assert triage_data["care_category"] == "nurse"
    assert triage_data["urgency"] == "same_day"

    # 3. Step 4: Caregiver Matching Recommendations
    rec_resp = await async_client.post("/api/v1/matching/recommendations", json={"case_id": case_id})
    assert rec_resp.status_code == 200
    rec_data = rec_resp.json()
    assert rec_data["eligible_count"] > 0
    assert len(rec_data["ranked_candidates"]) > 0
    top_candidate = rec_data["ranked_candidates"][0]
    assert top_candidate["eligible"] is True
    assert top_candidate["overall_score"] > 0.0

    # 4. Step 5: Start Matching Campaign
    camp_resp = await async_client.post("/api/v1/campaigns", json={"case_id": case_id, "batch_size": 3})
    assert camp_resp.status_code == 201
    camp_data = camp_resp.json()
    campaign_id = camp_data["id"]
    assert camp_data["status"] == "AWAITING_RESPONSES"
    assert len(camp_data["active_requests"]) > 0

    # 5. Step 6 & 7: Check Caregiver Requests
    req_list_resp = await async_client.get(f"/api/v1/requests?campaign_id={campaign_id}")
    assert req_list_resp.status_code == 200
    requests = req_list_resp.json()
    assert len(requests) >= 1
    target_request = requests[0]
    req_id = target_request["id"]

    # 6. Step 7 & 8: Caregiver Responds ACCEPT -> Confirms Booking
    respond_resp = await async_client.post(
        f"/api/v1/requests/{req_id}/respond",
        json={"action": "ACCEPT", "notes": "Ready to arrive at 2 PM"},
    )
    assert respond_resp.status_code == 200
    respond_data = respond_resp.json()
    assert respond_data["booking"] is not None
    booking_id = respond_data["booking"]["id"]
    assert booking_id.startswith("book_")
    assert respond_data["booking"]["status"] == "CONFIRMED"

    # 7. Verify Campaign is now BOOKED and competing requests are WITHDRAWN
    camp_verify_resp = await async_client.get(f"/api/v1/campaigns/{campaign_id}")
    assert camp_verify_resp.status_code == 200
    camp_verify_data = camp_verify_resp.json()
    assert camp_verify_data["status"] == "BOOKED"
    assert camp_verify_data["winning_caregiver_id"] == target_request["caregiver_id"]

    # 8. Verify Bookings Endpoint
    bookings_resp = await async_client.get("/api/v1/bookings")
    assert bookings_resp.status_code == 200
    all_bookings = bookings_resp.json()
    assert any(b["id"] == booking_id for b in all_bookings)

    # 9. Verify Outbox Endpoint
    outbox_resp = await async_client.get("/api/v1/outbox")
    assert outbox_resp.status_code == 200
    outbox_messages = outbox_resp.json()
    assert len(outbox_messages) > 0


@pytest.mark.asyncio
async def test_emergency_case_blocks_regular_matching(async_client: AsyncClient):
    # Create emergency case (chest pain + sweating)
    intake_payload = {
        "channel": "voice_call",
        "patient_name": "Emergency Patient",
        "city": "Delhi",
        "symptom_text": "Seene mein tez dard ho raha hai aur bahut paseena aa raha hai",
    }
    intake_resp = await async_client.post("/api/v1/intake", json=intake_payload)
    case_id = intake_resp.json()["case_id"]

    # Triage confirms emergency
    triage_resp = await async_client.post("/api/v1/triage/assess", json={"case_id": case_id})
    triage_data = triage_resp.json()
    assert triage_data["is_emergency"] is True
    assert triage_data["safety_escalation"]["call_number"] == "108"

    # Attempting to start matching campaign MUST be rejected
    camp_resp = await async_client.post("/api/v1/campaigns", json={"case_id": case_id})
    assert camp_resp.status_code == 400
    err = camp_resp.json()
    assert err["error"]["code"] == "EMERGENCY_ROUTING_REQUIRED"
