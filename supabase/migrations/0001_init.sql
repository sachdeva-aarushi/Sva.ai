-- ==============================================================================
-- sva.ai — Database Migration 0001: Initial Schema and Row-Level Security (RLS)
-- Models from SVA_BUILD_PLAN.md Section 7
-- ==============================================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Clean existing objects if re-running
DROP VIEW IF EXISTS public_caregivers CASCADE;

-- ------------------------------------------------------------------------------
-- 1. Profiles Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE,
    role TEXT NOT NULL DEFAULT 'patient' CHECK (role IN ('patient', 'caregiver', 'family', 'coordinator', 'admin')),
    age_band TEXT,
    audience_profile TEXT CHECK (audience_profile IN ('elderly', 'mental_health', 'youth', 'family_reporter', 'parent_child')),
    language TEXT NOT NULL DEFAULT 'Hindi',
    accessibility JSONB NOT NULL DEFAULT '{}'::jsonb,
    consents JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 2. Emergency Contacts Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS emergency_contacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    relation TEXT,
    phone_e164 TEXT NOT NULL,
    whatsapp_ok BOOLEAN NOT NULL DEFAULT true,
    priority INTEGER NOT NULL DEFAULT 1,
    consent_status TEXT NOT NULL DEFAULT 'pending' CHECK (consent_status IN ('pending', 'consented', 'revoked')),
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 3. Conversations Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    channel TEXT NOT NULL DEFAULT 'web_app' CHECK (channel IN ('voice_call', 'whatsapp', 'web_app', 'mobile_app')),
    state JSONB NOT NULL DEFAULT '{}'::jsonb,
    intent TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 4. Messages Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    sender TEXT NOT NULL DEFAULT 'user' CHECK (sender IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    intent TEXT,
    safety_verdict JSONB,
    prompt_version TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 5. Patient Cases Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS patient_cases (
    id TEXT PRIMARY KEY,
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    channel TEXT NOT NULL DEFAULT 'voice_call',
    patient_name TEXT DEFAULT 'Confidential Patient',
    patient_age INTEGER,
    patient_gender TEXT,
    patient_phone TEXT,
    city TEXT NOT NULL DEFAULT 'Delhi',
    location_address TEXT NOT NULL DEFAULT '',
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    preferred_language TEXT NOT NULL DEFAULT 'Hindi',
    symptom_text TEXT NOT NULL DEFAULT '',
    extracted_symptoms JSONB NOT NULL DEFAULT '[]'::jsonb,
    scheduling_preference TEXT DEFAULT 'same_day',
    care_category_preference TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 6. Triage Assessments Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS triage_assessments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id TEXT NOT NULL,
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    care_category TEXT NOT NULL,
    urgency TEXT NOT NULL,
    is_emergency BOOLEAN NOT NULL DEFAULT false,
    red_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
    reasoning TEXT NOT NULL DEFAULT '',
    recommended_action TEXT NOT NULL DEFAULT '',
    safety_escalation JSONB,
    follow_up_questions JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 7. Incidents Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS incidents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    case_id TEXT,
    type TEXT NOT NULL DEFAULT 'medical_emergency',
    severity TEXT NOT NULL DEFAULT 'immediate' CHECK (severity IN ('routine', 'same_day', 'immediate', 'critical')),
    category TEXT NOT NULL DEFAULT 'emergency',
    location JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL DEFAULT 'reported' CHECK (status IN ('reported', 'escalating', 'acknowledged', 'resolved', 'false_alarm')),
    acknowledged_by UUID REFERENCES profiles(id) ON DELETE SET NULL,
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 8. Outbox Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS outbox (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id UUID REFERENCES incidents(id) ON DELETE SET NULL,
    booking_id TEXT,
    campaign_id TEXT,
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    channel TEXT NOT NULL DEFAULT 'whatsapp',
    recipient TEXT NOT NULL,
    to_masked TEXT,
    template_id TEXT,
    content TEXT NOT NULL,
    intent TEXT,
    idempotency_key TEXT UNIQUE,
    status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'attempted', 'delivered', 'failed')),
    attempts INTEGER NOT NULL DEFAULT 0,
    provider_ref TEXT,
    last_error TEXT,
    next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 9. Call Attempts Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS call_attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id UUID REFERENCES incidents(id) ON DELETE CASCADE,
    contact_id UUID REFERENCES emergency_contacts(id) ON DELETE SET NULL,
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    provider_sid TEXT,
    outcome TEXT NOT NULL DEFAULT 'queued' CHECK (outcome IN ('queued', 'completed', 'no-answer', 'busy', 'failed', 'machine')),
    dtmf TEXT,
    duration INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 10. Checkins Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS checkins (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    incident_id UUID REFERENCES incidents(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'in_progress', 'completed', 'missed', 'escalated')),
    scheduled_for TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    response JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 11. Caregivers Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS caregivers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    phone_number TEXT,
    care_category TEXT NOT NULL CHECK (care_category IN ('paramedic', 'nurse', 'gp_teleconsult', 'specialist', 'emergency')),
    care_types JSONB NOT NULL DEFAULT '[]'::jsonb,
    skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    qualifications JSONB NOT NULL DEFAULT '[]'::jsonb,
    verification_status TEXT NOT NULL DEFAULT 'pending' CHECK (verification_status IN ('pending', 'verified', 'rejected')),
    languages JSONB NOT NULL DEFAULT '["Hindi"]'::jsonb,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    address TEXT NOT NULL,
    rating NUMERIC(3, 2) NOT NULL DEFAULT 4.5,
    total_visits INTEGER NOT NULL DEFAULT 0,
    is_available BOOLEAN NOT NULL DEFAULT true,
    available_slots JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_url TEXT,
    provenance TEXT NOT NULL DEFAULT 'internal_directory',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 12. Caregiver Slots Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS caregiver_slots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    caregiver_id UUID NOT NULL REFERENCES caregivers(id) ON DELETE CASCADE,
    slot TEXT NOT NULL,
    start_time TIMESTAMPTZ,
    end_time TIMESTAMPTZ,
    is_booked BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 13. Caregiver Documents Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS caregiver_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    caregiver_id UUID NOT NULL REFERENCES caregivers(id) ON DELETE CASCADE,
    doc_type TEXT NOT NULL,
    doc_url TEXT NOT NULL,
    verified BOOLEAN NOT NULL DEFAULT false,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 14. Caregiver Reviews Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS caregiver_reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    caregiver_id UUID NOT NULL REFERENCES caregivers(id) ON DELETE CASCADE,
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    rating NUMERIC(3, 2) NOT NULL CHECK (rating >= 1.0 AND rating <= 5.0),
    text TEXT NOT NULL,
    tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 15. Matching Campaigns Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS matching_campaigns (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'CREATED' CHECK (status IN (
        'CREATED', 'DISCOVERING', 'RANKING', 'AWAITING_RESPONSES',
        'RETRYING', 'BOOKED', 'NO_MATCH_FOUND', 'DISCOVERY_FAILED',
        'CANCELLED', 'PAUSED'
    )),
    failure_outcome TEXT NOT NULL DEFAULT 'NONE',
    batch_size INTEGER NOT NULL DEFAULT 5,
    current_batch_index INTEGER NOT NULL DEFAULT 0,
    ranked_candidates JSONB NOT NULL DEFAULT '[]'::jsonb,
    contacted_caregiver_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    winning_caregiver_id TEXT,
    booking_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 16. Availability Requests Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS availability_requests (
    id TEXT PRIMARY KEY,
    campaign_id TEXT NOT NULL REFERENCES matching_campaigns(id) ON DELETE CASCADE,
    caregiver_id TEXT NOT NULL,
    caregiver_name TEXT NOT NULL,
    caregiver_phone TEXT,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN (
        'PENDING', 'ACCEPTED', 'DECLINED', 'EXPIRED', 'WITHDRAWN'
    )),
    batch_index INTEGER NOT NULL DEFAULT 0,
    expires_at TIMESTAMPTZ NOT NULL,
    responded_at TIMESTAMPTZ,
    response_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 17. Bookings Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bookings (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    campaign_id TEXT NOT NULL,
    caregiver_id TEXT NOT NULL,
    caregiver_name TEXT NOT NULL,
    user_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'CONFIRMED' CHECK (status IN (
        'CONFIRMED', 'CANCELLED', 'COMPLETED', 'DISPATCHED'
    )),
    scheduled_time TEXT NOT NULL DEFAULT 'same_day',
    service_location TEXT NOT NULL DEFAULT '',
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 18. Audit Log Table
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    actor TEXT,
    event TEXT NOT NULL,
    payload_hash TEXT,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==============================================================================
-- INDEXES
-- ==============================================================================
-- Critical index on outbox for background scheduler polling
CREATE INDEX IF NOT EXISTS idx_outbox_status_next ON outbox(status, next_attempt_at);

-- user_id indexes for performance and RLS enforcement everywhere
CREATE INDEX IF NOT EXISTS idx_emergency_contacts_user_id ON emergency_contacts(user_id);
CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_messages_user_id ON messages(user_id);
CREATE INDEX IF NOT EXISTS idx_patient_cases_user_id ON patient_cases(user_id);
CREATE INDEX IF NOT EXISTS idx_triage_assessments_user_id ON triage_assessments(user_id);
CREATE INDEX IF NOT EXISTS idx_incidents_user_id ON incidents(user_id);
CREATE INDEX IF NOT EXISTS idx_outbox_user_id ON outbox(user_id);
CREATE INDEX IF NOT EXISTS idx_call_attempts_user_id ON call_attempts(user_id);
CREATE INDEX IF NOT EXISTS idx_checkins_user_id ON checkins(user_id);
CREATE INDEX IF NOT EXISTS idx_caregivers_user_id ON caregivers(user_id);
CREATE INDEX IF NOT EXISTS idx_caregiver_reviews_user_id ON caregiver_reviews(user_id);
CREATE INDEX IF NOT EXISTS idx_matching_campaigns_user_id ON matching_campaigns(user_id);
CREATE INDEX IF NOT EXISTS idx_bookings_user_id ON bookings(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_actor_id ON audit_log(actor_id);

-- Operational lookup indexes
CREATE INDEX IF NOT EXISTS idx_availability_requests_campaign ON availability_requests(campaign_id, status);
CREATE INDEX IF NOT EXISTS idx_availability_requests_caregiver ON availability_requests(caregiver_id);
CREATE INDEX IF NOT EXISTS idx_caregiver_slots_caregiver ON caregiver_slots(caregiver_id, is_booked);
CREATE INDEX IF NOT EXISTS idx_caregivers_category_status ON caregivers(care_category, verification_status, is_available);

-- ==============================================================================
-- PUBLIC VIEW (Caregivers with phone_number masked/hidden)
-- ==============================================================================
CREATE OR REPLACE VIEW public_caregivers AS
SELECT
    id,
    name,
    care_category,
    care_types,
    skills,
    qualifications,
    verification_status,
    languages,
    latitude,
    longitude,
    address,
    rating,
    total_visits,
    is_available,
    available_slots,
    source_url,
    provenance,
    created_at,
    updated_at
FROM caregivers
WHERE verification_status = 'verified' AND is_available = true;

-- ==============================================================================
-- ROW-LEVEL SECURITY (RLS) POLICIES
-- ==============================================================================
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE emergency_contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE patient_cases ENABLE ROW LEVEL SECURITY;
ALTER TABLE triage_assessments ENABLE ROW LEVEL SECURITY;
ALTER TABLE incidents ENABLE ROW LEVEL SECURITY;
ALTER TABLE outbox ENABLE ROW LEVEL SECURITY;
ALTER TABLE call_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE checkins ENABLE ROW LEVEL SECURITY;
ALTER TABLE caregivers ENABLE ROW LEVEL SECURITY;
ALTER TABLE caregiver_slots ENABLE ROW LEVEL SECURITY;
ALTER TABLE caregiver_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE caregiver_reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE matching_campaigns ENABLE ROW LEVEL SECURITY;
ALTER TABLE availability_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE bookings ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;

-- Helper to safely get user id in Supabase auth or fallback session
CREATE OR REPLACE FUNCTION current_user_id()
RETURNS UUID
LANGUAGE sql
STABLE
AS $$
    SELECT COALESCE(
        auth.uid(),
        NULLIF(current_setting('request.jwt.claim.sub', true), '')::uuid
    );
$$;

-- 1. Profiles: users can read & write only their own profile
CREATE POLICY "Users read own profile" ON profiles
    FOR SELECT USING (id = current_user_id() OR user_id = current_user_id());
CREATE POLICY "Users update own profile" ON profiles
    FOR UPDATE USING (id = current_user_id() OR user_id = current_user_id());
CREATE POLICY "Users insert own profile" ON profiles
    FOR INSERT WITH CHECK (id = current_user_id() OR user_id = current_user_id());

-- 2. Emergency Contacts: only owner can read and write
CREATE POLICY "Owner read emergency contacts" ON emergency_contacts
    FOR SELECT USING (user_id = current_user_id());
CREATE POLICY "Owner write emergency contacts" ON emergency_contacts
    FOR ALL USING (user_id = current_user_id()) WITH CHECK (user_id = current_user_id());

-- 3. Conversations & Messages: user isolation
CREATE POLICY "Users access own conversations" ON conversations
    FOR ALL USING (user_id = current_user_id()) WITH CHECK (user_id = current_user_id());
CREATE POLICY "Users access own messages" ON messages
    FOR ALL USING (user_id = current_user_id()) WITH CHECK (user_id = current_user_id());

-- 4. Patient Cases & Triage
CREATE POLICY "Users access own cases" ON patient_cases
    FOR ALL USING (user_id = current_user_id()) WITH CHECK (user_id = current_user_id());
CREATE POLICY "Users access own triage" ON triage_assessments
    FOR ALL USING (user_id = current_user_id()) WITH CHECK (user_id = current_user_id());

-- 5. Incidents & Checkins
CREATE POLICY "Users access own incidents" ON incidents
    FOR ALL USING (user_id = current_user_id()) WITH CHECK (user_id = current_user_id());
CREATE POLICY "Users access own checkins" ON checkins
    FOR ALL USING (user_id = current_user_id()) WITH CHECK (user_id = current_user_id());

-- 6. Caregivers: base table restricted; public accesses via public_caregivers view
CREATE POLICY "Caregiver self manage" ON caregivers
    FOR ALL USING (user_id = current_user_id()) WITH CHECK (user_id = current_user_id());
CREATE POLICY "Public read verified caregivers via view" ON caregivers
    FOR SELECT USING (verification_status = 'verified');

CREATE POLICY "Public read caregiver slots" ON caregiver_slots
    FOR SELECT USING (true);
CREATE POLICY "Caregiver manage slots" ON caregiver_slots
    FOR ALL USING (
        EXISTS (SELECT 1 FROM caregivers WHERE caregivers.id = caregiver_slots.caregiver_id AND caregivers.user_id = current_user_id())
    );

CREATE POLICY "Caregiver documents owner" ON caregiver_documents
    FOR ALL USING (
        EXISTS (SELECT 1 FROM caregivers WHERE caregivers.id = caregiver_documents.caregiver_id AND caregivers.user_id = current_user_id())
    );

CREATE POLICY "Public read caregiver reviews" ON caregiver_reviews
    FOR SELECT USING (true);
CREATE POLICY "User create review" ON caregiver_reviews
    FOR INSERT WITH CHECK (user_id = current_user_id());

-- 7. Matching Campaigns, Requests & Bookings
CREATE POLICY "User access own campaigns" ON matching_campaigns
    FOR ALL USING (user_id = current_user_id()) WITH CHECK (user_id = current_user_id());
CREATE POLICY "Caregivers read availability requests" ON availability_requests
    FOR SELECT USING (true);
CREATE POLICY "User access own bookings" ON bookings
    FOR ALL USING (user_id = current_user_id()) WITH CHECK (user_id = current_user_id());

-- 8. Audit Log
CREATE POLICY "User view own audit logs" ON audit_log
    FOR SELECT USING (actor_id = current_user_id());

-- 9. Service Role Bypasses: Full Access on all tables
CREATE POLICY "Service role bypass profiles" ON profiles FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass emergency_contacts" ON emergency_contacts FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass conversations" ON conversations FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass messages" ON messages FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass patient_cases" ON patient_cases FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass triage_assessments" ON triage_assessments FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass incidents" ON incidents FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass outbox" ON outbox FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass call_attempts" ON call_attempts FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass checkins" ON checkins FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass caregivers" ON caregivers FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass caregiver_slots" ON caregiver_slots FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass caregiver_documents" ON caregiver_documents FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass caregiver_reviews" ON caregiver_reviews FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass matching_campaigns" ON matching_campaigns FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass availability_requests" ON availability_requests FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass bookings" ON bookings FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass audit_log" ON audit_log FOR ALL TO service_role USING (true) WITH CHECK (true);

-- ==============================================================================
-- ATOMIC SINGLE-WINNER CLAIM FUNCTION
-- Implements single-winner reservation lock from README.md Section 6.2
-- ==============================================================================
CREATE OR REPLACE FUNCTION claim_booking(
    p_campaign_id TEXT,
    p_caregiver_id TEXT
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_campaign matching_campaigns%ROWTYPE;
    v_booking_id TEXT;
    v_caregiver_name TEXT;
    v_case patient_cases%ROWTYPE;
    v_now TIMESTAMPTZ := NOW();
BEGIN
    -- 1. Atomic conditional update to claim single winner
    UPDATE matching_campaigns
    SET status = 'BOOKED',
        winning_caregiver_id = p_caregiver_id,
        updated_at = v_now
    WHERE id = p_campaign_id
      AND winning_caregiver_id IS NULL
      AND status IN ('AWAITING_RESPONSES', 'RETRYING')
    RETURNING * INTO v_campaign;

    IF NOT FOUND THEN
        RETURN jsonb_build_object(
            'success', false,
            'error', 'CONFLICT',
            'message', 'Campaign already booked or not in an active response state'
        );
    END IF;

    -- 2. Resolve caregiver name
    SELECT name INTO v_caregiver_name FROM caregivers WHERE id::text = p_caregiver_id;
    IF v_caregiver_name IS NULL THEN
        SELECT caregiver_name INTO v_caregiver_name
        FROM availability_requests
        WHERE campaign_id = p_campaign_id AND caregiver_id = p_caregiver_id
        LIMIT 1;
    END IF;
    IF v_caregiver_name IS NULL THEN
        v_caregiver_name := 'Caregiver ' || substr(p_caregiver_id, 1, 8);
    END IF;

    -- 3. Retrieve patient case for location / preferences
    SELECT * INTO v_case FROM patient_cases WHERE id = v_campaign.case_id;

    -- 4. Mark winning request as ACCEPTED
    UPDATE availability_requests
    SET status = 'ACCEPTED',
        responded_at = v_now
    WHERE campaign_id = p_campaign_id
      AND caregiver_id = p_caregiver_id
      AND status = 'PENDING';

    -- 5. Withdraw all competing pending requests in this campaign
    UPDATE availability_requests
    SET status = 'WITHDRAWN'
    WHERE campaign_id = p_campaign_id
      AND caregiver_id <> p_caregiver_id
      AND status = 'PENDING';

    -- 6. Insert confirmed booking record
    v_booking_id := 'book_' || substr(md5(random()::text || clock_timestamp()::text), 1, 12);
    INSERT INTO bookings (
        id,
        case_id,
        campaign_id,
        caregiver_id,
        caregiver_name,
        user_id,
        status,
        scheduled_time,
        service_location,
        notes,
        created_at,
        updated_at
    ) VALUES (
        v_booking_id,
        v_campaign.case_id,
        p_campaign_id,
        p_caregiver_id,
        v_caregiver_name,
        v_campaign.user_id,
        'CONFIRMED',
        COALESCE(v_case.scheduling_preference, 'same_day'),
        COALESCE(v_case.location_address, 'Patient Address'),
        'Confirmed via sva.ai atomic single-winner claim',
        v_now,
        v_now
    );

    -- 7. Record booking_id on campaign
    UPDATE matching_campaigns
    SET booking_id = v_booking_id
    WHERE id = p_campaign_id;

    RETURN jsonb_build_object(
        'success', true,
        'booking_id', v_booking_id,
        'campaign_id', p_campaign_id,
        'caregiver_id', p_caregiver_id,
        'status', 'CONFIRMED'
    );
END;
$$;
