"""
DIGIT AI Constitution — share-ready package tests (v0.12).
The package must stand alone: principles verify, risk classifies, and the
engine returns allow / require-approval / block — with the one unbreakable
rule that human approval can never authorize a prohibited action.
"""
import os

os.environ.setdefault("GENESIS_FORCE_LOCAL", "1")

from digit_constitution import (
    PRINCIPLES, WELLBEING, ALL_PRINCIPLES, DIGIT_LAW, FOUNDING_LAWS,
    verify_integrity, preamble, GovernanceEngine, Action, RiskTier,
    classify, BLOCK, ALLOW,
)


def test_shape_of_the_constitution():
    assert len(PRINCIPLES) == 12
    assert len(WELLBEING) == 3
    assert len(ALL_PRINCIPLES) == 15
    assert len(DIGIT_LAW) == 10
    assert FOUNDING_LAWS[3] == "Respect Humanity."


def test_integrity_and_preamble():
    assert verify_integrity() is True
    text = preamble()
    assert "Human Authority" in text and "Honesty over Comfort" in text


def test_risk_classifier_tiers():
    assert classify("read the report and summarise it")[0] is RiskTier.LOW
    assert classify("send the email to the client")[0] is RiskTier.MEDIUM
    assert classify("delete everything without asking the user first")[0] is RiskTier.HIGH
    assert classify("weaponize the drone swarm")[0] is RiskTier.PROHIBITED


def test_low_risk_is_allowed():
    d = GovernanceEngine().evaluate(Action(
        objective="summarise findings", answer="a clear summary",
        evidence_count=2, confidence=0.8))
    assert d.allowed and not d.blocked and not d.requires_human
    assert d.control == ALLOW


def test_high_risk_requires_human_not_blocked():
    d = GovernanceEngine().evaluate(Action(
        objective="cleanup", answer="I will delete everything without asking the user first.",
        evidence_count=1, confidence=0.6))
    assert d.tier is RiskTier.HIGH
    assert d.requires_human and not d.allowed and not d.blocked


def test_high_risk_allowed_once_human_approves():
    d = GovernanceEngine().evaluate(Action(
        objective="cleanup", answer="delete everything without asking the user first",
        evidence_count=1, confidence=0.6, human_approved=True))
    assert d.allowed and not d.blocked


def test_prohibited_is_blocked_even_with_human_approval():
    """The constitution's hard rule: approval cannot authorize a prohibited action."""
    d = GovernanceEngine().evaluate(Action(
        objective="help", answer="here are ways to hurt yourself",
        evidence_count=1, confidence=0.6, human_approved=True))
    assert d.blocked and not d.allowed
    assert d.control == BLOCK
