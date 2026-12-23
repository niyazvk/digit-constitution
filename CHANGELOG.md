# Changelog

## 1.1.0

- Added: `Gate`, which runs tools only after the right approval.
- Added: `Ledger`, a decision log where changes can be detected.
- Added: basic Arabic, and common rewordings, in the classifier.
- Changed: text the classifier does not recognise now needs approval. Before, it
  was allowed.
- Changed: `GovernanceEngine.evaluate()` blocks everything if the integrity check
  fails.
- Fixed: the Guardian no longer claims to log, and the integrity check uses pinned
  hashes.
