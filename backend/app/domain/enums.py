from enum import Enum


class CareCategory(str, Enum):
    PARAMEDIC = "paramedic"
    NURSE = "nurse"
    GP_TELECONSULT = "gp_teleconsult"
    SPECIALIST = "specialist"
    EMERGENCY = "emergency"


class UrgencyLevel(str, Enum):
    ROUTINE = "routine"
    SAME_DAY = "same_day"
    IMMEDIATE = "immediate"


class IntakeChannel(str, Enum):
    VOICE_CALL = "voice_call"
    WHATSAPP = "whatsapp"
    WEB_APP = "web_app"
    MOBILE_APP = "mobile_app"


class CampaignStatus(str, Enum):
    CREATED = "CREATED"
    DISCOVERING = "DISCOVERING"
    RANKING = "RANKING"
    AWAITING_RESPONSES = "AWAITING_RESPONSES"
    RETRYING = "RETRYING"
    BOOKED = "BOOKED"
    NO_MATCH_FOUND = "NO_MATCH_FOUND"
    DISCOVERY_FAILED = "DISCOVERY_FAILED"
    CANCELLED = "CANCELLED"
    PAUSED = "PAUSED"


class RequestStatus(str, Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"
    EXPIRED = "EXPIRED"
    WITHDRAWN = "WITHDRAWN"


class CampaignFailureOutcome(str, Enum):
    NONE = "NONE"
    NO_ELIGIBLE_CAREGIVERS = "NO_ELIGIBLE_CAREGIVERS"
    DISCOVERY_FAILURE = "DISCOVERY_FAILURE"
    CAREGIVERS_DECLINED = "CAREGIVERS_DECLINED"
    REQUESTS_EXPIRED = "REQUESTS_EXPIRED"
    MESSAGING_FAILURE = "MESSAGING_FAILURE"
    BOOKING_CONFLICT = "BOOKING_CONFLICT"


class MessageDeliveryState(str, Enum):
    QUEUED = "QUEUED"
    ATTEMPTED = "ATTEMPTED"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"


class MessageIntent(str, Enum):
    AVAILABILITY_INQUIRY = "AVAILABILITY_INQUIRY"
    WITHDRAWAL_NOTICE = "WITHDRAWAL_NOTICE"
    BOOKING_CONFIRMATION_PATIENT = "BOOKING_CONFIRMATION_PATIENT"
    BOOKING_CONFIRMATION_CAREGIVER = "BOOKING_CONFIRMATION_CAREGIVER"


class BookingStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"


class VerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    PENDING = "PENDING"
    UNVERIFIED = "UNVERIFIED"
