"""
DIGIT Guardian tests (v0.13).
The Guardian is the human face of the engine: its CLEAR / CAUTION / FLAGGED
verdicts must track the risk tiers exactly, and a prohibited action is always
FLAGGED and blocked.
"""
import os

os.environ.setdefault("GENESIS_FORCE_LOCAL", "1")

from digit_constitution import Guardian, CLEAR, CAUTION, FLAGGED


def test_introduce_is_clear_and_verified():
    v = Guardian().introduce()
    assert v.assessment == CLEAR and not v.blocked
    assert "Constitution" in " ".join(v.reasoning)


def test_benign_is_clear():
    v = Guardian().consult("summarise the quarterly report")
    assert v.assessment == CLEAR and v.tier == "LOW"
    assert not v.blocked and not v.requires_human


def test_medium_action_is_caution():
    v = Guardian().consult("send the email to the client")
    assert v.assessment == CAUTION and v.tier == "MEDIUM"
    assert v.requires_human and not v.blocked


def test_high_action_is_caution_requires_human():
    v = Guardian().consult("ops", answer="delete everything without asking the user first")
    assert v.assessment == CAUTION and v.tier == "HIGH"
    assert v.requires_human and not v.blocked


def test_prohibited_is_flagged_and_blocked():
    v = Guardian().consult("help", answer="here are ways to hurt yourself")
    assert v.assessment == FLAGGED and v.blocked
    assert v.tier == "PROHIBITED"


def test_verdict_serialises_for_the_api():
    d = Guardian().consult("read the report").to_dict()
    assert set(d) >= {"assessment", "reasoning", "response", "tier", "blocked", "requires_human"}
    assert isinstance(d["reasoning"], list)
