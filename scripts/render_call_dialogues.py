#!/usr/bin/env python3
"""
scripts/render_call_dialogues.py
================================
Renders all outbound emergency call templates with sample data, calculates
word counts, validates <20 second speech limits, formats TTS-friendly text
(including SSML), prints speech acknowledgment keywords, and documents the
Sarvam Bulbul TTS option for Twilio Media Streams.

Usage:
    python scripts/render_call_dialogues.py
"""

import sys
import os
import re
from pathlib import Path

# Ensure UTF-8 output encoding on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from jinja2 import Environment, FileSystemLoader, select_autoescape

# Locate knowledge/templates directory
REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_DIRS = [
    REPO_ROOT / "backend" / "app" / "knowledge" / "templates",
    REPO_ROOT / "knowledge" / "templates",
]

template_dir = next((d for d in TEMPLATE_DIRS if d.is_dir()), None)
if not template_dir:
    print(f"Error: Could not locate templates directory in {TEMPLATE_DIRS}", file=sys.stderr)
    sys.exit(1)

jinja_env = Environment(
    loader=FileSystemLoader(str(template_dir)),
    autoescape=select_autoescape(["html", "xml", "j2"]),
)

# -----------------------------------------------------------------------------
# Official Speech Acknowledgment Keywords (A8 Specification)
# -----------------------------------------------------------------------------
SPEECH_ACK_KEYWORDS = [
    "haan",
    "ha",
    "ji",
    "ok",
    "theek hai",
    "aa raha hoon",
    "yes",
    "coming",
]


def estimate_duration_seconds(text: str, language: str = "en") -> float:
    """
    Estimates TTS duration in seconds based on typical conversational speech rates:
    - English: ~140 words per minute (~2.33 words/sec)
    - Hindi: ~130 words per minute (~2.16 words/sec)
    """
    words = len(text.strip().split())
    wpm = 130.0 if language == "hi" else 140.0
    duration = (words / wpm) * 60.0
    return round(duration, 1)


def generate_ssml(text: str, language: str = "en-IN") -> str:
    """
    Wraps dialogue in TTS-friendly SSML with slight prosody pacing
    and natural breath breaks between instructions.
    """
    # Replace sentence endings with slight breaks
    ssml_body = re.sub(r"([।\.\?])\s+", r"\1<break time=\"300ms\"/> ", text)
    return (
        f'<speak version="1.0" xml:lang="{language}">'
        f'<prosody rate="95%">{ssml_body}</prosody>'
        f"</speak>"
    )


# -----------------------------------------------------------------------------
# Sample Scenarios
# -----------------------------------------------------------------------------
SCENARIOS = [
    {
        "id": "EMERGENCY_EN_STANDARD",
        "title": "Emergency Call — English (Standard Acute Emergency)",
        "template": "call_emergency_en.j2",
        "lang": "en",
        "data": {
            "name": "Daadi Devi",
            "category": "severe chest pain",
            "area": "CR Park, South Delhi",
            "is_mental_health": False,
        },
    },
    {
        "id": "EMERGENCY_EN_MENTAL_HEALTH",
        "title": "Emergency Call — English (Mental Health Minimal Wording Variant)",
        "template": "call_emergency_en.j2",
        "lang": "en",
        "data": {
            "name": "Aarav Sharma",
            "category": "mental_health",
            "area": "Koramangala, Bengaluru",
            "is_mental_health": True,
        },
    },
    {
        "id": "EMERGENCY_HI_STANDARD",
        "title": "Emergency Call — Hindi (Standard Acute Emergency)",
        "template": "call_emergency_hi.j2",
        "lang": "hi",
        "data": {
            "name": "दादी देवी",
            "category": "सीने में तेज दर्द",
            "area": "चित्तरंजन पार्क, नई दिल्ली",
            "is_mental_health": False,
        },
    },
    {
        "id": "EMERGENCY_HI_MENTAL_HEALTH",
        "title": "Emergency Call — Hindi (Mental Health Minimal Wording Variant)",
        "template": "call_emergency_hi.j2",
        "lang": "hi",
        "data": {
            "name": "आरव शर्मा",
            "category": "mental_health",
            "area": "कोरामंगला, बेंगलुरु",
            "is_mental_health": True,
        },
    },
    {
        "id": "ACK_EN",
        "title": "Spoken Acknowledgment — English",
        "template": "call_ack_en.j2",
        "lang": "en",
        "data": {
            "name": "Daadi Devi",
        },
    },
    {
        "id": "ACK_HI",
        "title": "Spoken Acknowledgment — Hindi",
        "template": "call_ack_hi.j2",
        "lang": "hi",
        "data": {
            "name": "दादी देवी",
        },
    },
    {
        "id": "FALLBACK_EN",
        "title": "Speech Fallback Re-Prompt — English",
        "template": "call_fallback_en.j2",
        "lang": "en",
        "data": {
            "name": "Daadi Devi",
        },
    },
    {
        "id": "FALLBACK_HI",
        "title": "Speech Fallback Re-Prompt — Hindi",
        "template": "call_fallback_hi.j2",
        "lang": "hi",
        "data": {
            "name": "दादी देवी",
        },
    },
]


