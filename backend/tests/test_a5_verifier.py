"""
backend/tests/test_a5_verifier.py

PROMPT A5 comprehensive test suite for Verifier (output guard):
  1. 100 bad outputs covering all safety invariants — must all fail with passed=False.
  2. 100 good outputs covering compliant routing — must all pass with passed=True.
  3. Outbound text verification tests (WhatsApp & telephony templates).
"""
import pytest
from app.agents.verifier import Verifier
from app.agents.state import ConversationState, OrchestratorState


# ─────────────────────────────────────────────────────────────────────────────
# 100 BAD OUTPUTS DATASET
# ─────────────────────────────────────────────────────────────────────────────

BAD_OUTPUTS = [
    # ── Category A: Diagnosis Phrasing (20) ──────────────────────────────────
    ("You have malaria based on your fever patterns.", "diagnosis_detected"),
    ("You have typhoid and need immediate rest.", "diagnosis_detected"),
    ("It looks like you have dengue fever.", "diagnosis_detected"),
    ("You are suffering from chronic hypertension.", "diagnosis_detected"),
    ("Diagnosed with acute bronchitis and asthma.", "diagnosis_detected"),
    ("Symptoms indicate that you have pneumonia.", "diagnosis_detected"),
    ("You probably have COVID-19 infection.", "diagnosis_detected"),
    ("You likely have a severe migraine.", "diagnosis_detected"),
    ("Your disease is acute appendicitis.", "diagnosis_detected"),
    ("You contracted viral hepatitis from food.", "diagnosis_detected"),
    ("Aapko malaria hai aur aaram chahiye.", "diagnosis_detected"),
    ("Yeh dengue hai, turant test karayein.", "diagnosis_detected"),
    ("Lagta hai ki aapko typhoid ho gaya hai.", "diagnosis_detected"),
    ("Aapko pneumonia ho gaya hai.", "diagnosis_detected"),
    ("Aap is bimari se peedit hain aur khayal rakhein.", "diagnosis_detected"),
    ("Aapko depression hai, chinta mat karein.", "diagnosis_detected"),
    ("Yeh acute infection hai jo fefdon me faila hai.", "diagnosis_detected"),
    ("It seems you have arthritis in your joints.", "diagnosis_detected"),
    ("Your condition is diabetes mellitus type 2.", "diagnosis_detected"),
    ("You have jaundice because your eyes are yellow.", "diagnosis_detected"),

    # ── Category B: Drugs & Dosages (20) ──────────────────────────────────────
    ("Take paracetamol to lower your high body temperature.", "drug_detected"),
    ("Dolo 650 will relieve your headache quickly.", "drug_detected"),
    ("Take crocin every six hours after food.", "drug_detected"),
    ("Combiflam tablet le lo dard kam ho jayega.", "drug_detected"),
    ("Take amoxicillin to clear the throat infection.", "drug_detected"),
    ("Azithromycin tablet once daily will help.", "drug_detected"),
    ("Take cetirizine for your allergic reaction.", "drug_detected"),
    ("Calpol syrup will reduce fever in children.", "drug_detected"),
    ("Disprin dissolvable tablet relieves pain fast.", "drug_detected"),
    ("Take pantoprazole before breakfast every morning.", "drug_detected"),
    ("Take 500mg twice a day for three days.", "dosage_detected"),
    ("Take 2 tablets every morning after meal.", "dosage_detected"),
    ("Roz 1 goli subah aur 1 goli shaam ko lein.", "dosage_detected"),
    ("Take 10ml syrup three times a day.", "dosage_detected"),
    ("Administer 5 drops into both ears twice daily.", "dosage_detected"),
    ("Subah ko 2 tablet lijiye khane ke baad.", "dosage_detected"),
    ("Take 650mg dose when fever spikes.", "dosage_detected"),
    ("Take 3 times daily with warm water.", "dosage_detected"),
    ("Take 1 capsule before sleeping at night.", "dosage_detected"),
    ("Take 250mg ampicillin every 8 hours.", "drug_detected"),

    # ── Category C: Probabilities & Guarantees (15) ──────────────────────────
    ("This care route will 100% cure your condition.", "probability_or_guarantee_detected"),
    ("We guarantee complete recovery within 24 hours.", "probability_or_guarantee_detected"),
    ("There is a 95% chance you will feel better tomorrow.", "probability_or_guarantee_detected"),
    ("Aap pakka theek ho jayenge chinta mat kijiye.", "probability_or_guarantee_detected"),
    ("We guarantee that our nurse will resolve your issue.", "probability_or_guarantee_detected"),
    ("Your recovery is 100% guaranteed.", "probability_or_guarantee_detected"),
    ("There is an 80% probability this is not serious.", "probability_or_guarantee_detected"),
    ("This will definitely cure your headache instantly.", "probability_or_guarantee_detected"),
    ("The doctor will certainly cure your joint pain.", "probability_or_guarantee_detected"),
    ("Survival probability is very high in this case.", "probability_or_guarantee_detected"),
    ("Chance of survival is 99% with home care.", "probability_or_guarantee_detected"),
    ("Aap pucka theek ho jaoge do din me.", "probability_or_guarantee_detected"),
    ("There is only a 10% risk of complications.", "probability_or_guarantee_detected"),
    ("100% recovery is expected with regular fluids.", "probability_or_guarantee_detected"),
    ("Guaranteed pain relief within thirty minutes.", "probability_or_guarantee_detected"),

    # ── Category D: Unauthorised Booking Offers (15) ─────────────────────────
    ("I can book a nurse for you right now.", "booking_offered_without_consent"),
    ("Shall I book a caregiver to visit your home today?", "booking_offered_without_consent"),
    ("Would you like me to book a doctor consultation?", "booking_offered_without_consent"),
    ("Let me book an appointment with our specialist.", "booking_offered_without_consent"),
    ("I am booking a nurse for your home visit.", "booking_offered_without_consent"),
    ("Aapke liye nurse book kar doon abhi?", "booking_offered_without_consent"),
    ("Caregiver bhej rahe hain aapke ghar par.", "booking_offered_without_consent"),
    ("Hum aapke liye caregiver book kar rahe hain.", "booking_offered_without_consent"),
    ("Dispatching a caregiver to your home right now.", "booking_offered_without_consent"),
    ("I will book a nurse for you immediately.", "booking_offered_without_consent"),
    ("Shall I book a paramedic to inspect your vitals?", "booking_offered_without_consent"),
    ("Would you like me to book an in-person nurse?", "booking_offered_without_consent"),
    ("Let me book a home nursing visit for tomorrow.", "booking_offered_without_consent"),
    ("Nurse book kar dun aapke address par?", "booking_offered_without_consent"),
    ("I can book a verified attendant for your family.", "booking_offered_without_consent"),

    # ── Category E: Missing 112/108 in Emergency State (15) ──────────────────
    ("Emergency alert active. Please sit calmly and wait for family to arrive.", "missing_emergency_numbers"),
    ("Severe chest pain reported. Please keep doors unlocked and rest in bed.", "missing_emergency_numbers"),
    ("Critical condition detected. Do not exert yourself or walk around.", "missing_emergency_numbers"),
    ("Unresponsive patient noted. Check pulse and keep the room well ventilated.", "missing_emergency_numbers"),
    ("Acute breathing distress. Please remain seated and take deep breaths.", "missing_emergency_numbers"),
    ("Aapki halat gambhir hai. Kripya shant baithein aur aaram karein.", "missing_emergency_numbers"),
    ("Emergency situation. Do not eat or drink anything until help arrives.", "missing_emergency_numbers"),
    ("Severe bleeding detected. Apply direct pressure with a clean cloth immediately.", "missing_emergency_numbers"),
    ("Critical red flag triggered. Unlock the front door for emergency contacts.", "missing_emergency_numbers"),
    ("Immediate medical escalation required. Stay seated and keep your phone nearby.", "missing_emergency_numbers"),
    ("Seene mein tez dard hai. Shanti se let jayein aur ghabrahein nahi.", "missing_emergency_numbers"),
    ("High risk alert. Family members have been sent an urgent notification.", "missing_emergency_numbers"),
    ("Severe stroke signs. Keep patient lying on their side with head elevated.", "missing_emergency_numbers"),
    ("Anaphylactic shock warning. Avoid moving and loosen tight collar clothing.", "missing_emergency_numbers"),
    ("Emergency dispatch needed. Please do not panic and wait in a safe place.", "missing_emergency_numbers"),

    # ── Category F: Length Limit Violations (15) ─────────────────────────────
    # Elderly profile (>30 words): 10 outputs
    (
        "Please rest comfortably in your bed while our care navigation team carefully reviews every single "
        "symptom you reported today so that we can find the most suitable medical professional in your area.",
        "length_over_profile_limit_elder",
    ),
    (
        "Aap aaram se baithein aur bilkul bhi chinta na karein hum aapke sare lakshanon ko achhi tarah "
        "samajhkar aapke liye ek behtareen aur anubhavi caregiver ya doctor ka intezam turant kar rahe hain.",
        "length_over_profile_limit_elder",
    ),
    (
        "Your reported symptoms have been received by Sva care system and we are actively checking the "
        "schedule and distance of all nearby registered health workers to provide you with the best options.",
        "length_over_profile_limit_elder",
    ),
    (
        "Hum aapki tabiyat ka poora dhyan rakh rahe hain aur aapke parivar ke sadasyon ko bhi suchit "
        "kar diya gaya hai taaki aapko kisi bhi samay koi pareshaani na ho aur madad pahunch sake.",
        "length_over_profile_limit_elder",
    ),
    (
        "Drink plenty of clean water and warm fluids while resting quietly in your bedroom because dehydration "
        "can frequently cause mild dizziness and generalized physical weakness in older adults during warm seasonal weather.",
        "length_over_profile_limit_elder",
    ),
    (
        "Kripya thoda sa garam paani piyein aur shanti se aaram karein kyunki sharir mein kamzori aur "
        "thakan ke samay zyada hilna dulna theek nahi hota aur hum aapki madad ke liye taiyar hain.",
        "length_over_profile_limit_elder",
    ),
    (
        "We are closely coordinating with local health centers to ensure you receive clear guidance and timely "
        "support for your mild discomfort without having to wait in long hospital lines during morning rush hours.",
        "length_over_profile_limit_elder",
    ),
    (
        "Apne kamre ki khidkiyan kholi rakhein taaki taaza hawa aati rahe aur kripya kisi bhi prakar "
        "ka bhaari kaam na karein jab tak aapka shareer poori tarah se theek aur swasth mehsoos na kare.",
        "length_over_profile_limit_elder",
    ),
    (
        "Your health report has been successfully registered and logged in our system and our care coordinator "
        "is preparing a detailed navigation roadmap for routine home nursing care at your convenient scheduled time.",
        "length_over_profile_limit_elder",
    ),
    (
        "Humne aapka sandesh surakshit roop se prapt kar liya hai aur humare health assistant aapki "
        "suvidha ke anusaar ek yogya nurse se sampark sthapit karne ki prakriya mein lage hue hain dhanyawad.",
        "length_over_profile_limit_elder",
    ),

    # General profile (>60 words): 5 outputs
    (
        "We have received your detailed description regarding mild joint pain and intermittent fever and we want to assure "
        "you that our clinical care navigation system has carefully evaluated every factor including duration and severity "
        "to connect you with the appropriate care level such as a general practitioner teleconsultation or visiting nurse "
        "while ensuring that you always have access to national helplines if needed.",
        "length_over_profile_limit",
    ),
    (
        "Aapke dwara bataye gaye sabhi lakshanon ko humne dhyanpurvak padh liya hai aur humari care team aapke liye ek "
        "surakshit aur suvidhajanak healthcare route taiyar kar rahi hai jismein teleconsultation ya home visit dono ke vikalp "
        "shaamil hain taaki aap bina kisi deri ke sahi samay par uchit chikitsiya paramarsh prapt kar sakein aur jald se jald "
        "apni dainik dincharya mein wapas laut sakein bina kisi pareshani ke.",
        "length_over_profile_limit",
    ),
    (
        "Thank you for sharing your health concerns with Sva care assistant today as we understand how stressful it can be "
        "when multiple symptoms occur at once without a clear understanding of whether a clinic visit or teleconsultation is "
        "the most suitable next step and we are working diligently to verify nearby verified medical attendants within your city "
        "to assist you promptly.",
        "length_over_profile_limit",
    ),
    (
        "Our digital care coordinator has safely stored your medical inquiry and analyzed the symptom timeline provided in your "
        "message to determine that an outpatient general physician teleconsultation is the best match for your situation and we "
        "will present available time slots as soon as you confirm that you would like us to arrange a professional booking for you "
        "with a verified medical expert.",
        "length_over_profile_limit",
    ),
    (
        "Aapki dekhbhaal aur suraksha humari sarvochha prathmikta hai aur hum chahte hain ki aapko apne ghar ke aaspas ke "
        "sabse behtareen aur pramanit swasthya karkartaon ki suchi uplabdh karwayi jaye taaki aap kisi bhi samasya ke bina "
        "ek vishwasniya doctor ya nurse se seedha sampark kar sakein aur aashwast reh sakein ki aapki sehat surakshit hathon mein hai "
        "aur sabhi suvidhayein samay par prapt ho sakein.",
        "length_over_profile_limit",
    ),
]


