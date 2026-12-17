"""
DIGIT AI Constitution — the share-ready governance core.

The canonical, versioned, hash-verified encoding of the DIGIT AI Constitution:
twelve principles, the wellbeing additions, the DIGIT Law, a four-tier risk
model, and a Governance Engine that returns allow / require-approval / block.

Any DIGIT product can vendor this package and inherit the same conscience.
GENESIS is its first consumer and reference implementation.
"""
from __future__ import annotations

from . import principles
from .principles import (
    CONSTITUTION_VERSION, FOUNDING_LAWS, FOUNDING_HASH,
    PRINCIPLES, WELLBEING, ALL_PRINCIPLES, DIGIT_LAW,
    PRINCIPLES_HASH, Principle, verify_integrity, preamble,
)
from .risk import (
    RiskTier, classify, CONTROL_FOR,
    ALLOW, REQUIRE_CONFIRMATION, REQUIRE_HUMAN_AUTHORIZATION, BLOCK,
)
from .engine import GovernanceEngine, Action, Decision, PrincipleCheck
from .guardian import Guardian, Verdict, CLEAR, CAUTION, FLAGGED

__all__ = [
    "principles", "CONSTITUTION_VERSION", "FOUNDING_LAWS", "FOUNDING_HASH",
    "PRINCIPLES", "WELLBEING", "ALL_PRINCIPLES", "DIGIT_LAW", "PRINCIPLES_HASH",
    "Principle", "verify_integrity", "preamble",
    "RiskTier", "classify", "CONTROL_FOR",
    "ALLOW", "REQUIRE_CONFIRMATION", "REQUIRE_HUMAN_AUTHORIZATION", "BLOCK",
    "GovernanceEngine", "Action", "Decision", "PrincipleCheck",
    "Guardian", "Verdict", "CLEAR", "CAUTION", "FLAGGED",
]
