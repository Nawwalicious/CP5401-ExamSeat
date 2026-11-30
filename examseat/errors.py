"""Errors raised by ExamSeat.

The user interface catches ExamSeatError and shows the message to the user.
"""


class ExamSeatError(Exception):
    """Base class for every error ExamSeat shows to a user."""


class RuleViolation(ExamSeatError):
    """An action would break a business rule (BR1-BR5)."""

    def __init__(self, rule_id: str, message: str):
        super().__init__(f"{rule_id}: {message}")
        self.rule_id = rule_id
        self.message = message


class PermissionDenied(ExamSeatError):
    """The user's role is not allowed to do this action (QR2)."""


class NotFound(ExamSeatError):
    """A session or room that does not exist was requested."""
