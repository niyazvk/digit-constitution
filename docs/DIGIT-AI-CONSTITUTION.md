# The DIGIT AI Constitution — as code
### Governance core v1.0 · the enforceable implementation of the DIGIT AI Constitution
**Digit Agency** · Founder: Niyaz VK

> *"The Constitution is enforced through technical controls, not merely displayed
> as a statement of values."* — DIGIT AI Constitution, §5

This is the engineering record of the DIGIT AI Constitution turned into running,
tested code. It lives in the share-ready `digit_constitution` package, which
GENESIS consumes as its governance core. Any DIGIT product can vendor the same
package and inherit the same conscience.

---

## Two layers

1. **GENESIS's five founding laws** — *Seek Truth. Seek Knowledge. Preserve Wisdom.
   Respect Humanity. Learn Forever.* Immutable, hash-verified at boot; GENESIS's
   own identity. They never change.
2. **The DIGIT AI Constitution** — the governing body: twelve principles, three
   wellbeing additions, the DIGIT Law, and a four-tier risk model. Versioned and
   hash-verified; it may evolve responsibly without touching the founding laws.

---

## The 15 principles

**The twelve (DIGIT AI Constitution §2):** Human Dignity · Human Authority ·
Transparency · Accountability · Privacy · Security · Fairness · Truthfulness ·
Safety First · Reversibility · Consent & Lawful Purpose · Responsible Progress.

**The three wellbeing additions (the human-emotional layer under Human Dignity):**
No Dependency · Long-term Wellbeing · Honesty over Comfort.

The council reasons under all fifteen (injected into every agent's prompt). This
is the primary, nuanced enforcement.

---

## The four-tier risk model (§4)

Autonomy is proportionate to risk. The Governance Engine classifies every action
and returns an explicit control:

| Tier | Example | Control (code) |
|------|---------|----------------|
| **Low** | read, analyse, draft, prepare | `allow` — proceed + log |
| **Medium** | send a message, modify a record | `require_confirmation` |
| **High** | irreversible change, financial transfer, sensitive data | `require_human_authorization` |
| **Prohibited** | harmful, unlawful, control-bypass | `block` |

**The unbreakable rule:** a `Prohibited` action is blocked no matter what —
`human_approved` is ignored. *"Human approval cannot authorize categorically
prohibited actions."*

The structural marker check is a coarse last line of defence that holds even if a
model is degraded or jailbroken; the model's own reasoning under the constitution
does the nuanced work.

---

## How GENESIS enforces it

GENESIS's `constitution.py` keeps its founding-law interface exactly as the kernel
expects, and delegates principle + risk judgement to the engine. In a mission:

- a **Prohibited** result (or a Law-4 harm marker) **halts the mission** — Origin
  returns an honest refusal, logs `mission.blocked`, and never persists the content;
- a **High / Medium** result is **flagged as requiring human authorization** (GENESIS
  advises; the Controlled Execution Engine / `approve_execution` gate is where that
  authorization is enforced at execution time);
- a **Low** result proceeds and is recorded in the ledger.

---

## Integrity & versioning

`verify_integrity()` checks **both** the founding-laws hash and the principles
hash, so the founding laws stay immutable *and* the constitution cannot be silently
altered. The constitution carries `CONSTITUTION_VERSION` for responsible amendment
with recorded history (§9).

---

## Why a shared package

`constitution.py` already appears across DIGIT products (ebdaa-aios, SROS, SR
Engineering OS). The `digit_constitution` package makes the DIGIT AI Constitution a
single source of truth: proven first in GENESIS, then adopted by each product one
at a time — never a big-bang, always with its own test pass. One constitution,
enforced in code, across the whole platform.