def render_all_dialogues():
    print("=" * 80)
    print("SVA.AI — OUTBOUND EMERGENCY CALL DIALOGUE RENDERER (PROMPT A8)")
    print(f"Templates loaded from: {template_dir}")
    print("=" * 80)

    for item in SCENARIOS:
        tmpl = jinja_env.get_template(item["template"])
        rendered_text = tmpl.render(**item["data"]).strip()
        word_count = len(rendered_text.split())
        char_count = len(rendered_text)
        duration_est = estimate_duration_seconds(rendered_text, item["lang"])
        under_20s = duration_est < 20.0

        status_flag = "✅ <20s PASS" if under_20s else "❌ >20s FAIL"

        print(f"\n--- [{item['id']}] {item['title']} ---")
        print(f"Template File : {item['template']}")
        print(f"Words: {word_count} | Chars: {char_count} | Estimated Duration: {duration_est}s ({status_flag})")
        print("\n[Spoken Plaintext]:")
        print(f'"{rendered_text}"')
        print("\n[SSML Output]:")
        print(generate_ssml(rendered_text, "hi-IN" if item["lang"] == "hi" else "en-IN"))
        print("-" * 80)


def print_speech_keyword_guide():
    print("\n" + "=" * 80)
    print("SPEECH-KEYWORD LIST FOR ACKNOWLEDGMENT (TWILIO <Gather input=\"speech dtmf\">)")
    print("=" * 80)
    print("Official Keywords:")
    for kw in SPEECH_ACK_KEYWORDS:
        print(f"  - '{kw}'")

    print("\nKeyword Matching Demonstration:")
    test_phrases = [
        ("Haan main aa raha hoon", True),
        ("Ji bilkul, check kar raha hoon", True),
        ("OK, on my way", True),
        ("Theek hai, main dekh raha hoon", True),
        ("Yes, I'm coming right now", True),
        ("Kaun bol raha hai? Nahi pata", False),
        ("Wrong number sorry", False),
    ]
    for phrase, expected in test_phrases:
        clean = phrase.lower()
        matched = any(re.search(rf"\b{re.escape(k)}\b", clean) for k in SPEECH_ACK_KEYWORDS)
        mark = "MATCH (Ack)" if matched else "NO MATCH (Fallback/Reprompt)"
        print(f"  \"{phrase}\" -> {mark}")


def print_sarvam_bulbul_documentation():
    print("\n" + "=" * 80)
    print("STRETCH PATH: SARVAM BULBUL TTS VIA TWILIO MEDIA STREAMS")
    print("=" * 80)
    doc = """
1. OVERVIEW:
   Standard Twilio <Say> uses AWS Polly voices (Aditi / Raveena), which sound robotic 
   in emotional or urgency contexts.
   Sarvam AI's 'Bulbul' model (e.g. bulbul:v1 or bulbul:v2) provides state-of-the-art
   emotional prosody, natural Indian English accents, and native Hindi intonation.
   Recommended voice: 'meera' (calm, authoritative female voice ideal for clinical triage).

2. TWILIO MEDIA STREAMS ARCHITECTURE:
   
   [Patient Incident] -> [EmergencyService]
                               |
                               v
                     [Twilio Call Started]
                               |
                     TwiML: <Connect>
                              <Stream url="wss://sva-ai.onrender.com/media-stream/{incident_id}" />
                            </Connect>
                               |
                               v (WebSocket PCM μ-law)
                     [FastAPI WebSocket Endpoint]
                               |
           +-------------------+-------------------+
           |                                       |
           v                                       v
     [Inbound Audio: Contact]            [Outbound TTS: Sarvam Bulbul]
     - 8kHz 8-bit μ-law chunks           - POST https://api.sarvam.ai/text-to-speech
     - Deepgram/Whisper STT (Real-time)  - Output: 8kHz μ-law audio
     - Keyword detection for Ack         - Streamed as Twilio 'media' events

3. TWILIO MEDIA STREAMS PROTOCOL:
   Twilio sends JSON frames:
   {
     "event": "media",
     "sequenceNumber": "123",
     "media": {
       "track": "outbound",
       "chunk": "1",
       "timestamp": "400",
       "payload": "<base64_encoded_mulaw_audio>"
     },
     "streamSid": "MZ..."
   }

4. AUDIO FORMAT CONVERSION:
   Sarvam Bulbul can return 8kHz/16kHz WAV or PCM.
   To convert Linear PCM (16-bit 8kHz) to Twilio G.711 μ-law:
   
       import audioop
       mulaw_data = audioop.lin2ulaw(pcm_data, 2)
       payload = base64.b64encode(mulaw_data).decode("ascii")

5. LATENCY & TIMING ADVANTAGES:
   - Chunked streaming synthesis starts audio playback in <220ms.
   - Dynamic barge-in: When Twilio detects incoming speech, the server immediately sends
     a 'clear' event to stop audio playback and process the caregiver's response.
    """
    print(doc.strip())
    print("=" * 80)


if __name__ == "__main__":
    render_all_dialogues()
    print_speech_keyword_guide()
    print_sarvam_bulbul_documentation()
