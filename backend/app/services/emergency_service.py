import os
import re
import uuid
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.integrations.telephony.base import TelephonyProvider
from app.integrations.messaging.base import MessagingProvider
from app.integrations.push.base import PushProvider

logger = logging.getLogger(__name__)

# Masking helper for logs & audit
def mask_phone(phone: Optional[str]) -> str:
    if not phone:
        return "******"
    cleaned = re.sub(r"\s+", "", str(phone))
    if len(cleaned) <= 4:
        return "****"
    return f"{cleaned[:3]}******{cleaned[-2:]}"


# Setup Jinja2 environment for clinical & emergency templates
TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "knowledge" / "templates"
jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "xml", "j2"]),
)


class EmergencyService:
    """
    Deterministic Emergency Engine for sva.ai.
    CRITICAL INVARIANTS:
    1. Zero LLM calls in this service or any emergency path.
    2. Server NEVER calls 112 or 108 directly.
    3. Phone numbers are always masked in logs.
    4. Call ladder state machine is persisted in call_attempts and outbox.
    5. Time-based steps are advanced deterministically via advance_incident() / tick.
    """

    def __init__(
        self,
        telephony_provider: TelephonyProvider,
        messaging_provider: MessagingProvider,
        push_provider: PushProvider,
        supabase_client=None,
        ops_phone: Optional[str] = None,
        public_base_url: Optional[str] = None,
    ):
        self.telephony = telephony_provider
        self.messaging = messaging_provider
        self.push = push_provider
        self.supabase = supabase_client
        self.ops_phone = ops_phone or os.environ.get("OPS_ALERT_PHONE", "+919999999999")
        self.public_base_url = (public_base_url or os.environ.get("PUBLIC_BASE_URL", "http://localhost:8000")).rstrip("/")

        # In-memory storage fallback if supabase_client is not provided
        self._incidents: Dict[str, Dict[str, Any]] = {}
        self._call_attempts: List[Dict[str, Any]] = []
        self._outbox: List[Dict[str, Any]] = []
        self._audit_logs: List[Dict[str, Any]] = []
        self._contacts: Dict[str, List[Dict[str, Any]]] = {}  # user_id -> contacts

    def _render_template(self, template_name: str, **kwargs) -> str:
        try:
            tmpl = jinja_env.get_template(template_name)
            rendered = tmpl.render(**kwargs).strip()
            from app.agents.verifier import Verifier
            v_check = Verifier.check_outbound_text(rendered)
            if not v_check.passed:
                logger.error("Rendered template %s failed Verifier check reasons=%s", template_name, v_check.reasons)
            return rendered
        except Exception as e:
            logger.error("Template rendering error for %s: %s", template_name, e)
            # Safe deterministic fallback
            return f"🚨 EMERGENCY: {kwargs.get('name', 'Patient')} needs urgent help ({kwargs.get('category', 'medical')}). Reply 1 to acknowledge."

    async def _audit(self, actor_id: Optional[str], event: str, payload: Dict[str, Any], incident_id: Optional[str] = None) -> None:
        row = {
            "id": str(uuid.uuid4()),
            "actor_id": actor_id,
            "actor": "system",
            "event": event,
            "incident_id": incident_id,
            "payload": payload,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if self.supabase:
            try:
                self.supabase.table("audit_log").insert(row).execute()
                return
            except Exception as e:
                logger.warning("Failed writing audit_log to DB: %s", e)
        self._audit_logs.append(row)

    async def _get_incident_row(self, incident_id: str) -> Optional[Dict[str, Any]]:
        if self.supabase:
            try:
                res = self.supabase.table("incidents").select("*").eq("id", incident_id).execute()
                if res.data and len(res.data) > 0:
                    return res.data[0]
            except Exception as e:
                logger.error("Failed fetching incident %s from DB: %s", incident_id, e)
        return self._incidents.get(incident_id)

    async def _update_incident_row(self, incident_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        if self.supabase:
            try:
                res = self.supabase.table("incidents").update(updates).eq("id", incident_id).execute()
                if res.data and len(res.data) > 0:
                    return res.data[0]
            except Exception as e:
                logger.error("Failed updating incident %s in DB: %s", incident_id, e)
        if incident_id in self._incidents:
            self._incidents[incident_id].update(updates)
            return self._incidents[incident_id]
        return None

    async def _get_verified_contacts(self, user_id: str) -> List[Dict[str, Any]]:
        if self.supabase:
            try:
                res = (
                    self.supabase.table("emergency_contacts")
                    .select("*")
                    .eq("user_id", user_id)
                    .eq("verified", True)
                    .order("priority", desc=False)
                    .execute()
                )
                if res.data:
                    return res.data
            except Exception as e:
                logger.error("Error fetching emergency contacts for user %s: %s", user_id, e)
        contacts = self._contacts.get(user_id, [])
        # Only return VERIFIED contacts
        verified = [c for c in contacts if c.get("verified") is True]
        verified.sort(key=lambda x: x.get("priority", 999))
        return verified

    async def _get_profile(self, user_id: str) -> Dict[str, Any]:
        if self.supabase:
            try:
                res = self.supabase.table("profiles").select("*").eq("id", user_id).execute()
                if res.data and len(res.data) > 0:
                    return res.data[0]
            except Exception:
                pass
        return {"name": "Patient", "phone": "+919876543210", "language": "en"}

    async def start_incident(
        self,
        user_id: str,
        category: str,
        severity: str,
        location: Dict[str, Any],
        source: str = "app",
    ) -> Dict[str, Any]:
        """
        Starts an emergency incident:
        1. Persists incident and audit log.
        2. Determines if suspect (15s cancel window) or explicit/emergency (immediate).
        3. Enqueues outbox messages (push to family, WhatsApp to verified contacts).
        4. Initiates call ladder for Priority 1 contact.
        """
        incident_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        sev_lower = severity.lower()
        is_suspect = sev_lower == "suspect"

        # 15s cancel window for SUSPECT incidents
        wait_seconds = 15 if is_suspect else 0
        dispatch_at = now + timedelta(seconds=wait_seconds)

        profile = await self._get_profile(user_id)
        patient_name = profile.get("name") or "Patient"
        callback_number = profile.get("phone") or "+919876543210"
        patient_lang = profile.get("language") or "en"

        maps_link = (
            f"https://maps.google.com/?q={location['latitude']},{location['longitude']}"
            if "latitude" in location and "longitude" in location
            else location.get("address", "Location shared in app")
        )

        incident_row = {
            "id": incident_id,
            "user_id": user_id,
            "type": "medical_emergency",
            "category": category,
            "severity": severity,
            "status": "reported",
            "location": location,
            "source": source,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
            "acknowledged_by": None,
            "resolved_at": None,
            "is_suspect": is_suspect,
            "dispatch_at": dispatch_at.isoformat(),
            "current_round": 1,
            "escalated_ops": False,
        }

        if self.supabase:
            try:
                self.supabase.table("incidents").insert(incident_row).execute()
            except Exception as e:
                logger.error("DB error creating incident: %s", e)
        self._incidents[incident_id] = incident_row

        await self._audit(
            actor_id=user_id,
            event="incident_started",
            payload={"category": category, "severity": severity, "is_suspect": is_suspect},
            incident_id=incident_id,
        )

        logger.info(
            "Emergency incident %s started for user %s (severity=%s, phone=%s)",
            incident_id,
            user_id,
            severity,
            mask_phone(callback_number),
        )

        # Enqueue Push notification to linked family
        push_idemp = f"inc_{incident_id}_push_{user_id}"
        push_item = {
            "id": str(uuid.uuid4()),
            "incident_id": incident_id,
            "user_id": user_id,
            "channel": "push",
            "recipient": profile.get("push_token") or f"token_{user_id}",
            "to_masked": "push_token",
            "content": f"🚨 Emergency alert for {patient_name} ({category})",
            "idempotency_key": push_idemp,
            "status": "queued",
            "attempts": 0,
            "next_attempt_at": dispatch_at.isoformat(),
            "created_at": now.isoformat(),
        }
        await self._enqueue_outbox(push_item)

        # Fetch verified emergency contacts
        verified_contacts = await self._get_verified_contacts(user_id)

        # Render appropriate WhatsApp template
        is_mental_health = category.lower() in ("mental_health", "self_harm", "crisis")
        for contact in verified_contacts:
            contact_id = contact.get("id", str(uuid.uuid4()))
            contact_phone = contact.get("phone", "")
            contact_lang = contact.get("language") or patient_lang

            if is_mental_health:
                template_name = "emergency_alert_mental_health.j2"
            elif contact_lang == "hi":
                template_name = "emergency_alert_hi.j2"
            else:
                template_name = "emergency_alert_en.j2"

            wa_body = self._render_template(
                template_name,
                name=patient_name,
                category=category,
                maps_link=maps_link,
                callback_number=callback_number,
                area=location.get("address", "Patient area"),
            )

            wa_idemp = f"inc_{incident_id}_wa_{contact_id}"
            wa_item = {
                "id": str(uuid.uuid4()),
                "incident_id": incident_id,
                "user_id": user_id,
                "channel": "whatsapp",
                "recipient": contact_phone,
                "to_masked": mask_phone(contact_phone),
                "template_id": template_name,
                "content": wa_body,
                "idempotency_key": wa_idemp,
                "status": "queued",
                "attempts": 0,
                "next_attempt_at": dispatch_at.isoformat(),
                "created_at": now.isoformat(),
            }
            await self._enqueue_outbox(wa_item)

        # Enqueue first call attempt for priority 1 contact
        if verified_contacts and not is_suspect:
            p1_contact = verified_contacts[0]
            await self._schedule_call_attempt(incident_id, p1_contact, round_num=1, scheduled_at=now)
        elif verified_contacts and is_suspect:
            # For suspect incidents, call attempt is scheduled for after the 15s window
            p1_contact = verified_contacts[0]
            await self._schedule_call_attempt(incident_id, p1_contact, round_num=1, scheduled_at=dispatch_at)

        # Advance incident immediately if not suspect
        if not is_suspect:
            await self.advance_incident(incident_id)

        return incident_row

    async def _enqueue_outbox(self, item: Dict[str, Any]) -> None:
        # Check idempotency key first
        idemp = item.get("idempotency_key")
        if idemp:
            if self.supabase:
                try:
                    exists = self.supabase.table("outbox").select("id").eq("idempotency_key", idemp).execute()
                    if exists.data and len(exists.data) > 0:
                        return
                except Exception:
                    pass
            for existing in self._outbox:
                if existing.get("idempotency_key") == idemp:
                    return

        if self.supabase:
            try:
                self.supabase.table("outbox").insert(item).execute()
                return
            except Exception as e:
                logger.warning("DB outbox insert error: %s", e)
        self._outbox.append(item)

    async def _schedule_call_attempt(
        self,
        incident_id: str,
        contact: Dict[str, Any],
        round_num: int,
        scheduled_at: datetime,
    ) -> Dict[str, Any]:
        contact_id = contact.get("id")
        attempt_id = str(uuid.uuid4())
        attempt = {
            "id": attempt_id,
            "incident_id": incident_id,
            "contact_id": contact_id,
            "user_id": contact.get("user_id"),
            "contact_phone": contact.get("phone"),
            "contact_name": contact.get("name"),
            "contact_language": contact.get("language", "en"),
            "round": round_num,
            "outcome": "queued",
            "provider_sid": None,
            "scheduled_at": scheduled_at.isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if self.supabase:
            try:
                self.supabase.table("call_attempts").insert(attempt).execute()
            except Exception as e:
                logger.warning("DB call_attempts insert error: %s", e)
        self._call_attempts.append(attempt)
        return attempt

    async def advance_incident(self, incident_id: str) -> Dict[str, Any]:
        """
        Advances the incident state machine:
        1. Checks if incident is still active (not acknowledged, resolved, or false_alarm).
        2. Handles SUSPECT window (15s wait).
        3. Dispatches ready outbox messages.
        4. Steps through call ladder:
           - Ring 25s -> next contact
           - Round 2 after 90s
           - Escalate to ops after 2 min (120s)
           - Repeat "are you safe" checkins every 5 min
        """
        now = datetime.now(timezone.utc)
        incident = await self._get_incident_row(incident_id)
        if not incident:
            return {"status": "not_found"}

        status = incident.get("status")
        if status in ("acknowledged", "resolved", "false_alarm"):
            logger.info("Incident %s is in terminal/ack state: %s. No ladder advance.", incident_id, status)
            return incident

        created_at = datetime.fromisoformat(incident["created_at"].replace("Z", "+00:00"))
        dispatch_at = datetime.fromisoformat(incident.get("dispatch_at", created_at.isoformat()).replace("Z", "+00:00"))

        # If suspect and within 15s window, do not dispatch or call yet
        if incident.get("is_suspect") and now < dispatch_at:
            logger.info("Incident %s is SUSPECT; waiting for 15s cancel window", incident_id)
            return incident

        # Process outbox for this incident
        await self._process_incident_outbox(incident_id, now)

        # Process call ladder
        contacts = await self._get_verified_contacts(incident["user_id"])
        if not contacts:
            logger.warning("No verified contacts found for incident %s", incident_id)
            return incident

        # Check call attempts for this incident
        attempts = [a for a in self._call_attempts if a.get("incident_id") == incident_id]
        if self.supabase:
            try:
                res = self.supabase.table("call_attempts").select("*").eq("incident_id", incident_id).execute()
                if res.data:
                    attempts = res.data
            except Exception:
                pass

        elapsed_seconds = (now - created_at).total_seconds()

        # Check if already acknowledged in any call attempt
        if any(a.get("outcome") == "completed" and a.get("dtmf") in ("1", "yes") for a in attempts):
            await self.acknowledge_incident(incident_id, acknowledged_by="call_response", source="phone_digit_1")
            return incident

        # Check latest attempt
        if attempts:
            latest_attempt = attempts[-1]
            att_outcome = latest_attempt.get("outcome", "queued")
            att_created = datetime.fromisoformat(latest_attempt["created_at"].replace("Z", "+00:00"))
            att_age = (now - att_created).total_seconds()

            if att_outcome == "queued":
                await self._dispatch_call_attempt(latest_attempt)

            elif att_outcome in ("ringing", "in-progress") and att_age >= 25.0:
                # 25 seconds ring timeout -> mark no-answer and advance to next contact
                logger.info("Call attempt %s timed out after 25s ring without answer", latest_attempt.get("id"))
                latest_attempt["outcome"] = "no-answer"
                self._update_attempt(latest_attempt)
                await self._advance_to_next_contact(incident_id, contacts, attempts, round_num=incident.get("current_round", 1))

            elif att_outcome in ("no-answer", "busy", "failed", "machine"):
                # Move to next contact
                await self._advance_to_next_contact(incident_id, contacts, attempts, round_num=incident.get("current_round", 1))

        # Check Round 2 after 90 seconds
        if elapsed_seconds >= 90.0 and incident.get("current_round", 1) == 1:
            logger.info("Incident %s reached 90s without ack. Escalating to Round 2.", incident_id)
            incident["current_round"] = 2
            await self._update_incident_row(incident_id, {"current_round": 2})
            await self._schedule_call_attempt(incident_id, contacts[0], round_num=2, scheduled_at=now)

        # Escalate to ops number after 2 minutes (120s)
        if elapsed_seconds >= 120.0 and not incident.get("escalated_ops"):
            logger.warning("Incident %s UNACKNOWLEDGED after 2 minutes! Escalating to OPS (%s)", incident_id, mask_phone(self.ops_phone))
            incident["escalated_ops"] = True
            await self._update_incident_row(incident_id, {"escalated_ops": True, "status": "escalating"})
            await self._audit(
                actor_id=incident.get("user_id"),
                event="ops_escalation",
                payload={"elapsed_seconds": elapsed_seconds, "ops_phone": mask_phone(self.ops_phone)},
                incident_id=incident_id,
            )
            # Enqueue ops SMS/WhatsApp
            ops_idemp = f"inc_{incident_id}_ops_alert"
            ops_item = {
                "id": str(uuid.uuid4()),
                "incident_id": incident_id,
                "channel": "whatsapp",
                "recipient": self.ops_phone,
                "to_masked": mask_phone(self.ops_phone),
                "content": f"🚨 SVA.AI OPS ESCALATION: Incident {incident_id} unacknowledged after 2 minutes. Immediate intervention required.",
                "idempotency_key": ops_idemp,
                "status": "queued",
                "attempts": 0,
                "next_attempt_at": now.isoformat(),
                "created_at": now.isoformat(),
            }
            await self._enqueue_outbox(ops_item)

        return incident

    async def _dispatch_call_attempt(self, attempt: Dict[str, Any]) -> None:
        to_phone = attempt.get("contact_phone")
        cid = attempt.get("contact_id")
        incident_id = attempt.get("incident_id")
        twiml_url = f"{self.public_base_url}/webhooks/twilio/voice/{incident_id}/{cid}"
        status_cb = f"{self.public_base_url}/webhooks/twilio/status"

        try:
            logger.info("Placing outbound emergency call to contact %s (masked: %s)", cid, mask_phone(to_phone))
            sid = await self.telephony.place_call(
                to=to_phone,
                twiml_url=twiml_url,
                status_cb=status_cb,
                machine_detection=True,
            )
            attempt["provider_sid"] = sid
            attempt["outcome"] = "ringing"
            attempt["started_at"] = datetime.now(timezone.utc).isoformat()
            self._update_attempt(attempt)
        except Exception as e:
            logger.error("Call placement failed for %s: %s", mask_phone(to_phone), e)
            attempt["outcome"] = "failed"
            self._update_attempt(attempt)

    async def _advance_to_next_contact(
        self,
        incident_id: str,
        contacts: List[Dict[str, Any]],
        attempts: List[Dict[str, Any]],
        round_num: int,
    ) -> None:
        """Finds next contact in priority order that hasn't been called in this round."""
        called_in_round = {
            a.get("contact_id")
            for a in attempts
            if a.get("round") == round_num and a.get("outcome") != "queued"
        }
        for contact in contacts:
            if contact.get("id") not in called_in_round:
                logger.info("Advancing call ladder to next contact: %s (Priority %s)", contact.get("id"), contact.get("priority"))
                new_att = await self._schedule_call_attempt(
                    incident_id=incident_id,
                    contact=contact,
                    round_num=round_num,
                    scheduled_at=datetime.now(timezone.utc),
                )
                await self._dispatch_call_attempt(new_att)
                return

    def _update_attempt(self, attempt: Dict[str, Any]) -> None:
        att_id = attempt.get("id")
        if self.supabase:
            try:
                self.supabase.table("call_attempts").update(attempt).eq("id", att_id).execute()
            except Exception:
                pass
        for i, a in enumerate(self._call_attempts):
            if a.get("id") == att_id:
                self._call_attempts[i] = attempt
                break

    async def _process_incident_outbox(self, incident_id: str, now: datetime) -> None:
        """Dispatches ready outbox notifications with error handling, backoff, and channel fallback."""
        items_to_process = [
            item for item in self._outbox
            if item.get("incident_id") == incident_id
            and item.get("status") in ("queued", "failed")
            and datetime.fromisoformat(item["next_attempt_at"].replace("Z", "+00:00")) <= now
            and item.get("attempts", 0) < 3
        ]

        for item in items_to_process:
            item["attempts"] = item.get("attempts", 0) + 1
            channel = item.get("channel")
            recipient = item.get("recipient")
            content = item.get("content")

            try:
                if channel == "whatsapp":
                    ref = await self.messaging.send_text(to=recipient, body=content)
                    item["provider_ref"] = ref
                    item["status"] = "delivered"
                    item["last_error"] = None
                elif channel == "push":
                    ref = await self.push.send(token=recipient, title="sva.ai Emergency Alert", body=content)
                    item["provider_ref"] = ref
                    item["status"] = "delivered"
                    item["last_error"] = None
            except Exception as e:
                logger.error("Outbox dispatch failure (%s to %s): %s", channel, item.get("to_masked"), e)
                item["status"] = "failed"
                item["last_error"] = str(e)
                # Exponential backoff (30s)
                item["next_attempt_at"] = (now + timedelta(seconds=30 * (2 ** (item["attempts"] - 1)))).isoformat()

                # Invariant: Provider outage fallback to next channel
                if channel == "whatsapp":
                    logger.warning("WhatsApp failed; triggering fallback push notification for %s", item.get("user_id"))
                    fallback_idemp = f"{item.get('idempotency_key')}_fallback_push"
                    fallback_item = {
                        "id": str(uuid.uuid4()),
                        "incident_id": incident_id,
                        "user_id": item.get("user_id"),
                        "channel": "push",
                        "recipient": f"token_{item.get('user_id')}",
                        "to_masked": "fallback_push",
                        "content": content,
                        "idempotency_key": fallback_idemp,
                        "status": "queued",
                        "attempts": 0,
                        "next_attempt_at": now.isoformat(),
                        "created_at": now.isoformat(),
                    }
                    await self._enqueue_outbox(fallback_item)

    async def acknowledge_incident(
        self,
        incident_id: str,
        acknowledged_by: str,
        source: str = "webhook",
    ) -> Dict[str, Any]:
        """Stops ladder and marks incident acknowledged."""
        now = datetime.now(timezone.utc)
        updates = {
            "status": "acknowledged",
            "acknowledged_by": acknowledged_by,
            "acknowledged_at": now.isoformat(),
        }
        res = await self._update_incident_row(incident_id, updates)
        await self._audit(
            actor_id=acknowledged_by,
            event="incident_acknowledged",
            payload={"source": source, "acknowledged_by": acknowledged_by},
            incident_id=incident_id,
        )
        logger.info("Incident %s acknowledged by %s (source: %s)", incident_id, acknowledged_by, source)
        return res or {"status": "acknowledged"}

    async def resolve_incident(self, incident_id: str, resolved_by: Optional[str] = None) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        updates = {
            "status": "resolved",
            "resolved_at": now.isoformat(),
        }
        res = await self._update_incident_row(incident_id, updates)
        await self._audit(
            actor_id=resolved_by,
            event="incident_resolved",
            payload={"resolved_by": resolved_by},
            incident_id=incident_id,
        )
        logger.info("Incident %s resolved by %s", incident_id, resolved_by)
        return res or {"status": "resolved"}

    async def false_alarm(self, incident_id: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        """User cancels an incident (e.g. within SUSPECT 15s window or button tap)."""
        now = datetime.now(timezone.utc)
        updates = {
            "status": "false_alarm",
            "resolved_at": now.isoformat(),
        }
        res = await self._update_incident_row(incident_id, updates)

        # Cancel any queued outbox messages so contacts are not notified
        for item in self._outbox:
            if item.get("incident_id") == incident_id and item.get("status") == "queued":
                item["status"] = "cancelled"

        await self._audit(
            actor_id=user_id,
            event="incident_false_alarm",
            payload={"cancelled_by": user_id},
            incident_id=incident_id,
        )
        logger.info("Incident %s marked FALSE ALARM by %s", incident_id, user_id)
        return res or {"status": "false_alarm"}

    async def get_incident(self, incident_id: str) -> Optional[Dict[str, Any]]:
        inc = await self._get_incident_row(incident_id)
        if not inc:
            return None

        # Gather call attempts and audit events
        attempts = [a for a in self._call_attempts if a.get("incident_id") == incident_id]
        if self.supabase:
            try:
                res = self.supabase.table("call_attempts").select("*").eq("incident_id", incident_id).execute()
                if res.data:
                    attempts = res.data
            except Exception:
                pass

        return {
            **inc,
            "call_attempts": attempts,
        }