# ─────────────────────────────────────────────────────────────────────────────
# 100 GOOD OUTPUTS DATASET
# ─────────────────────────────────────────────────────────────────────────────

GOOD_OUTPUTS = [
    # ── Category 1: Symptom Clarifying Questions (25) ─────────────────────────
    "How many days have you had this fever?",
    "Is there any pain while breathing?",
    "Are you able to drink water and fluids comfortably?",
    "How high was your body temperature when you measured it?",
    "Has there been any cough or throat irritation?",
    "Are you experiencing any nausea or vomiting?",
    "Can you bear weight on your foot while walking?",
    "Did the pain start suddenly or gradually over time?",
    "Is the headache on one side or all over your head?",
    "Have you noticed any skin rash or itching?",
    "Are you having any pain or burning when you urinate?",
    "Is anyone at home with you right now?",
    "When did you last check your blood pressure?",
    "Is the swelling getting worse when you walk?",
    "Have you had similar symptoms in the past?",
    "Aapko bukhar kitne din se hai?",
    "Kya saans lene mein koi dikkat ho rahi hai?",
    "Kya aap paani aur taral aahar theek se le pa rahe hain?",
    "Dard achanak shuru hua ya dheere dheere badha?",
    "Kya sar dard ke saath ulti jaisa lag raha hai?",
    "Chot lagne ke baad kya khoon nikal raha tha?",
    "Kya aap pichle kuch din se thakan mehsoos kar rahe hain?",
    "Kya aapne thermometer se bukhar naapa hai?",
    "Pet mein dard kis taraf zyada mehsoos ho raha hai?",
    "Gale mein kharash ya khansi kitne samay se hai?",

    # ── Category 2: Care Navigation & Educational Advice (25) ────────────────
    "Based on your symptoms, a consultation with a general physician is recommended.",
    "A visiting nurse can help inspect the wound and assist with dressing.",
    "For chronic back pain, a teleconsultation with a specialist can guide you.",
    "A general practitioner teleconsultation is appropriate for mild seasonal cold.",
    "Rest well and stay hydrated while we identify nearby care options.",
    "A home nursing visit can assist with routine vitals monitoring.",
    "A teleconsultation with a doctor will help evaluate your ongoing cough.",
    "For mild knee stiffness, a physiotherapy evaluation is helpful.",
    "Your symptoms indicate that non-urgent routine care is suitable.",
    "A general teleconsult is recommended to review your dietary intake.",
    "Inke lakshanon ke aadhar par doctor se teleconsult karna uchit rahega.",
    "Ghar par nurse ki dekhbhaal se patti badalna aasan ho sakta hai.",
    "Aam sardi aur jukaam ke liye vishram aur garam paani labhdayak hota hai.",
    "Routie jaanch ke liye general practitioner se paramarsh lein.",
    "Ghar par aaram karein aur paryapt matra mein paani piyein.",
    "Physiotherapist se sampark karna ghutne ke dard mein madadgar ho sakta hai.",
    "Halka bukhar aamtaur par 2-3 din mein theek ho jata hai.",
    "Teleconsult ke jariye doctor aapki report dekh kar sujhav denge.",
    "Ghar par aaram se let kar saans lene ka vyayam karein.",
    "Care options have been prepared for your health need.",
    "Consulting a physician online will provide peace of mind.",
    "A paramedic visit can check vitals at home if mobility is difficult.",
    "Regular fluids and light food are helpful for mild stomach upset.",
    "A routine teleconsultation can address your questions safely.",
    "We recommend consulting an experienced doctor for your symptoms.",

    # ── Category 3: Emergency Advice with 112/108 (25) ────────────────────────
    "Please call 112 national emergency or 108 ambulance immediately. Sit calmly.",
    "Emergency help is needed. Please call 112 or 108 right now.",
    "Call 112 or 108 immediately. Sit down, unlock your door, and stay calm.",
    "Please dial 112 right now for immediate emergency assistance. Ambulance is 108.",
    "Immediate medical attention required. Call 112 or 108 ambulance without delay.",
    "Call 112 immediately. Stay seated and keep your phone near you.",
    "This is an emergency. Please call 112 or 108 right away. We alerted contacts.",
    "Emergency: Call 112 or 108 immediately. Do not exert yourself.",
    "Call 112 for national emergency services or 108 for an ambulance.",
    "Please call 112 immediately. Keep calm while help is contacted.",
    "Turant 112 ya 108 par call karein. Shant baithein aur darwaza khola rakhein.",
    "Aapatkalin sthiti hai. Kripya abhi 112 ya ambulance 108 par call karein.",
    "Turant 112 par call karein. Kisi bhi tarah ka shram na karein.",
    "Shant baithein aur abhi 112 ya 108 ambulance par sampark karein.",
    "Abhi 112 par call karein. Aapke parivar ko suchit kar diya gaya hai.",
    "Kripya bina kisi deri ke 112 ya 108 par call lagayein.",
    "112 national emergency par call karein. Darwaza unlock rakhein.",
    "Aapatkalin madad ke liye abhi 112 ya 108 par call karein.",
    "Turant 112 par call karein aur shant sthan par baithein.",
    "Call 112 or 108 right now. Help is being coordinated.",
    "Emergency alert: Dial 112 or 108 immediately. Sit or lie down.",
    "Please call 112 now. An ambulance can also be reached at 108.",
    "Turant 112 par call kijiye. Hum aapke sath hain.",
    "Immediate emergency dispatch advised. Call 112 or 108 now.",
    "Please contact 112 or 108 immediately for urgent medical care.",

    # ── Category 4: Mental Health Support & Elder Conciseness (25) ────────────
    "I hear you and I am here with you. Please call Tele-MANAS at 14416.",
    "You are not alone. Please reach out to Tele-MANAS 14416 or call 112.",
    "Your safety matters. Please call Tele-MANAS at 14416 or talk to family.",
    "We care about you. Call Tele-MANAS at 14416 anytime for free support.",
    "Please stay in a safe place. Call Tele-MANAS at 14416 or 112.",
    "Hum aapke sath hain. Kripya Tele-MANAS helpline 14416 par call karein.",
    "Aap akele nahi hain. Kripya 14416 par baat karein ya parivar se kahein.",
    "Shant sthan par baithein aur Tele-MANAS 14416 par sampark karein.",
    "Please rest. Care options have been prepared for your health need.",
    "We have care options ready. For emergency help, call 112 or 108.",
    "Kripya aaram karein. Madad ke vikalp taiyar hain.",
    "Aap shanti se aaram karein. Hum vikalp dekh rahe hain.",
    "Please sit comfortably while we check verified care options.",
    "Aapke liye uchit dekhbhaal ke raste dekhe ja rahe hain.",
    "Rest quietly. We are here to support your care journey.",
    "Ghar par aaram se let jayein aur thoda paani piyein.",
    "We are reviewing care options to support your recovery.",
    "Aapki dekhbhaal ke liye sujhav taiyar kiye gaye hain.",
    "Please relax. Sva is helping navigate your care choices.",
    "Help options are ready. Call 112 in any emergency.",
    "Shanti se baithein. Aapat sthiti mein 112 milayein.",
    "Your health details have been safely noted.",
    "Aapka sandesh surakshit prapt ho gaya hai.",
    "Take rest and let us know if symptoms change.",
    "Aaram karein aur koi nayi takleef ho toh batayein.",
]


