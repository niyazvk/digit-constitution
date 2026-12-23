# Security

## What it protects against

When an agent can act only through `session.call`:

- running a `MEDIUM` or `HIGH` tool without an approver's passphrase
- approving its own request, or reusing or changing an approved one
- running a `PROHIBITED` tool, even with approval
- running a tool without a log record
- unnoticed edits to earlier log records (use a `key`)

## What it does not protect against

- An agent that can run code in the same process, or reach a tool another way
- A dangerous tool registered with a low tier
- An approver who approves the wrong thing, or shares a passphrase
- Anyone who can edit the installed source or read the log key
- Records cut from the end of the log, unless you keep `ledger.head()` elsewhere

Use it alongside least-privilege credentials and backups. It has had no independent security audit.

## Reporting a problem

Email digitagency22@gmail.com with steps to reproduce. For anything that could
be exploited beyond the limits listed above, please do not open a public issue
first. New rewordings that slip past the keyword list are a known limitation, so
a normal issue is fine for those.
