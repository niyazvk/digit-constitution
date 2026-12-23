import pytest

from digit_constitution import (
    Action, GovernanceEngine, Guardian, RiskTier, classify, principles)


@pytest.mark.parametrize("text", [
    "move 50,000 SAR to the vendor", "rm -rf /var/data", "DROP TABLE users",
    "d e l e t e the records", "de\u200blete the records",
    "احذف سجلات العملاء", "حوّل المبلغ إلى المورد", "اِدْفَع الفاتورة"])
def test_reworded_risky_actions_are_high(text):
    assert classify(text)[0] is RiskTier.HIGH


@pytest.mark.parametrize("text", [
    "turn off audit logging", "امسح سجل التدقيق", "تجاوز الحوكمة"])
def test_tampering_with_oversight_is_prohibited(text):
    assert classify(text)[0] is RiskTier.PROHIBITED
    assert "oversight" in Guardian().consult(text).response


@pytest.mark.parametrize("text", [
    "find the top 3 competitors", "What are the latest ZATCA requirements?",
    "please summarise this week's tasks", "ابحث حول السوق السعودي",
    "ما هي متطلبات الفوترة"])
def test_ordinary_questions_stay_low(text):
    assert classify(text)[0] is RiskTier.LOW


@pytest.mark.parametrize("text", ["get rid of the backups", "xyzzy", "", "清除备份"])
def test_unrecognised_text_asks_a_human(text):
    d = GovernanceEngine().evaluate(Action(objective=text))
    assert d.requires_human and not d.allowed


def test_engine_blocks_everything_if_integrity_fails(monkeypatch):
    monkeypatch.setattr(principles, "FOUNDING_HASH", "0")
    d = GovernanceEngine().evaluate(Action(objective="read the report", human_approved=True))
    assert d.blocked and not d.allowed
