"""Versioned identifiers and limits for the approved Phase 4 rule."""

from decimal import Decimal

RULE_ID = "claim-tests-pass-consistency"
RULE_VERSION = "1.0.0"
RULE_SET_VERSION = f"{RULE_ID}:{RULE_VERSION}"
RULE_CONFIDENCE = Decimal("1.0")
MAX_DECISION_ACTOR_LENGTH = 200
MAX_DECISION_NOTE_LENGTH = 2_000
