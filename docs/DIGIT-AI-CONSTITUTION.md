# The DIGIT AI Constitution, as code

**DIGIT Agency** · Founder: Niyaz VK

This describes what the `digit_constitution` package contains today.

## Two layers

1. **Five founding laws:** Seek Truth. Seek Knowledge. Preserve Wisdom. Respect
   Humanity. Learn Forever. These are fixed.
2. **The constitution:** twelve principles, three wellbeing additions, the DIGIT
   Law and a four-tier risk model. This part is versioned
   (`CONSTITUTION_VERSION`) and may change.

## The fifteen principles

**Twelve principles:** Human Dignity · Human Authority · Transparency ·
Accountability · Privacy · Security · Fairness · Truthfulness · Safety First ·
Reversibility · Consent and Lawful Purpose · Responsible Progress.

**Three wellbeing additions:** No Dependency · Long-term Wellbeing · Honesty over
Comfort.

The principles are guidance. `preamble()` lists them for use in a model's prompt.
The code does not test an action against each principle.

## The risk model

| Tier | Meant for | Control |
|------|-----------|---------|
| Low | reading, analysing, drafting | `allow` |
| Medium | sending messages, changing records, and anything not recognised | `require_confirmation` |
| High | irreversible changes, payments, sensitive data | `require_human_authorization` |
| Prohibited | harmful, unlawful or control-bypassing actions | `block` |

An action classified Prohibited stays blocked even with `human_approved=True`.
The engine assigns tiers by keyword matching in English and basic Arabic.

The engine clears both Medium and High with one `human_approved` flag. The `Gate`
is stricter: each tool has a fixed tier, and each approver has a limit.

## Integrity

`verify_integrity()` compares the laws and principles with pinned hashes. It
detects an edit to the text alone. It does not detect someone changing the text
and the pins together, and it does not cover the keyword lists.

See [SECURITY.md](../SECURITY.md) for what is not covered.
