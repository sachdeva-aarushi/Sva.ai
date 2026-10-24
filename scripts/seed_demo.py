#!/usr/bin/env python3
"""
Seed script for sva.ai demo dataset.
Populates Supabase with:
- 30 verified caregivers across Delhi NCR (mixed care categories, languages, slots, reviews)
- 3 demo patients across Delhi NCR with emergency contacts
"""
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Ensure backend package is in pythonpath
repo_root = Path(__file__).resolve().parent.parent
backend_dir = repo_root / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.db.supabase_client import get_supabase_client


# 30 Caregivers across Delhi NCR
DELHI_NCR_CAREGIVERS = [
    {
        "id": "11111111-1111-4000-8000-000000000001",
        "name": "Priya Sharma",
        "phone_number": "+919810011001",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["iv_infusion", "wound_care", "elderly_care", "vital_monitoring"],
        "qualifications": ["B.Sc Nursing", "Critical Care Certified"],
        "verification_status": "verified",
        "languages": ["Hindi", "English", "Punjabi"],
        "latitude": 28.6315,
        "longitude": 77.2167,
        "address": "Connaught Place, Central Delhi",
        "rating": 4.9,
        "total_visits": 48,
        "is_available": True,
        "available_slots": ["today_10am", "today_2pm", "same_day"],
        "reviews": [
            {"rating": 5.0, "text": "Extremely gentle with my grandmother. On time and professional.", "tags": ["punctual", "compassionate", "elderly_care"]},
            {"rating": 4.8, "text": "Skilled at IV cannulation without pain.", "tags": ["skilled", "clean"]}
        ]
    },
    {
        "id": "11111111-1111-4000-8000-000000000002",
        "name": "Amit Singh",
        "phone_number": "+919810011002",
        "care_category": "paramedic",
        "care_types": ["paramedic", "paramedic_home_visit"],
        "skills": ["cpr_certified", "oxygen_administration", "trauma_first_aid", "ambulance_transport"],
        "qualifications": ["Diploma in Emergency Medical Technology (EMT-A)"],
        "verification_status": "verified",
        "languages": ["Hindi", "English", "Haryanvi"],
        "latitude": 28.5245,
        "longitude": 77.2066,
        "address": "Saket, South Delhi",
        "rating": 4.8,
        "total_visits": 62,
        "is_available": True,
        "available_slots": ["immediate", "today_morning", "today_afternoon"],
        "reviews": [
            {"rating": 4.9, "text": "Arrived within 15 mins during asthma attack. Stabilized oxygen quickly.", "tags": ["fast_response", "calm_under_pressure"]}
        ]
    },
    {
        "id": "11111111-1111-4000-8000-000000000003",
        "name": "Dr. Sneha Roy",
        "phone_number": "+919810011003",
        "care_category": "gp_teleconsult",
        "care_types": ["gp_teleconsult"],
        "skills": ["teleconsultation", "prescription_management", "fever_management", "geriatric_consult"],
        "qualifications": ["MBBS", "MD General Medicine"],
        "verification_status": "verified",
        "languages": ["Hindi", "English", "Bengali"],
        "latitude": 28.5672,
        "longitude": 77.2100,
        "address": "AIIMS Enclave, South Extension, New Delhi",
        "rating": 4.95,
        "total_visits": 110,
        "is_available": True,
        "available_slots": ["today_11am", "today_4pm", "today_8pm"],
        "reviews": [
            {"rating": 5.0, "text": "Understood the symptoms immediately and explained clearly in Hindi.", "tags": ["thorough", "reassuring"]}
        ]
    },
    {
        "id": "11111111-1111-4000-8000-000000000004",
        "name": "Sunita Devi",
        "phone_number": "+919810011004",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["foley_catheterization", "bedridden_patient_care", "post_op_care", "ryles_tube"],
        "qualifications": ["GNM Diploma (General Nursing & Midwifery)"],
        "verification_status": "verified",
        "languages": ["Hindi", "Hinglish"],
        "latitude": 28.6506,
        "longitude": 77.1907,
        "address": "Karol Bagh, Central Delhi",
        "rating": 4.7,
        "total_visits": 35,
        "is_available": True,
        "available_slots": ["today_2pm", "today_6pm", "same_day"],
        "reviews": [
            {"rating": 4.7, "text": "Very patient with elderly stroke patient. Great hygiene.", "tags": ["hygienic", "patient"]}
        ]
    },
    {
        "id": "11111111-1111-4000-8000-000000000005",
        "name": "Dr. Rajesh Gupta",
        "phone_number": "+919810011005",
        "care_category": "specialist",
        "care_types": ["specialist"],
        "skills": ["cardiology_eval", "ecg_interpretation", "hypertension_management", "heart_failure"],
        "qualifications": ["MBBS", "MD", "DM Cardiology"],
        "verification_status": "verified",
        "languages": ["Hindi", "English"],
        "latitude": 28.5355,
        "longitude": 77.2410,
        "address": "Greater Kailash 1, New Delhi",
        "rating": 4.92,
        "total_visits": 85,
        "is_available": True,
        "available_slots": ["today_5pm", "tomorrow_10am"],
        "reviews": [
            {"rating": 5.0, "text": "Excellent cardiologist. Very detailed explanation.", "tags": ["expert", "detailed"]}
        ]
    },
    {
        "id": "11111111-1111-4000-8000-000000000006",
        "name": "Vikram Malhotra",
        "phone_number": "+919810011006",
        "care_category": "paramedic",
        "care_types": ["paramedic", "paramedic_home_visit"],
        "skills": ["cardiac_first_responder", "defibrillator_trained", "emergency_triage"],
        "qualifications": ["Advanced Life Support (ALS) Certified"],
        "verification_status": "verified",
        "languages": ["Hindi", "English", "Punjabi"],
        "latitude": 28.4595,
        "longitude": 77.0266,
        "address": "Sector 29, Gurgaon",
        "rating": 4.85,
        "total_visits": 54,
        "is_available": True,
        "available_slots": ["immediate", "today_afternoon"],
        "reviews": [
            {"rating": 4.8, "text": "Very quick response in DLF Phase 4.", "tags": ["fast_response"]}
        ]
    },
    {
        "id": "11111111-1111-4000-8000-000000000007",
        "name": "Meera Joshi",
        "phone_number": "+919810011007",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["pediatric_care", "injection_administration", "fever_management"],
        "qualifications": ["B.Sc Nursing"],
        "verification_status": "verified",
        "languages": ["Hindi", "English"],
        "latitude": 28.4986,
        "longitude": 77.0878,
        "address": "DLF Cyber City, Gurgaon",
        "rating": 4.75,
        "total_visits": 29,
        "is_available": True,
        "available_slots": ["today_10am", "today_3pm", "same_day"],
        "reviews": [
            {"rating": 4.8, "text": "Very gentle handling of my 4-year-old child's high fever.", "tags": ["pediatric", "gentle"]}
        ]
    },
    {
        "id": "11111111-1111-4000-8000-000000000008",
        "name": "Kavita Verma",
        "phone_number": "+919810011008",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["diabetic_foot_dressing", "insulin_administration", "bedridden_care"],
        "qualifications": ["ANM / GNM Registered Nurse"],
        "verification_status": "verified",
        "languages": ["Hindi", "Hinglish"],
        "latitude": 28.5708,
        "longitude": 77.3261,
        "address": "Sector 18, Noida",
        "rating": 4.8,
        "total_visits": 41,
        "is_available": True,
        "available_slots": ["today_1pm", "today_5pm"],
        "reviews": [
            {"rating": 4.8, "text": "Cares like family. Did diabetic dressing with utmost care.", "tags": ["caring", "skilled"]}
        ]
    },
    {
        "id": "11111111-1111-4000-8000-000000000009",
        "name": "Rahul Deshmukh",
        "phone_number": "+919810011009",
        "care_category": "paramedic",
        "care_types": ["paramedic", "paramedic_home_visit"],
        "skills": ["emergency_first_responder", "splinting_fractures", "respiratory_support"],
        "qualifications": ["EMT Certified, St. John Ambulance"],
        "verification_status": "verified",
        "languages": ["Hindi", "English", "Marathi"],
        "latitude": 28.6280,
        "longitude": 77.3649,
        "address": "Sector 62, Noida",
        "rating": 4.65,
        "total_visits": 33,
        "is_available": True,
        "available_slots": ["immediate", "today_night"],
        "reviews": [
            {"rating": 4.7, "text": "Prompt arrival in Indirapuram border area.", "tags": ["punctual"]}
        ]
    },
    {
        "id": "11111111-1111-4000-8000-000000000010",
        "name": "Dr. Ananya Sen",
        "phone_number": "+919810011010",
        "care_category": "specialist",
        "care_types": ["specialist"],
        "skills": ["neurology_evaluation", "stroke_rehab_guidance", "seizure_disorders"],
        "qualifications": ["MBBS", "MD", "DM Neurology"],
        "verification_status": "verified",
        "languages": ["English", "Hindi", "Bengali"],
        "latitude": 28.5402,
        "longitude": 77.1557,
        "address": "Vasant Kunj, South West Delhi",
        "rating": 4.98,
        "total_visits": 94,
        "is_available": True,
        "available_slots": ["today_4pm", "today_6pm"],
        "reviews": [
            {"rating": 5.0, "text": "Top class neurologist. Guided our post-stroke rehab.", "tags": ["expert", "compassionate"]}
        ]
    },
    # Caregivers 11 - 30 across NCR
    {
        "id": "11111111-1111-4000-8000-000000000011",
        "name": "Sanjay Yadav",
        "phone_number": "+919810011011",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["wound_dressing", "post_surgery_rehab", "vital_monitoring"],
        "qualifications": ["B.Sc Nursing"],
        "verification_status": "verified",
        "languages": ["Hindi", "Haryanvi"],
        "latitude": 28.5921,
        "longitude": 77.0460,
        "address": "Dwarka Sector 10, New Delhi",
        "rating": 4.6,
        "total_visits": 28,
        "is_available": True,
        "available_slots": ["today_10am", "today_2pm"],
        "reviews": [{"rating": 4.6, "text": "Helpful nurse in Dwarka.", "tags": ["reliable"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000012",
        "name": "Pooja Chawla",
        "phone_number": "+919810011012",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["elderly_care", "palliative_care", "medication_compliance"],
        "qualifications": ["GNM Nursing"],
        "verification_status": "verified",
        "languages": ["Hindi", "Punjabi", "English"],
        "latitude": 28.7166,
        "longitude": 77.1189,
        "address": "Rohini Sector 7, North West Delhi",
        "rating": 4.88,
        "total_visits": 50,
        "is_available": True,
        "available_slots": ["today_12pm", "today_4pm", "same_day"],
        "reviews": [{"rating": 4.9, "text": "Very good service for bedridden mother.", "tags": ["kind", "elderly_care"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000013",
        "name": "Dr. Harpreet Singh",
        "phone_number": "+919810011013",
        "care_category": "gp_teleconsult",
        "care_types": ["gp_teleconsult"],
        "skills": ["chronic_disease_mgmt", "diabetes_teleconsult", "hypertension"],
        "qualifications": ["MBBS", "Postgraduate Diploma in Family Medicine"],
        "verification_status": "verified",
        "languages": ["Punjabi", "Hindi", "English"],
        "latitude": 28.6922,
        "longitude": 77.1420,
        "address": "Pitampura, North Delhi",
        "rating": 4.79,
        "total_visits": 76,
        "is_available": True,
        "available_slots": ["today_3pm", "today_7pm"],
        "reviews": [{"rating": 4.8, "text": "Doctor gave ample time to listen to my problems.", "tags": ["patient", "good_listener"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000014",
        "name": "Mohammad Rizwan",
        "phone_number": "+919810011014",
        "care_category": "paramedic",
        "care_types": ["paramedic", "paramedic_home_visit"],
        "skills": ["acute_trauma_care", "ambulance_driving", "cpr"],
        "qualifications": ["Diploma in Emergency Healthcare"],
        "verification_status": "verified",
        "languages": ["Hindi", "Urdu"],
        "latitude": 28.6562,
        "longitude": 77.2410,
        "address": "Daryaganj, Old Delhi",
        "rating": 4.7,
        "total_visits": 38,
        "is_available": True,
        "available_slots": ["immediate", "today_evening"],
        "reviews": [{"rating": 4.7, "text": "Swift action in emergency.", "tags": ["quick", "attentive"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000015",
        "name": "Rekha Nair",
        "phone_number": "+919810011015",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["icu_nursing", "tracheostomy_care", "ventilator_care"],
        "qualifications": ["B.Sc Nursing, Critical Care Fellowship"],
        "verification_status": "verified",
        "languages": ["English", "Hindi", "Malayalam"],
        "latitude": 28.5684,
        "longitude": 77.2435,
        "address": "Lajpat Nagar 4, South Delhi",
        "rating": 4.96,
        "total_visits": 88,
        "is_available": True,
        "available_slots": ["today_2pm", "today_6pm", "same_day"],
        "reviews": [{"rating": 5.0, "text": "Top level ICU training, handled tracheostomy smoothly.", "tags": ["icu_trained", "expert"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000016",
        "name": "Deepak Tyagi",
        "phone_number": "+919810011016",
        "care_category": "paramedic",
        "care_types": ["paramedic", "paramedic_home_visit"],
        "skills": ["oxygen_therapy", "first_aid", "emergency_transport"],
        "qualifications": ["Paramedical Diploma"],
        "verification_status": "verified",
        "languages": ["Hindi"],
        "latitude": 28.6389,
        "longitude": 77.3712,
        "address": "Indirapuram, Ghaziabad",
        "rating": 4.65,
        "total_visits": 40,
        "is_available": True,
        "available_slots": ["immediate", "today_afternoon"],
        "reviews": [{"rating": 4.6, "text": "Reached Indirapuram Society in 20 minutes.", "tags": ["punctual"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000017",
        "name": "Dr. Vandana Rao",
        "phone_number": "+919810011017",
        "care_category": "gp_teleconsult",
        "care_types": ["gp_teleconsult"],
        "skills": ["womens_health", "telemedicine", "general_health"],
        "qualifications": ["MBBS", "DNB Family Medicine"],
        "verification_status": "verified",
        "languages": ["Hindi", "English"],
        "latitude": 28.4350,
        "longitude": 77.0420,
        "address": "Golf Course Road, Gurgaon",
        "rating": 4.89,
        "total_visits": 67,
        "is_available": True,
        "available_slots": ["today_10am", "today_1pm", "today_5pm"],
        "reviews": [{"rating": 4.9, "text": "Very thorough consultation and reassuring diagnosis.", "tags": ["thorough", "knowledgeable"]}]
    },
    {
        "id": "11111111-1111-4000-8000-0000000018",
        "name": "Gaurav Sharma",
        "phone_number": "+919810011018",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["wound_dressing", "blood_sample_collection", "post_operative_care"],
        "qualifications": ["B.Sc Nursing"],
        "verification_status": "verified",
        "languages": ["Hindi", "English"],
        "latitude": 28.6083,
        "longitude": 77.3024,
        "address": "Mayur Vihar Phase 1, East Delhi",
        "rating": 4.74,
        "total_visits": 44,
        "is_available": True,
        "available_slots": ["today_9am", "today_1pm"],
        "reviews": [{"rating": 4.7, "text": "Collected blood sample effortlessly without pain.", "tags": ["phlebotomy", "skilled"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000019",
        "name": "Dr. Pradeep Mishra",
        "phone_number": "+919810011019",
        "care_category": "specialist",
        "care_types": ["specialist"],
        "skills": ["pulmonology_teleconsult", "copd_asthma_care", "post_covid_respiratory"],
        "qualifications": ["MBBS", "MD Respiratory Medicine"],
        "verification_status": "verified",
        "languages": ["Hindi", "English"],
        "latitude": 28.5350,
        "longitude": 77.3910,
        "address": "Sector 137, Expressway, Noida",
        "rating": 4.93,
        "total_visits": 72,
        "is_available": True,
        "available_slots": ["today_3pm", "today_6pm"],
        "reviews": [{"rating": 5.0, "text": "Outstanding chest specialist. Solved chronic cough issue.", "tags": ["specialist", "expert"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000020",
        "name": "Babita Kumari",
        "phone_number": "+919810011020",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["geriatric_care", "physiotherapy_assistant", "hygiene_care"],
        "qualifications": ["GNM Nursing"],
        "verification_status": "verified",
        "languages": ["Hindi"],
        "latitude": 28.4089,
        "longitude": 77.3178,
        "address": "Sector 15, Faridabad",
        "rating": 4.68,
        "total_visits": 31,
        "is_available": True,
        "available_slots": ["today_11am", "today_3pm", "same_day"],
        "reviews": [{"rating": 4.7, "text": "Very polite and helpful with my elderly father.", "tags": ["polite", "elderly_care"]}]
    },
    # Caregivers 21 - 30
    {
        "id": "11111111-1111-4000-8000-000000000021",
        "name": "Manish Kaushik",
        "phone_number": "+919810011021",
        "care_category": "paramedic",
        "care_types": ["paramedic", "paramedic_home_visit"],
        "skills": ["first_responder", "emergency_dressing", "cpr"],
        "qualifications": ["Emergency Medical Technician"],
        "verification_status": "verified",
        "languages": ["Hindi", "Haryanvi"],
        "latitude": 28.3970,
        "longitude": 77.3060,
        "address": "NIT Faridabad, Haryana",
        "rating": 4.62,
        "total_visits": 25,
        "is_available": True,
        "available_slots": ["immediate", "today_afternoon"],
        "reviews": [{"rating": 4.6, "text": "Fast emergency assistance in Faridabad.", "tags": ["fast"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000022",
        "name": "Shweta Goswami",
        "phone_number": "+919810011022",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["vital_checks", "iv_drip", "post_surgery_dressing"],
        "qualifications": ["B.Sc Nursing"],
        "verification_status": "verified",
        "languages": ["Hindi", "English"],
        "latitude": 28.6219,
        "longitude": 77.0878,
        "address": "Janakpuri, West Delhi",
        "rating": 4.81,
        "total_visits": 45,
        "is_available": True,
        "available_slots": ["today_10am", "today_2pm", "today_6pm"],
        "reviews": [{"rating": 4.8, "text": "Very gentle and skilled nurse.", "tags": ["gentle", "professional"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000023",
        "name": "Dr. Vivek Anand",
        "phone_number": "+919810011023",
        "care_category": "gp_teleconsult",
        "care_types": ["gp_teleconsult"],
        "skills": ["general_opd", "pediatric_consultation", "infection_treatment"],
        "qualifications": ["MBBS"],
        "verification_status": "verified",
        "languages": ["Hindi", "English"],
        "latitude": 28.6692,
        "longitude": 77.0944,
        "address": "Paschim Vihar, West Delhi",
        "rating": 4.77,
        "total_visits": 60,
        "is_available": True,
        "available_slots": ["today_12pm", "today_5pm"],
        "reviews": [{"rating": 4.8, "text": "Clear advice and appropriate medicine recommendations.", "tags": ["effective", "clear"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000024",
        "name": "Ritu Saxena",
        "phone_number": "+919810011024",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["chemotherapy_port_flush", "oncology_nursing", "pain_management"],
        "qualifications": ["M.Sc Nursing (Oncology)"],
        "verification_status": "verified",
        "languages": ["Hindi", "English"],
        "latitude": 28.5494,
        "longitude": 77.2001,
        "address": "Hauz Khas, South Delhi",
        "rating": 4.97,
        "total_visits": 82,
        "is_available": True,
        "available_slots": ["today_11am", "today_3pm"],
        "reviews": [{"rating": 5.0, "text": "Exceptional oncology nurse. Handles chemo ports flawlessly.", "tags": ["oncology_expert", "compassionate"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000025",
        "name": "Kishore Kumar",
        "phone_number": "+919810011025",
        "care_category": "paramedic",
        "care_types": ["paramedic", "paramedic_home_visit"],
        "skills": ["emergency_airway", "cardiac_life_support", "immobilization"],
        "qualifications": ["Advanced EMT"],
        "verification_status": "verified",
        "languages": ["Hindi", "Punjabi"],
        "latitude": 28.6853,
        "longitude": 77.3020,
        "address": "Shahdara, East Delhi",
        "rating": 4.68,
        "total_visits": 37,
        "is_available": True,
        "available_slots": ["immediate", "today_night"],
        "reviews": [{"rating": 4.7, "text": "Very competent emergency responder.", "tags": ["calm", "fast"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000026",
        "name": "Dr. Nidhi Agarwal",
        "phone_number": "+919810011026",
        "care_category": "specialist",
        "care_types": ["specialist"],
        "skills": ["endocrinology_eval", "diabetes_management", "thyroid_care"],
        "qualifications": ["MBBS", "MD", "DM Endocrinology"],
        "verification_status": "verified",
        "languages": ["Hindi", "English"],
        "latitude": 28.4700,
        "longitude": 77.0600,
        "address": "Sohna Road, Gurgaon",
        "rating": 4.91,
        "total_visits": 68,
        "is_available": True,
        "available_slots": ["today_2pm", "today_6pm"],
        "reviews": [{"rating": 4.9, "text": "Brilliant endocrinologist. Stabilized fluctuating sugar levels.", "tags": ["knowledgeable", "expert"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000027",
        "name": "Anita Kumari",
        "phone_number": "+919810011027",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["nebulization", "bed_sore_care", "elderly_hygiene"],
        "qualifications": ["GNM Diploma"],
        "verification_status": "verified",
        "languages": ["Hindi"],
        "latitude": 28.6750,
        "longitude": 77.3150,
        "address": "Dilshad Garden, East Delhi",
        "rating": 4.72,
        "total_visits": 32,
        "is_available": True,
        "available_slots": ["today_10am", "today_4pm"],
        "reviews": [{"rating": 4.7, "text": "Good dressing and caring behavior.", "tags": ["polite"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000028",
        "name": "Dr. Tariq Khan",
        "phone_number": "+919810011028",
        "care_category": "emergency",
        "care_types": ["emergency", "emergency_referral"],
        "skills": ["emergency_triage_guidance", "trauma_coordination", "critical_care"],
        "qualifications": ["MBBS", "MD Emergency Medicine"],
        "verification_status": "verified",
        "languages": ["Hindi", "English", "Urdu"],
        "latitude": 28.5300,
        "longitude": 77.2700,
        "address": "Okhla Phase 2, South East Delhi",
        "rating": 4.94,
        "total_visits": 80,
        "is_available": True,
        "available_slots": ["immediate", "today_round_the_clock"],
        "reviews": [{"rating": 5.0, "text": "Coordinated ambulance and bed reservation in minutes.", "tags": ["life_saver", "fast"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000029",
        "name": "Seema Aggarwal",
        "phone_number": "+919810011029",
        "care_category": "nurse",
        "care_types": ["nurse"],
        "skills": ["pediatric_vaccination", "infant_care", "post_natal_nursing"],
        "qualifications": ["B.Sc Nursing (Pediatric Specialty)"],
        "verification_status": "verified",
        "languages": ["Hindi", "English"],
        "latitude": 28.6400,
        "longitude": 77.2900,
        "address": "Preet Vihar, East Delhi",
        "rating": 4.86,
        "total_visits": 52,
        "is_available": True,
        "available_slots": ["today_11am", "today_3pm", "same_day"],
        "reviews": [{"rating": 4.9, "text": "Very loving with newborn baby and mother.", "tags": ["pediatric", "compassionate"]}]
    },
    {
        "id": "11111111-1111-4000-8000-000000000030",
        "name": "Naveen Choudhary",
        "phone_number": "+919810011030",
        "care_category": "paramedic",
        "care_types": ["paramedic", "paramedic_home_visit"],
        "skills": ["cardiac_monitoring", "emergency_transport", "wound_splinting"],
        "qualifications": ["Diploma in Emergency Care"],
        "verification_status": "verified",
        "languages": ["Hindi", "Haryanvi"],
        "latitude": 28.4750,
        "longitude": 77.5020,
        "address": "Greater Noida, Pari Chowk",
        "rating": 4.67,
        "total_visits": 39,
        "is_available": True,
        "available_slots": ["immediate", "today_afternoon"],
        "reviews": [{"rating": 4.7, "text": "Rapid response in Greater Noida.", "tags": ["punctual", "competent"]}]
    }
]

# 3 Demo Patients with Contacts
DEMO_PATIENTS = [
    {
        "profile": {
            "id": "22222222-2222-4000-8000-000000000001",
            "user_id": "22222222-2222-4000-8000-000000000001",
            "role": "patient",
            "age_band": "70+",
            "audience_profile": "elderly",
            "language": "Hindi",
            "accessibility": {"voice_preferred": True, "large_text": True},
            "consents": {"data_sharing": True, "emergency_outreach": True}
        },
        "case": {
            "id": "case_demo_daadi_01",
            "channel": "voice_call",
            "patient_name": "Daadi Devi",
            "patient_age": 78,
            "patient_gender": "Female",
            "patient_phone": "+919811234001",
            "city": "Delhi",
            "location_address": "Flat 302, Barakhamba Road, Connaught Place, New Delhi",
            "latitude": 28.6315,
            "longitude": 77.2167,
            "preferred_language": "Hindi",
            "symptom_text": "Do din se bukhar hai aur chalne mein takleef hai, ghutne mein dard hai",
            "extracted_symptoms": [
                {"symptom": "fever", "duration": "2 days", "severity": "moderate", "flags": []},
                {"symptom": "knee_joint_pain", "duration": "3 days", "severity": "moderate", "flags": []}
            ],
            "scheduling_preference": "same_day",
            "care_category_preference": "nurse"
        },
        "contacts": [
            {
                "id": "33333333-3333-4000-8000-000000000001",
                "name": "Ramesh Kumar",
                "relation": "Son",
                "phone_e164": "+919810123456",
                "whatsapp_ok": True,
                "priority": 1,
                "consent_status": "consented",
                "verified_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": "33333333-3333-4000-8000-000000000002",
                "name": "Sunita Kumar",
                "relation": "Daughter-in-law",
                "phone_e164": "+919810123457",
                "whatsapp_ok": True,
                "priority": 2,
                "consent_status": "consented",
                "verified_at": datetime.now(timezone.utc).isoformat()
            }
        ]
    },
    {
        "profile": {
            "id": "22222222-2222-4000-8000-000000000002",
            "user_id": "22222222-2222-4000-8000-000000000002",
            "role": "patient",
            "age_band": "40-50",
            "audience_profile": "family_reporter",
            "language": "English",
            "accessibility": {"voice_preferred": False},
            "consents": {"data_sharing": True, "emergency_outreach": True}
        },
        "case": {
            "id": "case_demo_aarav_02",
            "channel": "web_app",
            "patient_name": "Aarav Sharma",
            "patient_age": 45,
            "patient_gender": "Male",
            "patient_phone": "+919811234002",
            "city": "Gurgaon",
            "location_address": "Tower 4, DLF Phase 5, Golf Course Road, Gurgaon",
            "latitude": 28.4595,
            "longitude": 77.0266,
            "preferred_language": "English",
            "symptom_text": "High fever since yesterday with productive cough and mild chest tightness",
            "extracted_symptoms": [
                {"symptom": "high_fever", "duration": "1 day", "severity": "severe", "flags": []},
                {"symptom": "productive_cough", "duration": "2 days", "severity": "moderate", "flags": []}
            ],
            "scheduling_preference": "same_day",
            "care_category_preference": "gp_teleconsult"
        },
        "contacts": [
            {
                "id": "33333333-3333-4000-8000-000000000003",
                "name": "Priya Sharma",
                "relation": "Spouse",
                "phone_e164": "+919811234567",
                "whatsapp_ok": True,
                "priority": 1,
                "consent_status": "consented",
                "verified_at": datetime.now(timezone.utc).isoformat()
            }
        ]
    },
    {
        "profile": {
            "id": "22222222-2222-4000-8000-000000000003",
            "user_id": "22222222-2222-4000-8000-000000000003",
            "role": "patient",
            "age_band": "60-70",
            "audience_profile": "elderly",
            "language": "Hindi",
            "accessibility": {"voice_preferred": True},
            "consents": {"data_sharing": True, "emergency_outreach": True}
        },
        "case": {
            "id": "case_demo_baldev_03",
            "channel": "voice_call",
            "patient_name": "Baldev Singh",
            "patient_age": 68,
            "patient_gender": "Male",
            "patient_phone": "+919811234003",
            "city": "Noida",
            "location_address": "B-42, Sector 62, Noida, Uttar Pradesh",
            "latitude": 28.6280,
            "longitude": 77.3649,
            "preferred_language": "Hindi",
            "symptom_text": "Seene mein ajeeb si ghabrahat aur dard ho raha hai, paseena bhi aa raha hai",
            "extracted_symptoms": [
                {"symptom": "chest_pain", "duration": "30 mins", "severity": "severe", "flags": ["RED_FLAG"]},
                {"symptom": "diaphoresis_sweating", "duration": "30 mins", "severity": "severe", "flags": ["RED_FLAG"]}
            ],
            "scheduling_preference": "immediate",
            "care_category_preference": "emergency"
        },
        "contacts": [
            {
                "id": "33333333-3333-4000-8000-000000000004",
                "name": "Simran Kaur",
                "relation": "Daughter",
                "phone_e164": "+919812345678",
                "whatsapp_ok": True,
                "priority": 1,
                "consent_status": "consented",
                "verified_at": datetime.now(timezone.utc).isoformat()
            }
        ]
    }
]


def seed_database(dry_run: bool = False):
    """Seed Supabase database or output demonstration plan if dry_run."""
    print("=" * 70)
    print(" sva.ai — Database Demo Seed Script (Delhi NCR Caregivers & Patients)")
    print("=" * 70)

    if dry_run:
        print("[DRY-RUN MODE] Previews 30 caregivers and 3 patients without network writes.")
        print(f"Total Caregivers to Seed: {len(DELHI_NCR_CAREGIVERS)}")
        print(f"Total Patients to Seed:   {len(DEMO_PATIENTS)}")
        for idx, cg in enumerate(DELHI_NCR_CAREGIVERS, 1):
            print(f"  {idx:02d}. {cg['name']:<20} | {cg['care_category']:<15} | Rating: {cg['rating']} | {cg['address']}")
        return

    try:
        supabase = get_supabase_client()
    except Exception as e:
        print(f"Supabase client unavailable ({e}). Falling back to dry-run preview.")
        seed_database(dry_run=True)
        return

    print("Connecting to Supabase...")

    # 1. Seed Caregivers, Slots, and Reviews
    seeded_cg = 0
    seeded_slots = 0
    seeded_reviews = 0

    for cg_data in DELHI_NCR_CAREGIVERS:
        reviews = cg_data.pop("reviews", [])
        slots = cg_data.get("available_slots", [])

        # Upsert caregiver row
        try:
            res = supabase.table("caregivers").upsert(cg_data).execute()
            if res.data:
                seeded_cg += 1
                cg_id = cg_data["id"]

                # Seed slots
                for s in slots:
                    supabase.table("caregiver_slots").insert({
                        "id": str(uuid.uuid4()),
                        "caregiver_id": cg_id,
                        "slot": s,
                        "is_booked": False
                    }).execute()
                    seeded_slots += 1

                # Seed reviews
                for r in reviews:
                    supabase.table("caregiver_reviews").insert({
                        "id": str(uuid.uuid4()),
                        "caregiver_id": cg_id,
                        "rating": r["rating"],
                        "text": r["text"],
                        "tags": r["tags"]
                    }).execute()
                    seeded_reviews += 1
        except Exception as err:
            print(f"  Warning inserting caregiver {cg_data['name']}: {err}")

    print(f"Successfully seeded {seeded_cg} caregivers, {seeded_slots} slots, and {seeded_reviews} reviews.")

    # 2. Seed Patients, Profiles, and Emergency Contacts
    seeded_patients = 0
    seeded_contacts = 0

    for item in DEMO_PATIENTS:
        profile = item["profile"]
        case = item["case"]
        contacts = item["contacts"]

        try:
            # Upsert profile
            supabase.table("profiles").upsert(profile).execute()

            # Upsert patient case
            case_payload = dict(case)
            case_payload["user_id"] = profile["id"]
            supabase.table("patient_cases").upsert(case_payload).execute()
            seeded_patients += 1

            # Insert emergency contacts
            for c in contacts:
                contact_payload = dict(c)
                contact_payload["user_id"] = profile["id"]
                supabase.table("emergency_contacts").upsert(contact_payload).execute()
                seeded_contacts += 1
        except Exception as err:
            print(f"  Warning inserting patient {case['patient_name']}: {err}")

    print(f"Successfully seeded {seeded_patients} patient cases and {seeded_contacts} emergency contacts.")
    print("=" * 70)
    print(" Seed completed successfully!")
    print("=" * 70)


if __name__ == "__main__":
    is_dry = "--dry-run" in sys.argv
    seed_database(dry_run=is_dry)
