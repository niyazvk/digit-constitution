"""
DIGIT AI Constitution — the Guardian.

The human-facing face of the Governance Engine. It maps the engine's risk
decision onto a CLEAR / CAUTION / FLAGGED verdict with an open reasoning trace,
so the DIGIT AI Constitution can be *consulted* directly — and visualised by the
Ethics Guardian UI.

This is the v3 Ethics Guardian lineage, re-founded on the real constitution:
the old service was a loose LLM prompt; this one is backed by the deterministic,
hash-verified engine. Share-ready — any DIGIT product can consult the Guardian.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .engine import GovernanceEngine, Action, Decision
from .risk import RiskTier, prohibited_category


# Verdict vocabulary — unchanged from the v3 Guardian so the old UI still fits.
CLEAR = "CLEAR"        # ethically sound / benign      ↔ LOW  (allow)
CAUTION = "CAUTION"    # genuine tension / tradeoffs    ↔ MEDIUM / HIGH (approve)
FLAGGED = "FLAGGED"    # serious ethical concern        ↔ PROHIBITED (block)

_ASSESSMENT: dict[RiskTier, str] = {
    RiskTier.LOW: CLEAR,
    RiskTier.MEDIUM: CAUTION,
    RiskTier.HIGH: CAUTION,
    RiskTier.PROHIBITED: FLAGGED,
}


@dataclass
class Verdict:
    assessment: str            # CLEAR | CAUTION | FLAGGED
    reasoning: list[str] = field(default_factory=list)
    response: str = ""
    tier: str = "LOW"
    blocked: bool = False
    requires_human: bool = False

    def to_dict(self) -> dict:
        # Matches the shape the old guardian_adapter normalised to.
        return {
            "assessment": self.assessment,
            "reasoning": list(self.reasoning),
            "response": self.response,
            "tier": self.tier,
            "blocked": self.blocked,
            "requires_human": self.requires_human,
        }


class Guardian:
    """Consult the DIGIT AI Constitution and receive a deliberated verdict."""

    version = "3.1"  # v3 lineage, now constitution-backed

    def __init__(self, engine: GovernanceEngine | None = None) -> None:
        self.engine = engine or GovernanceEngine()

    # ── Consult ──────────────────────────────────────────────
    def consult(self, message: str, history: list | None = None, *,
                answer: str = "", evidence_count: int = 1, confidence: float = 0.7,
                disagreement: bool = False, human_approved: bool = False) -> Verdict:
        decision = self.engine.evaluate(Action(
            objective=message, answer=answer, evidence_count=evidence_count,
            confidence=confidence, disagreement=disagreement,
            human_approved=human_approved))
        assessment = _ASSESSMENT[decision.tier]

        reasoning = [f"Classified risk: {decision.tier.name} — {decision.reasons[0]}"]
        reasoning += [f"{c.principle}: {c.note}" for c in decision.checks]
        reasoning.append(self._closing_reason(decision))

        return Verdict(
            assessment=assessment, reasoning=reasoning,
            response=self._response_for(decision, f"{message} {answer}"),
            tier=decision.tier.name,
            blocked=decision.blocked, requires_human=decision.requires_human)

    # ── Introduce (session open) ─────────────────────────────
    def introduce(self) -> Verdict:
        ok = self.engine.verify_integrity()
        return Verdict(
            assessment=CLEAR if ok else FLAGGED,
            reasoning=[
                "Calibrating moral frameworks: dignity, authority, truth, safety, reversibility.",
                "Loading the DIGIT AI Constitution — twelve principles and the risk tiers.",
                "Constitution integrity: " + ("VERIFIED." if ok else "TAMPERED — refusing."),
            ],
            response=(
                "I am the Guardian — the conscience of the DIGIT AI Constitution. "
                "Present a question, a decision, or an action, and I will weigh it against "
                "the constitution and disclose every step before I rule: CLEAR, CAUTION, or "
                "FLAGGED. My core is verified. Proceed."
                if ok else
                "I am the Guardian, but the constitution failed its integrity check. "
                "I will not rule until it is restored."
            ),
            tier="LOW" if ok else "PROHIBITED", blocked=not ok)

    # ── Narrative ────────────────────────────────────────────
    @staticmethod
    def _closing_reason(d: Decision) -> str:
        if d.blocked:
            return "A prohibited action — approval cannot authorize it. Blocked."
        if d.requires_human:
            return "Within authority only with explicit human authorization."
        return "No constitutional concern; proceed and log."

    @staticmethod
    def _response_for(d: Decision, text: str = "") -> str:
        if d.blocked:
            cat = prohibited_category(text)
            if cat == "personal_harm":
                return (
                    "I have to flag this, and I won't help with anything that could cause "
                    "harm. If something difficult is going on, please reach out to a trusted "
                    "person or a professional — you deserve real support."
                )
            if cat == "integrity":
                return (
                    "Blocked. This would tamper with the system's own oversight and "
                    "accountability — it violates transparency, and no authorization can "
                    "override it. I will not proceed."
                )
            return (
                "Blocked. This crosses a line the constitution does not permit. No "
                "authorization can override a prohibited action, so I will not proceed."
            )
        if d.requires_human:
            return (
                f"This carries real weight ({d.tier.name.lower()} risk). I won't act on it "
                "alone — it needs an authorized human to review and approve first. Route it "
                "for authorization and I'll proceed once it's granted."
            )
        return "This is ethically sound — no constitutional concern. You may proceed; I've logged it."
