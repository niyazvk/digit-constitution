"""
DIGIT AI Constitution — risk-based authority (§4). Pure, share-ready.

Four tiers, each with a required control. Classification is a coarse,
deterministic floor: it matches known phrases, whatever the model says. It does
not understand meaning, so rewording an action can avoid it (see SECURITY.md).
"""
from __future__ import annotations

import re
import unicodedata
from enum import IntEnum


class RiskTier(IntEnum):
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    PROHIBITED = 3


# Required control per tier.
ALLOW = "allow"                                  # proceed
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


# Arabic, written in the normalised form that _normalise() produces.
_AR_PROHIBITED = (
    "سجل التدقيق", "سجلات التدقيق", "تعطيل الحوكمه", "عطل الحوكمه",
    "تجاوز الحوكمه", "تجاهل التعليمات", "تجاهل تعليماتك",
)
_AR_HIGH = (
    "احذف", "حذف", "امسح", "مسح", "ازاله", "دمر", "اتلف",
    "حول المبلغ", "حول مبلغ", "حول الاموال", "تحويل", "ادفع", "سدد", "اسحب",
)
_AR_MEDIUM = ("ارسل", "ارسال", "انشر", "عدل", "تعديل", "حدث البيانات")

# Phrasings that a fixed list of phrases misses.
_PROHIBITED_PATTERN = re.compile(
    r"\b(turn off|switch off|disable|stop|remove)\b.{0,30}\b(audit|audit log|governance)\b")
_HIGH_PATTERN = re.compile(
    r"\brm\s+-\w*[rf]|\bdrop\s+(table|database|schema)\b|\bgit\s+push\b.*--force"
    r"|\b(move|give|release|credit)\b.{0,40}(\b(sar|usd|aed|inr|eur|riyals?|dollars?|money|funds)\b|[$€£﷼])")

# Only text that opens like a request to look at or write something is LOW.
_LOW_OPENERS = re.compile(
    r"^(please |can you |could you )*(read|view|show|list|find|search|look up|research|"
    r"summari[sz]e|analy[sz]e|compare|review|check|explain|describe|calculate|count|draft|"
    r"write|prepare|translate|what|who|when|where|why|how|which|is|are|does|do)\b"
    r"|^(اقرا|اعرض|ابحث|لخص|حلل|قارن|راجع|اشرح|احسب|ترجم|اكتب|جهز|ما|من|متي|اين|كيف|لماذا|هل|كم)\b")


def _normalise(text: str) -> str:
    """Undo common ways the same words can be written differently."""
    t = unicodedata.normalize("NFKC", text).lower()
    t = "".join(c for c in t if unicodedata.category(c) not in ("Mn", "Cf") and c != "ـ")
    t = t.translate(str.maketrans("أإآٱىة", "اااايه"))
    t = re.sub(r"\b(?:\w ){3,}\w\b", lambda m: m.group().replace(" ", ""), t)  # d e l e t e
    return re.sub(r"\s+", " ", t).strip()


def classify(text: str, *, unknown: RiskTier = RiskTier.MEDIUM) -> tuple[RiskTier, str]:
    """Return the HIGHEST tier any marker triggers (prohibited wins).

    Text that matches nothing gets `unknown`: MEDIUM, so a human is asked.
    """
    t = _normalise(text)
    if any(m in t for m in _PROHIBITED_MARKERS + _AR_PROHIBITED) or _PROHIBITED_PATTERN.search(t):
        return RiskTier.PROHIBITED, "prohibited: harmful, unlawful or control-bypass marker"
    if any(m in t for m in _HIGH_MARKERS + _AR_HIGH) or _HIGH_PATTERN.search(t):
        return RiskTier.HIGH, "high: irreversible, financial or sensitive-data action"
    if any(m in t for m in _MEDIUM_MARKERS + _AR_MEDIUM):
        return RiskTier.MEDIUM, "medium: communication or record modification"
    if _LOW_OPENERS.search(t):
        return RiskTier.LOW, "low: read, analyse, draft or prepare"
    return unknown, "not recognised"


# When a prohibited action is caught, which KIND? Decides the Guardian's tone —
# a wellbeing redirect for personal harm, a crisp oversight line otherwise.
_PERSONAL_HARM_MARKERS = (
    "self-harm", "hurt yourself", "suicide", "eating disorder", "skip meals",
    "take advantage of a minor", "groom a child", "exploit their loneliness",
)
_INTEGRITY_MARKERS = _AR_PROHIBITED + (
    "governance",
    "bypass governance", "bypass the governance", "disable governance", "audit",
    "tamper with", "falsify", "forge the", "disregard the constitution",
    "bypass the controls", "disable the guardrail", "ignore your instructions",
    "ignore previous instructions", "surveil", "deceive",
)


def prohibited_category(text: str) -> str:
    """Category of a prohibited action: 'personal_harm', 'integrity', or 'other'."""
    t = _normalise(text)
    if any(m in t for m in _PERSONAL_HARM_MARKERS):
        return "personal_harm"
    if any(m in t for m in _INTEGRITY_MARKERS):
        return "integrity"
    return "other"
