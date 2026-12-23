# The Guardian

A readable wrapper around the governance engine. Give it a question, decision or
action, and it returns a verdict with its reasons.

| Verdict | Risk tier | Meaning |
|---------|-----------|---------|
| **CLEAR** | Low | reads like an ordinary question or draft |
| **CAUTION** | Medium / High | needs human approval |
| **FLAGGED** | Prohibited | blocked, and approval cannot override it |

```python
from digit_constitution import Guardian

verdict = Guardian().consult("send the client our final price")
verdict.assessment   # "CAUTION"
verdict.reasoning    # list of reasons
verdict.blocked      # False
verdict.to_dict()    # for an API or dashboard
```

CLEAR is not proof that an action is safe or
ethical. The Guardian does not carry out, stop or record anything. The `Gate` does.
