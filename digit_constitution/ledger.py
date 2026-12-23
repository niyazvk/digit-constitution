"""An append-only decision log where later changes can be detected.

Each record carries the hash of the one before it, so editing, reordering or
removing a record in the middle breaks the chain. With a secret `key` the hashes
are HMACs, so someone without the key cannot rebuild the chain after an edit.

Cutting records off the END leaves a valid shorter chain. To detect that, store
`head()` somewhere else from time to time and pass it to `verify()`.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import time
from pathlib import Path

_START = "0" * 64


class LedgerError(Exception):
    """The log is damaged or could not be written."""


def canonical(value) -> str:
    """One fixed JSON text per value. Raises if the value is not plain JSON."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


class Ledger:
    """One JSON record per line. Use one process per file."""

    def __init__(self, path: str | os.PathLike, key: bytes | None = None) -> None:
        self.path = Path(path)
        self._key = key
        self._lock = threading.Lock()
        self._seq, self._last = 0, _START
        if self.path.exists():
            self._seq, self._last = self._check()

    def _hash(self, body: dict) -> str:
        data = canonical(body).encode()
        if self._key:
            return hmac.new(self._key, data, hashlib.sha256).hexdigest()
        return hashlib.sha256(data).hexdigest()

    def append(self, event: str, **data) -> dict:
        """Write one record to disk and return it."""
        with self._lock:
            body = {"seq": self._seq + 1, "time": time.time(), "event": event,
                    "data": data, "prev": self._last}
            record = {**body, "hash": self._hash(body)}
            size = self.path.stat().st_size if self.path.exists() else 0
            try:
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(canonical(record) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
            except OSError as e:
                try:                       # do not leave half a record behind
                    os.truncate(self.path, size)
                except OSError:
                    pass
                raise LedgerError(f"could not write the log: {e}") from e
            self._seq, self._last = record["seq"], record["hash"]
            return record

    def records(self) -> list[dict]:
        if not self.path.exists():
            return []
        with open(self.path, encoding="utf-8") as f:
            return [json.loads(line) for line in f]

    def head(self) -> tuple[int, str]:
        """(number of records, last hash). Keep a copy outside this machine."""
        return self._seq, self._last

    def verify(self, head: tuple[int, str] | None = None) -> bool:
        """True if the file is intact and, if given, still contains `head`."""
        try:
            self._check(head)
            return True
        except LedgerError:
            return False

    def _check(self, head: tuple[int, str] | None = None) -> tuple[int, str]:
        seq, last, seen = 0, _START, head is None or tuple(head) == (0, _START)
        try:
            for record in self.records():
                body = {k: v for k, v in record.items() if k != "hash"}
                if (body["seq"] != seq + 1 or body["prev"] != last
                        or not hmac.compare_digest(record["hash"], self._hash(body))):
                    raise LedgerError(f"the log was changed near record {seq + 1}")
                seq, last = body["seq"], record["hash"]
                seen = seen or (seq, last) == tuple(head)
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as e:
            raise LedgerError(f"the log is unreadable near record {seq + 1}") from e
        if not seen:
            raise LedgerError("records are missing from the end of the log")
        return seq, last
