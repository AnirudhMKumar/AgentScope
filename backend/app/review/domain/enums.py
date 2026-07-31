"""Closed vocabularies for the Phase 4 review lifecycle."""

from enum import StrEnum


class ReviewRunStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ReviewResult(StrEnum):
    CONSISTENT = "consistent"
    CONTRADICTION = "contradiction"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    NOT_APPLICABLE = "not_applicable"


class ReviewFindingStatus(StrEnum):
    OPEN = "open"


class ReviewSeverity(StrEnum):
    HIGH = "high"


class ReviewDecision(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class ReviewSubjectKind(StrEnum):
    SESSION = "session"


class ReviewerKind(StrEnum):
    DETERMINISTIC_RULE = "deterministic_rule"
