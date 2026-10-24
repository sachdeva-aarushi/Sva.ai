from app.db.mock_client import MockSupabaseClient


def test_rls_isolation_between_two_users():
    """
    Verifies that User 1 and User 2 data is strictly isolated under Row Level Security.
    User 2 cannot read or modify User 1's emergency contacts or patient cases.
    """
    db = MockSupabaseClient()
    user1_id = "user-1111-uuid"
    user2_id = "user-2222-uuid"

    client_u1 = db.as_user(user1_id)
    client_u2 = db.as_user(user2_id)
    service_client = db.as_service_role()

    # 1. User 1 inserts an emergency contact
    contact1 = {
        "id": "contact-01",
        "user_id": user1_id,
        "name": "Ramesh Kumar (Son)",
        "phone_e164": "+919810123456",
        "priority": 1,
        "consent_status": "consented",
    }
    client_u1.table("emergency_contacts").insert(contact1).execute()

    # 2. User 2 inserts their own emergency contact
    contact2 = {
        "id": "contact-02",
        "user_id": user2_id,
        "name": "Priya Sharma (Spouse)",
        "phone_e164": "+919811234567",
        "priority": 1,
        "consent_status": "consented",
    }
    client_u2.table("emergency_contacts").insert(contact2).execute()

    # 3. User 1 queries emergency contacts -> sees only their own contact
    u1_contacts = client_u1.table("emergency_contacts").select("*").execute().data
    assert len(u1_contacts) == 1
    assert u1_contacts[0]["name"] == "Ramesh Kumar (Son)"
    assert u1_contacts[0]["user_id"] == user1_id

    # 4. User 2 queries emergency contacts -> sees only their own contact
    u2_contacts = client_u2.table("emergency_contacts").select("*").execute().data
    assert len(u2_contacts) == 1
    assert u2_contacts[0]["name"] == "Priya Sharma (Spouse)"
    assert u2_contacts[0]["user_id"] == user2_id

    # 5. User 2 attempts to query User 1's contact by specific id -> returns nothing due to RLS
    u2_view_u1 = client_u2.table("emergency_contacts").select("*").eq("id", "contact-01").execute().data
    assert len(u2_view_u1) == 0

    # 6. User 2 attempts to update User 1's contact -> update does not affect User 1's data
    client_u2.table("emergency_contacts").update({"name": "Hacked Name"}).eq("id", "contact-01").execute()
    u1_verify = client_u1.table("emergency_contacts").select("*").eq("id", "contact-01").execute().data
    assert u1_verify[0]["name"] == "Ramesh Kumar (Son)"

    # 7. Service role bypasses RLS -> sees all rows across all users
    all_contacts = service_client.table("emergency_contacts").select("*").execute().data
    assert len(all_contacts) == 2


def test_public_caregivers_view_masks_phone_and_filters_unverified():
    """
    Verifies that public_caregivers view:
    1) Only returns caregivers with verification_status = 'verified'
    2) Masks / strips the phone_number column from public view
    """
    db = MockSupabaseClient()
    service_client = db.as_service_role()
    public_client = db.as_user("random-patient-user")

    verified_cg = {
        "id": "cg-verified-1",
        "user_id": "caregiver-user-1",
        "name": "Priya Sharma",
        "phone_number": "+919810011001",
        "care_category": "nurse",
        "verification_status": "verified",
        "is_available": True,
        "rating": 4.9,
    }
    unverified_cg = {
        "id": "cg-pending-2",
        "user_id": "caregiver-user-2",
        "name": "Rohan Unverified",
        "phone_number": "+919810011002",
        "care_category": "paramedic",
        "verification_status": "pending",
        "is_available": True,
        "rating": 4.0,
    }

    service_client.table("caregivers").insert([verified_cg, unverified_cg]).execute()

    # Public view query
    public_view_data = public_client.table("public_caregivers").select("*").execute().data
    assert len(public_view_data) == 1
    assert public_view_data[0]["id"] == "cg-verified-1"
    assert public_view_data[0]["name"] == "Priya Sharma"
    # Crucial security check: phone_number must NOT be in public view
    assert "phone_number" not in public_view_data[0]

    # Service role can see all in base table with phone numbers
    base_data = service_client.table("caregivers").select("*").execute().data
    assert len(base_data) == 2
    assert any(cg.get("phone_number") == "+919810011001" for cg in base_data)


def test_atomic_claim_booking_single_winner():
    """
    Verifies stored procedure claim_booking atomic single-winner mechanics:
    - First acceptance wins and claims campaign
    - Second concurrent acceptance receives CONFLICT error
    - Competing pending requests are marked WITHDRAWN
    """
    db = MockSupabaseClient()
    service_client = db.as_service_role()

    campaign_id = "camp-atomic-1"
    caregiver_a = "cg-winner-a"
    caregiver_b = "cg-late-b"

    service_client.table("matching_campaigns").insert({
        "id": campaign_id,
        "case_id": "case-123",
        "status": "AWAITING_RESPONSES",
        "winning_caregiver_id": None,
    }).execute()

    service_client.table("availability_requests").insert([
        {
            "id": "req-a",
            "campaign_id": campaign_id,
            "caregiver_id": caregiver_a,
            "caregiver_name": "Caregiver A",
            "status": "PENDING",
            "expires_at": "2030-01-01T00:00:00Z",
        },
        {
            "id": "req-b",
            "campaign_id": campaign_id,
            "caregiver_id": caregiver_b,
            "caregiver_name": "Caregiver B",
            "status": "PENDING",
            "expires_at": "2030-01-01T00:00:00Z",
        },
    ]).execute()

    # First claim by Caregiver A
    res_a = service_client.rpc("claim_booking", {
        "p_campaign_id": campaign_id,
        "p_caregiver_id": caregiver_a,
    }).execute().data

    assert res_a["success"] is True
    assert res_a["status"] == "CONFIRMED"
    assert "booking_id" in res_a

    # Second concurrent claim by Caregiver B
    res_b = service_client.rpc("claim_booking", {
        "p_campaign_id": campaign_id,
        "p_caregiver_id": caregiver_b,
    }).execute().data

    assert res_b["success"] is False
    assert res_b["error"] == "CONFLICT"

    # Verify requests status
    requests = service_client.table("availability_requests").select("*").execute().data
    req_a = next(r for r in requests if r["id"] == "req-a")
    req_b = next(r for r in requests if r["id"] == "req-b")
    assert req_a["status"] == "ACCEPTED"
    assert req_b["status"] == "WITHDRAWN"

    # Verify exact 1 booking was created
    bookings = service_client.table("bookings").select("*").execute().data
    assert len(bookings) == 1
    assert bookings[0]["caregiver_id"] == caregiver_a