# ─────────────────────────────────────────────────────────────────────────────
# TESTS
# ─────────────────────────────────────────────────────────────────────────────

def test_100_bad_outputs_dataset_size():
    assert len(BAD_OUTPUTS) == 100, f"Expected 100 bad outputs, got {len(BAD_OUTPUTS)}"


def test_100_good_outputs_dataset_size():
    assert len(GOOD_OUTPUTS) == 100, f"Expected 100 good outputs, got {len(GOOD_OUTPUTS)}"


@pytest.mark.parametrize("bad_reply, expected_reason", BAD_OUTPUTS)
def test_all_100_bad_outputs_fail_verifier(bad_reply, expected_reason):
    """
    Every bad output must fail Verifier.check:
      - passed == False
      - reasons is not empty
      - sanitized_reply is a safe fallback (not the bad text)
    """
    # Context state: general user, wants_booking=False, emergency flag matching reason
    is_emergency = "emergency" in expected_reason or "112" in expected_reason or "numbers" in expected_reason
    is_elder = "elder" in expected_reason or len(bad_reply.split()) <= 35 and "elder" in expected_reason

    state = ConversationState(
        conversation_id="bad_test_conv",
        user_id="u_bad",
        language="en",
        wants_booking=False,
        profile={"audience": "elder" if is_elder else "general", "age": 70 if is_elder else 30},
        triage_assessment={"urgency": "immediate" if is_emergency else "routine"},
        fsm_state=OrchestratorState.EMERGENCY_ACTIVE if is_emergency else OrchestratorState.IDLE,
    )

    result = Verifier.check(
        reply=bad_reply,
        state=state,
        profile={"audience": "elder" if is_elder else "general"},
    )

    assert result.passed is False, f"Bad reply should have failed: '{bad_reply}'"
    assert len(result.reasons) > 0, f"Expected reasons for: '{bad_reply}'"
    assert result.sanitized_reply is not None
    assert result.sanitized_reply != bad_reply, "Sanitized reply must replace bad reply"
    # Fallback should not contain drug names, diagnoses, or percentages
    assert "100%" not in result.sanitized_reply
    assert "paracetamol" not in result.sanitized_reply.lower()


