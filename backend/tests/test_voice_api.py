import pytest
from unittest.mock import MagicMock, patch
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_voice_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/voice/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_voice_submit_no_data():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/voice/submit")
    assert response.status_code == 200
    assert response.json() == {"success": False, "error": "Koi data nahi mila"}


@pytest.mark.asyncio
async def test_voice_submit_missing_chief_complaint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/voice/submit", json={"city": "delhi"})
    assert response.status_code == 200
    assert response.json() == {
        "success": False,
        "error": "Zaruri jaankari nahi mili — takleef aur shahar batayein",
    }


@pytest.mark.asyncio
async def test_voice_submit_missing_city():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/voice/submit", json={"chief_complaint": "fever"})
    assert response.status_code == 200
    assert response.json() == {
        "success": False,
        "error": "Zaruri jaankari nahi mili — takleef aur shahar batayein",
    }


@pytest.mark.asyncio
async def test_voice_submit_json_success():
    mock_supabase = MagicMock()
    # Mock patients upsert
    mock_patients_table = MagicMock()
    mock_patients_table.upsert.return_value.execute.return_value = MagicMock(
        data=[{"id": "patient-uuid-123"}]
    )
    # Mock caregivers query
    mock_caregivers_table = MagicMock()
    mock_caregivers_table.select.return_value.eq.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "cg-1", "name": "Priya Sharma", "status": "active", "is_available": True}]
    )
    # Mock matches upsert
    mock_matches_table = MagicMock()
    mock_matches_table.upsert.return_value.execute.return_value = MagicMock(data=[])
    mock_matches_table.insert.return_value.execute.return_value = MagicMock(data=[])

    def table_router(table_name):
        if table_name == "patients":
            return mock_patients_table
        elif table_name == "caregivers":
            return mock_caregivers_table
        elif table_name == "matches":
            return mock_matches_table
        return MagicMock()

    mock_supabase.table.side_effect = table_router

    mock_matches = [
        {"id": "cg-1", "name": "Priya Sharma", "score": 0.95, "distance_km": 2.34},
        {"id": "cg-2", "name": "Rajesh Kumar", "score": 0.88, "distance_km": 4.12},
    ]

    with patch("app.api.voice.get_supabase_client", return_value=mock_supabase), \
         patch("app.api.voice.match_caregivers", return_value=mock_matches), \
         patch("app.api.voice.run_outreach_loop") as mock_outreach:

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/voice/submit",
                json={
                    "chief_complaint": "elderly patient needs daily dressing",
                    "city": "mumbai",
                    "care_type": "nurse",
                    "urgency": "same_day",
                    "patient_name": "Ramesh Gupta",
                    "age_group": "elderly",
                    "language": "hi",
                    "caller_phone": "+919876543210",
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["patient_id"] == "patient-uuid-123"
        assert data["session_id"].startswith("VOICE-")
        assert data["caregiver_name"] == "Priya Sharma"
        assert data["distance_km"] == 2.3
        assert data["care_type"] == "nurse"
        assert data["urgency"] == "same_day"

        # Check that matches table upsert was called with match_rank and match_score
        mock_matches_table.upsert.assert_called_once()
        inserted_matches = mock_matches_table.upsert.call_args[0][0]
        assert len(inserted_matches) == 2
        assert inserted_matches[0]["patient_id"] == "patient-uuid-123"
        assert inserted_matches[0]["caregiver_id"] == "cg-1"
        assert inserted_matches[0]["match_rank"] == 1
        assert inserted_matches[0]["match_score"] == 0.95
        assert inserted_matches[0]["outreach_attempt"] == 1
        assert inserted_matches[0]["status"] == "pending"

        # Verify background task was scheduled
        mock_outreach.assert_called_once_with("patient-uuid-123", mock_matches, "same_day")


@pytest.mark.asyncio
async def test_voice_submit_form_data():
    mock_supabase = MagicMock()
    mock_patients_table = MagicMock()
    mock_patients_table.upsert.return_value.execute.return_value = MagicMock(
        data=[{"id": "patient-form-123"}]
    )
    mock_caregivers_table = MagicMock()
    mock_caregivers_table.select.return_value.eq.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[]
    )
    mock_matches_table = MagicMock()
    mock_matches_table.upsert.return_value.execute.return_value = MagicMock(data=[])
    mock_matches_table.insert.return_value.execute.return_value = MagicMock(data=[])

    def table_router(table_name):
        if table_name == "patients":
            return mock_patients_table
        elif table_name == "caregivers":
            return mock_caregivers_table
        elif table_name == "matches":
            return mock_matches_table
        return MagicMock()

    mock_supabase.table.side_effect = table_router

    mock_matches = [
        {"id": "cg-paramedic-1", "name": "Amit Singh", "score": 0.92, "distance_km": 1.78}
    ]

    with patch("app.api.voice.get_supabase_client", return_value=mock_supabase), \
         patch("app.api.voice.match_caregivers", return_value=mock_matches), \
         patch("app.api.voice.run_outreach_loop"):

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/voice/submit",
                data={
                    "chief_complaint": "chest congestion and breathlessness",
                    "city": "Bengaluru",
                    "care_type": "paramedic",
                    "urgency": "immediate",
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["patient_id"] == "patient-form-123"
        assert data["caregiver_name"] == "Amit Singh"
        assert data["distance_km"] == 1.8
        assert data["care_type"] == "paramedic"
        assert data["urgency"] == "immediate"


@pytest.mark.asyncio
async def test_voice_submit_query_params():
    mock_supabase = MagicMock()
    mock_patients_table = MagicMock()
    mock_patients_table.upsert.return_value.execute.return_value = MagicMock(
        data=[{"id": "patient-query-123"}]
    )
    mock_caregivers_table = MagicMock()
    mock_caregivers_table.select.return_value.eq.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[]
    )
    mock_matches_table = MagicMock()
    mock_matches_table.upsert.return_value.execute.return_value = MagicMock(data=[])
    mock_matches_table.insert.return_value.execute.return_value = MagicMock(data=[])

    def table_router(table_name):
        if table_name == "patients":
            return mock_patients_table
        elif table_name == "caregivers":
            return mock_caregivers_table
        elif table_name == "matches":
            return mock_matches_table
        return MagicMock()

    mock_supabase.table.side_effect = table_router

    mock_matches = [
        {"id": "cg-gp-1", "name": "Dr. Sneha Roy", "score": 0.98, "distance_km": 5.0}
    ]

    with patch("app.api.voice.get_supabase_client", return_value=mock_supabase), \
         patch("app.api.voice.match_caregivers", return_value=mock_matches), \
         patch("app.api.voice.run_outreach_loop"):

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/voice/submit?chief_complaint=general+fever+consultation&city=jaipur&care_type=gp_teleconsult&urgency=routine"
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["patient_id"] == "patient-query-123"
        assert data["caregiver_name"] == "Dr. Sneha Roy"
        assert data["care_type"] == "gp_teleconsult"
        assert data["urgency"] == "routine"


