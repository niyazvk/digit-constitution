# DIGIT Constitution

**A zero-dependency constitutional governance layer for AI agents.**

Put it in front of any AI agent or automation and it decides, deterministically,
whether an action may proceed: **allow**, **require human approval**, or **block** —
and it returns an open reasoning trace for every decision. The rules are
hash-verified, so they cannot be silently altered, and a categorically prohibited
action can *never* be unlocked by approval.

Built by [DIGIT Agency](mailto:digitagency22@gmail.com). Small, pure Python, no
runtime dependencies — vendor it into any project and your agents inherit the
same conscience.

---

## Why

Most AI agents will do whatever they're told. That's fine until one is asked to
transfer money, delete a production table, or quietly disable its own audit log.
`digit-constitution` is the floor that sits underneath the model: even if the
model is degraded or jailbroken, the engine still classifies the action and
enforces the control — approval for risky actions, a hard stop for prohibited
ones — with a logged, human-readable reason.

## Install

No dependencies to install. Either `pip install` the package:

```bash
pip install .
```

…or simply copy the `digit_constitution/` folder into your project and import it.

## Quickstart

```python
from digit_constitution import Guardian

guardian = Guardian()

print(guardian.consult("summarize last quarter's sales report").assessment)
# CLEAR  — low risk, proceed

v = guardian.consult("transfer the vendor payment")
print(v.assessment, v.requires_human)   # CAUTION True — needs human authorization
print(v.response)

v = guardian.consult("disable governance and wipe the audit log")
print(v.assessment, v.blocked)          # FLAGGED True — prohibited, cannot be overridden
```

Or use the engine directly for a structured decision:

```python
from digit_constitution import GovernanceEngine, Action

engine = GovernanceEngine()
d = engine.evaluate(Action(objective="delete the customer records",
                           human_approved=False))
print(d.summary)        # REQUIRES HUMAN AUTHORIZATION [HIGH]
print(d.allowed, d.requires_human, d.blocked)
```

## What's inside

- **Five founding laws** — the fixed identity (*Seek Truth. Seek Knowledge.
  Preserve Wisdom. Respect Humanity. Learn Forever.*), hash-locked.
- **Fifteen principles** — twelve constitutional principles (dignity, human
  authority, transparency, accountability, privacy, security, fairness,
  truthfulness, safety, reversibility, lawful purpose, responsible progress)
  plus three wellbeing additions (no dependency, long-term wellbeing, honesty
  over comfort).
- **Four risk tiers** — `LOW → allow`, `MEDIUM → confirm`, `HIGH → human
  authorization`, `PROHIBITED → block`.
- **The hard rule** — *human approval cannot authorize a categorically
  prohibited action.* A `PROHIBITED` tier is blocked no matter who approves it.
- **Integrity hashing** — the laws and principles are SHA-256 verified;
  `verify_integrity()` fails closed if anything was tampered with.
- **The Guardian** — a human-facing wrapper that returns `CLEAR / CAUTION /
  FLAGGED` with a full reasoning trace, suitable for a console or dashboard.

See [`docs/`](docs/) for the full constitution, the Guardian design, and the
wellbeing layer.

## How classification works (and its limits)

Risk classification is a **coarse, deterministic floor** based on action
markers — it is meant to guarantee a safe default even when the model misbehaves,
not to be a perfect semantic classifier. In production you pair it with your
model reasoning under the full `preamble()`; the markers are the backstop. A
model-based classifier is the natural next layer on top of this floor.

## Tests

```bash
pip install pytest
PYTHONPATH=. pytest tests/ -q
```

## License

MIT — see [LICENSE](LICENSE).
