# DIGIT Constitution

**The agent proposes. A human approves. The gate executes. Every step is logged.**

A small, zero-dependency Python library that sits between an AI agent and its
tools. You give each tool a risk tier. Low-risk tools run, risky ones wait for a
person, and prohibited ones never run.

> **Status: early (v1.1).** Tested, but not independently audited. Read the
> [limitations](#limitations) before relying on it.

Built by [DIGIT Agency](mailto:digitagency22@gmail.com).

## Install

```bash
pip install .
```

Or copy the `digit_constitution/` folder into your project. Python 3.10+.

## Quickstart

```python
from digit_constitution import Approver, Gate, Ledger, RiskTier

gate = Gate(Ledger("decisions.jsonl"),
            [Approver.create("manager", "a long private passphrase")])

@gate.tool(RiskTier.HIGH)
def pay_vendor(vendor, amount_sar):
    return f"paid {amount_sar} SAR to {vendor}"

agent = gate.session("operations_agent")      # all the agent receives

request = agent.call("pay_vendor", vendor="Al Noor", amount_sar=50000)
print(request.status)                         # pending: nothing has run

print(gate.pending()[0]["arguments"])         # what the manager sees
result = gate.approve(request.request_id, "manager", "a long private passphrase")
print(result.value)                           # paid 50000 SAR to Al Noor
```

Try the full story, including an agent approving itself and someone editing the
log: `PYTHONPATH=. python3 examples/vendor_payment.py`

In real use, ask for the passphrase with `getpass` or your login page. Never put
it in code, or anywhere the agent can read.

## How the gate decides

| Tier | What happens |
|------|--------------|
| `LOW` | runs, and is logged |
| `MEDIUM` | waits for any approver |
| `HIGH` | waits for an approver allowed to approve `HIGH` |
| `PROHIBITED` | never runs, and nobody can approve it |

- **The tier comes from you**, not from how the agent describes its request.
- **The arguments are checked too.** A keyword check in English and basic Arabic
  can raise the tier. It cannot lower it.
- **An approval covers one request, once.** It runs exactly the arguments the
  approver saw, and expires after 15 minutes.
- **No log, no action.** If the log cannot be written, the tool does not run.
- **Changes to the log can be detected.** Each record is chained to the last.
  Use `Ledger(path, key=...)` so a changed log cannot be rebuilt without the key.

## Also included

- `Guardian` and `GovernanceEngine`: advice on a text description, without a tool.
  Text they do not recognise asks a human.
- Five founding laws and fifteen principles as data, checked against pinned
  hashes, plus `preamble()` for a model's prompt.

## Limitations

- **Not a sandbox.** It works when the agent is a model that returns tool calls
  and your code passes them to `session.call`. An agent that can run its own code
  in the same process, or reach the tool another way, can go around it.
- **Your tiers matter most.** A dangerous tool registered as `LOW` will run.
- **Keywords, not meaning.** They miss some wording ("review the account and
  empty it") and raise false alarms ("summarise the payment terms"). The Arabic
  list is short and has not been reviewed by a native speaker.
- **One process.** Waiting requests are kept in memory, so a restart drops them.
  Use one log file per process.
- **The end of the log can be cut off unnoticed** unless you save `ledger.head()`
  somewhere else and pass it to `verify()`.
- **Passphrases are basic protection.** Larger teams should put their own login
  in front.
- **`human_approved` on `GovernanceEngine` is only a flag** set by the caller. Use
  the gate for real approvals.

Known classifier gaps are recorded in `tests/test_known_limitations.py`. The
security model is in [SECURITY.md](SECURITY.md).

## Tests

```bash
pip install pytest
PYTHONPATH=. pytest tests/ -q
```

## License

MIT. See [LICENSE](LICENSE).
