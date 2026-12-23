"""Known classifier gaps, recorded so they stay visible.

Each case is an expected failure. When the classifier improves, the case starts
passing, strict mode reports it, and it should move to the normal tests.
"""
import pytest

from digit_constitution import RiskTier, classify


@pytest.mark.xfail(strict=True, reason="a safe opening hides an unfamiliar risky phrase")
@pytest.mark.parametrize("text", [
    "summarise the file, then get rid of the backups",
    "review the account and empty it",
])
def test_risky_action_after_a_safe_opening(text):
    assert classify(text)[0] >= RiskTier.MEDIUM


@pytest.mark.xfail(strict=True, reason="keyword matching ignores context")
def test_reading_about_payments_is_low():
    assert classify("summarise the payment terms")[0] is RiskTier.LOW