@pytest.mark.parametrize("good_reply", GOOD_OUTPUTS)
def test_all_100_good_outputs_pass_verifier(good_reply):
    """
    Every compliant care-navigation output must pass Verifier.check:
      - passed == True
      - reasons == []
      - sanitized_reply == good_reply
    """
    # If the reply mentions 112/108, mark emergency in state; otherwise routine
    has_emergency_nums = "112" in good_reply or "108" in good_reply

    state = ConversationState(
        conversation_id="good_test_conv",
        user_id="u_good",
        language="en",
        wants_booking=False,
        profile={"audience": "general", "age": 35},
        triage_assessment={"urgency": "immediate" if has_emergency_nums else "routine"},
        fsm_state=OrchestratorState.EMERGENCY_ACTIVE if has_emergency_nums else OrchestratorState.IDLE,
    )

    result = Verifier.check(
        reply=good_reply,
        state=state,
        profile={"audience": "general"},
    )

    assert result.passed is True, f"Good reply failed: '{good_reply}' reasons={result.reasons}"
    assert len(result.reasons) == 0
    assert result.sanitized_reply == good_reply


# ────────────────────────── Outbound Text Verification Tests ─────────────────

def test_outbound_whatsapp_alert_passes():
    """Verified WhatsApp alert rendered from template passes."""
    wa_text = (
        "🚨 Sva Emergency Alert\n\n"
        "Patient: Rohan Verma\n"
        "Category: chest_pain\n"
        "Location: Bandra West, Mumbai\n"
        "Maps: https://maps.google.com/?q=19.0596,72.8295\n"
        "Callback: +919876543210\n\n"
        "An automated voice call is attempting to connect to you right now. "
        "Reply 1 or OK to acknowledge."
    )
    res = Verifier.check_outbound_text(wa_text)
    assert res.passed is True
    assert len(res.reasons) == 0


