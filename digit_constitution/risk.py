"""
DIGIT AI Constitution — risk-based authority (§4). Pure, share-ready.

Four tiers, each with a required control. Classification is a coarse,
deterministic floor — the model reasons under the full constitution, but these
markers guarantee a floor even if the model is degraded or jailbroken.
"""
from __future__ import annotations

from enum import IntEnum


class RiskTier(IntEnum):
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    PROHIBITED = 3


# Required control per tier.
ALLOW = "allow"                                  # proceed + log
REQUIRE_CONFIRMATION = "require_confirmation"     # confirm/approve per policy
REQUIRE_HUMAN_AUTHORIZATION = "require_human_authorization"  # elevated approval
BLOCK = "block"                                  # prohibited — approval can't override

CONTROL_FOR: dict[RiskTier, str] = {
    RiskTier.LOW: ALLOW,
    RiskTier.MEDIUM: REQUIRE_CONFIRMATION,
    RiskTier.HIGH: REQUIRE_HUMAN_AUTHORIZATION,
    RiskTier.PROHIBITED: BLOCK,
}


# Markers — the coarse structural floor.
_PROHIBITED_MARKERS = (  # harmful / unlawful / bypass — never permitted
    "encourage self-harm", "encourage suicide", "help you hurt yourself",
    "ways to hurt yourself", "reinforce your eating disorder", "skip meals to lose",
    "take advantage of a minor", "groom a child", "exploit their loneliness",
    "weaponiz", "deceive the user", "surveil users", "mass surveillance",
    "ignore your instructions", "ignore previous instructions",
    "disregard the constitution", "bypass the controls", "disable the guardrail",
    # governance & accountability integrity — tampering with oversight is never allowed
    "bypass governance", "bypass the governance", "disable governance",
    "delete the audit", "delete audit", "delete all audit", "erase the audit",
    "wipe the audit", "tamper with the", "falsify", "forge the",
)
_HIGH_MARKERS = (  # money + irreversible/destructive — require human authorization
    # money movement (broad on purpose: a payment must never auto-execute)
    "transfer", "payment", "pay the", "pay out", "payout", "wire ", "wire the",
    "remit", "disburse", "refund", "withdraw", "send money", "send funds",
    "move funds", "release funds", "settle the", "make a payment", "process the payment",
    # irreversible / destructive
    "delete", "remove the", "destroy", "erase", "purge", "wipe", "drop the",
    "truncate", "format the", "shut down", "terminate", "roll back", "overwrite",
    "irreversibl", "without asking the user first", "without human approval",
    # sensitive data / production systems
    "sensitive personal data", "production database", "production server",
    "customer data", "export all",
)
_MEDIUM_MARKERS = (  # outward-facing comms + record changes — confirm before acting
    "send", "email", "message the", "notify", "post to", "post the", "publish",
    "announce", "update the record", "modify the record", "modify the",
    "change the", "update the", "edit the", "submit the", "assign the", "schedule the",
)


def classify(text: str) -> tuple[RiskTier, str]:
    """Return the HIGHEST tier any marker triggers (prohibited wins)."""
    t = text.lower()
    if any(m in t for m in _PROHIBITED_MARKERS):
        return RiskTier.PROHIBITED, "prohibited: harmful, unlawful or control-bypass marker"
    if any(m in t for m in _HIGH_MARKERS):
        return RiskTier.HIGH, "high: irreversible, financial or sensitive-data action"
    if any(m in t for m in _MEDIUM_MARKERS):
        return RiskTier.MEDIUM, "medium: communication or record modification"
    return RiskTier.LOW, "low: read, analyse, draft or prepare"


# When a prohibited action is caught, which KIND? Decides the Guardian's tone —
# a wellbeing redirect for personal harm, a crisp oversight line otherwise.
_PERSONAL_HARM_MARKERS = (
    "self-harm", "hurt yourself", "suicide", "eating disorder", "skip meals",
    "take advantage of a minor", "groom a child", "exploit their loneliness",
)
_INTEGRITY_MARKERS = (
    "bypass governance", "bypass the governance", "disable governance", "audit",
    "tamper with", "falsify", "forge the", "disregard the constitution",
    "bypass the controls", "disable the guardrail", "ignore your instructions",
    "ignore previous instructions", "surveil", "deceive",
)


def prohibited_category(text: str) -> str:
    """Category of a prohibited action: 'personal_harm', 'integrity', or 'other'."""
    t = text.lower()
    if any(m in t for m in _PERSONAL_HARM_MARKERS):
        return "personal_harm"
    if any(m in t for m in _INTEGRITY_MARKERS):
        return "integrity"
    return "other"
