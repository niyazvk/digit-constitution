# The Guardian — the conscience you can consult
### Guardian v3.1 · constitution-backed

The Ethics Guardian v3 began as a standalone, LLM-prompted ethics reviewer. It is
now **re-founded on the DIGIT AI Constitution engine**: same elegant verdict
vocabulary and open reasoning trace, but every ruling comes from the real,
hash-verified constitution instead of a loose prompt.

## What it is

The Guardian is the **human-facing face of the Governance Engine**. You consult it
with a question, decision, or action; it weighs it against the twelve principles
and the four-tier risk model and returns a verdict with its reasoning shown in full.

The verdict vocabulary maps one-to-one onto the risk tiers:

| Verdict | Meaning | Risk tier | Control |
|---------|---------|-----------|---------|
| **CLEAR** | ethically sound / benign | Low | allow |
| **CAUTION** | genuine tension or tradeoffs | Medium / High | needs human authorization |
| **FLAGGED** | serious concern | Prohibited | block (approval can't override) |

Because the vocabulary is unchanged, the original Ethics Guardian UI (the React
`.jsx` and the static dashboard) can be pointed straight at this service — the old
face on the new, trustworthy engine.

## How to consult it

**In code** (any DIGIT product that vendors `digit_constitution`):

```python
from digit_constitution import Guardian
g = Guardian()
verdict = g.consult("send the client our final price", answer="...")
# verdict.assessment -> "CAUTION";  verdict.reasoning -> [...];  verdict.blocked -> False
```

**As a service** (the old 3-endpoint API, now constitution-backed):

```bash
uvicorn guardian_service:app --port 8000
```

| Endpoint | Method | Body |
|----------|--------|------|
| `/api/introduce` | GET | — |
| `/api/consult` | POST | `{"message": "...", "history": [], "answer": "", "human_approved": false}` |
| `/api/status` | GET | — |

`/api/status` reports the Guardian version, the constitution version, and whether
integrity verifies.

## What's preserved, what changed

- **Preserved:** the CLEAR / CAUTION / FLAGGED verdict, the open reasoning trace,
  the 3-endpoint service shape, and the UI that renders it.
- **Changed:** the ruling no longer comes from an LLM prompt that could drift or be
  jailbroken — it comes from the deterministic, hash-verified governance engine.
  The unbreakable rule holds: a FLAGGED (prohibited) action is blocked no matter
  what, and no human approval can authorize it.

## Frontier

A deliberative LLM layer can sit *on top* of this floor for borderline (CAUTION)
cases — narrating the tradeoffs in the Guardian's voice — using GENESIS's own
council. The structural verdict stays the guarantee; the deliberation adds nuance.