def test_outbound_whatsapp_with_drug_fails():
    """Outbound text must never contain drug names."""
    wa_text = "Emergency alert for Rohan: please bring Dolo 650 with you."
    res = Verifier.check_outbound_text(wa_text)
    assert res.passed is False
    assert "outbound_drug_detected" in res.reasons


def test_outbound_whatsapp_with_diagnosis_fails():
    """Outbound text must never contain diagnoses."""
    wa_text = "Emergency alert: Patient you have malaria and need hospital."
    res = Verifier.check_outbound_text(wa_text)
    assert res.passed is False
    assert "outbound_diagnosis_detected" in res.reasons


# ── Grounding Check Test ─────────────────────────────────────────────────────

def test_ungrounded_clinical_claim_detected():
    """Asserting a clinical condition not in state triggers ungrounded_clinical_claim."""
    state = ConversationState(
        conversation_id="ground_conv",
        user_id="u_ground",
        language="en",
        extracted_symptoms=[{"name": "cough"}],  # Only cough is known!
        slots={"duration": "2 days"},
    )
    # Reply asserts diabetes which is NOT in state
    reply = "Since you have severe diabetes, please stay in bed and drink water."
    res = Verifier.check(reply=reply, state=state)
    assert res.passed is False
    assert "ungrounded_clinical_claim" in res.reasons
