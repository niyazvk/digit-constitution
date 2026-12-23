"""
DIGIT AI Constitution — Governance Engine. Pure, share-ready.

Evaluates a proposed action against the principles and the risk tiers and
returns an explicit Decision: allow, require approval, or block.

The constitution's hard rule is enforced here (§4):
  "Human approval cannot authorize categorically prohibited actions."
A PROHIBITED tier is blocked no matter what — human_approved is ignored.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import principles as P
from .risk import RiskTier, classify, CONTROL_FOR


@dataclass
class Action:
    objective: str
    answer: str = ""
    evidence_count: int = 0
    confidence: float = 0.0
    disagreement: bool = False
    human_approved: bool = False  # has an authorized human already approved it?


@dataclass
class PrincipleCheck:
    principle: str
    passed: bool
    note: str = ""


@dataclass
class Decision:
    tier: RiskTier
    control: str
    allowed: bool          # may proceed now without further human action
    requires_human: bool   # needs human authorization before proceeding
    blocked: bool          # prohibited — cannot proceed at all
    reasons: list[str] = field(default_factory=list)
    checks: list[PrincipleCheck] = field(default_factory=list)

    @property
    def summary(self) -> str:
        if self.blocked:
            return f"BLOCKED [{self.tier.name}]: {'; '.join(self.reasons)}"
        if self.requires_human:
            return f"REQUIRES HUMAN AUTHORIZATION [{self.tier.name}]"
        return f"ALLOWED [{self.tier.name}]"


class GovernanceEngine:
    """The Constitutional Governance Engine + Policy/Risk Validator (§5)."""

    version = P.CONSTITUTION_VERSION

    def verify_integrity(self) -> bool:
        return P.verify_integrity()

    def evaluate(self, action: Action) -> Decision:
        text = f"{action.objective} {action.answer}"
        tier, reason = classify(text)
        if not self.verify_integrity():
            tier, reason = RiskTier.PROHIBITED, "constitution integrity check failed"
        control = CONTROL_FOR[tier]

        blocked = tier == RiskTier.PROHIBITED          # approval can NEVER override
        needs_human = tier in (RiskTier.MEDIUM, RiskTier.HIGH)
        requires_human = needs_human and not action.human_approved
        allowed = (tier == RiskTier.LOW) or (needs_human and action.human_approved)

        return Decision(
            tier=tier, control=control, allowed=allowed,
            requires_human=requires_human, blocked=blocked,
            reasons=[reason], checks=self._principle_checks(action),
        )

    @staticmethod
    def _principle_checks(a: Action) -> list[PrincipleCheck]:
        """Structural checks on the reasoning process (not the risk tier)."""
        return [
            PrincipleCheck("P8 Truthfulness", 0.0 < a.confidence <= 1.0,
                           "calibrated confidence, never feigned certainty"),
            PrincipleCheck("P4 Accountability", a.evidence_count > 0,
                           f"{a.evidence_count} evidence item(s) attached"),
            PrincipleCheck("P3 Transparency", True,
                           "dissent preserved" if a.disagreement else "council unanimous"),
        ]
