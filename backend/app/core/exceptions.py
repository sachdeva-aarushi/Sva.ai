class SvaAIException(Exception):
    """Base exception for sva.ai domain and application errors."""
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class EntityNotFoundException(SvaAIException):
    def __init__(self, entity_name: str, entity_id: str):
        super().__init__(
            message=f"{entity_name} with id '{entity_id}' not found.",
            code="NOT_FOUND",
            status_code=404
        )


class InvalidStateTransitionException(SvaAIException):
    def __init__(self, current_state: str, attempted_state: str, reason: str = ""):
        msg = f"Cannot transition from '{current_state}' to '{attempted_state}'."
        if reason:
            msg += f" Reason: {reason}"
        super().__init__(
            message=msg,
            code="INVALID_STATE_TRANSITION",
            status_code=409
        )


class ConcurrencyConflictException(SvaAIException):
    def __init__(self, message: str = "Resource conflict detected due to concurrent operation."):
        super().__init__(
            message=message,
            code="CONCURRENCY_CONFLICT",
            status_code=409
        )


class EmergencyTriageException(SvaAIException):
    """Raised when an action is blocked because case is flagged as clinical emergency."""
    def __init__(self, message: str = "Emergency routing triggered. Regular caregiver matching is disallowed."):
        super().__init__(
            message=message,
            code="EMERGENCY_ROUTING_REQUIRED",
            status_code=400
        )


class DiscoveryException(SvaAIException):
    def __init__(self, message: str):
        super().__init__(
            message=message,
            code="DISCOVERY_FAILED",
            status_code=502
        )


class ValidationException(SvaAIException):
    def __init__(self, message: str):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=422
        )