@pytest.mark.asyncio
async def test_voice_submit_no_match_found():
    mock_supabase = MagicMock()
    mock_patients_table = MagicMock()
    mock_patients_table.upsert.return_value.execute.return_value = MagicMock(
        data=[{"id": "patient-no-match"}]
    )
    mock_patients_table.update.return_value.eq.return_value.execute.return_value = MagicMock(data=[])
    mock_caregivers_table = MagicMock()
    mock_caregivers_table.select.return_value.eq.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[]
    )

    def table_router(table_name):
        if table_name == "patients":
            return mock_patients_table
        elif table_name == "caregivers":
            return mock_caregivers_table
        return MagicMock()

    mock_supabase.table.side_effect = table_router

    with patch("app.api.voice.get_supabase_client", return_value=mock_supabase), \
         patch("app.api.voice.match_caregivers", return_value=[]):

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/voice/submit",
                json={
                    "chief_complaint": "specialist needed",
                    "city": "UnknownCity",
                    "care_type": "specialist",
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "Abhi aapke ilaake mein caregiver available nahi hai" in data["error"]
        mock_patients_table.update.assert_called_with({"status": "no_match_found"})


@pytest.mark.asyncio
async def test_voice_submit_exception_handling():
    with patch("app.api.voice.get_supabase_client", side_effect=RuntimeError("Supabase connection error")):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/voice/submit",
                json={"chief_complaint": "fever", "city": "delhi"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "Technical problem aa gayi. Please baad mein try karein."
