"""The gate: the agent proposes, a human approves, the gate executes.

You register each tool with a risk tier. The agent gets only `session.call`.
The gate decides, asks a human when needed, runs the tool, and logs each step.

The tier comes from the developer who registered the tool, not from how the agent
describes its request. The keyword classifier also reads the arguments and can
raise the tier. It can never lower it.

This is a boundary when the agent is a model that returns tool calls. It is NOT a
sandbox: an agent that can run its own code in this process can go around it.
"""
from __future__ import annotations

import hashlib
import hmac
import inspect
import json
import os
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from .ledger import Ledger, LedgerError, canonical
from .principles import verify_integrity
from .risk import RiskTier, classify

DONE, PENDING, BLOCKED, FAILED = "done", "pending", "blocked", "failed"
MAX_WRONG_PASSPHRASES = 5
_ROUNDS = 600_000


class ApprovalError(Exception):
    """The approval was not accepted. Nothing was executed."""


@dataclass(frozen=True)
class Approver:
    """A person who may approve requests up to `max_tier`."""
    name: str
    max_tier: RiskTier
    salt: bytes = field(repr=False)
    digest: bytes = field(repr=False)

    @classmethod
    def create(cls, name: str, passphrase: str,
               max_tier: RiskTier = RiskTier.HIGH) -> "Approver":
        if len(passphrase) < 12:
            raise ValueError("use a passphrase of at least 12 characters")
        salt = os.urandom(16)
        return cls(name, RiskTier(max_tier), salt, cls._derive(passphrase, salt))

    @staticmethod
    def _derive(passphrase: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", passphrase.encode(), salt, _ROUNDS)

    def accepts(self, passphrase: str) -> bool:
        return hmac.compare_digest(self._derive(passphrase, self.salt), self.digest)


@dataclass
class Result:
    status: str                    # done | pending | blocked | failed
    tier: str = ""
    reason: str = ""
    value: Any = None
    request_id: str | None = None


@dataclass
class _Tool:
    run: Callable
    tier: RiskTier
    scan: bool


@dataclass
class _Request:
    id: str
    agent: str
    tool: str
    arguments: str                 # canonical JSON, frozen when requested
    tier: RiskTier
    expires: float
    wrong: int = 0


class Gate:
    def __init__(self, ledger: Ledger, approvers: list[Approver] | None = None, *,
                 expires_after: float = 900, log_arguments: bool = False) -> None:
        self.ledger = ledger
        self._approvers = {a.name: a for a in approvers or []}
        self._expires_after = expires_after
        self._log_arguments = log_arguments
        self._tools: dict[str, _Tool] = {}
        self._requests: dict[str, _Request] = {}
        self._lock = threading.Lock()

    # ── Setup ────────────────────────────────────────────────
    def tool(self, tier: RiskTier, *, name: str | None = None, scan: bool = True):
        """Register a function as a tool. `scan=False` skips the keyword check."""
        def register(fn: Callable) -> Callable:
            key = name or fn.__name__
            if key in self._tools:
                raise ValueError(f"tool already registered: {key}")
            if inspect.iscoroutinefunction(fn):
                raise TypeError("async tools are not supported; wrap it in a normal function")
            self._tools[key] = _Tool(fn, RiskTier(tier), scan)
            return fn
        return register

    def session(self, agent: str) -> "Session":
        """What you give an agent: it can request, but cannot approve."""
        if agent in self._approvers:
            raise ValueError("an agent cannot share a name with an approver")
        return Session(self, agent)

    # ── The agent's side ─────────────────────────────────────
    def _call(self, agent: str, tool_name: str, arguments: dict) -> Result:
        tool = self._tools.get(tool_name)
        if tool is None:
            self.ledger.append("refused", agent=agent, tool=str(tool_name)[:200],
                               reason="unknown tool")
            return Result(BLOCKED, reason=f"unknown tool: {tool_name}")
        try:
            frozen = canonical(arguments)
            frozen.encode()
            inspect.signature(tool.run).bind(**json.loads(frozen))
        except (TypeError, ValueError) as e:
            self.ledger.append("refused", agent=agent, tool=tool_name,
                               reason="invalid arguments")
            return Result(BLOCKED, tool.tier.name, f"invalid arguments: {e}")

        tier, reason = tool.tier, "set by the tool"
        if tool.scan:
            found, why = _scan(json.loads(frozen))
            if found > tier:
                tier, reason = found, f"raised by the arguments ({why})"
        request = _Request("REQ-" + secrets.token_hex(8), agent, tool_name, frozen,
                           tier, time.time() + self._expires_after)

        if not verify_integrity():
            self._log("blocked", request, reason="constitution integrity check failed")
            return Result(BLOCKED, tier.name, "constitution integrity check failed")
        if tier is RiskTier.PROHIBITED:
            self._log("blocked", request, reason=reason)
            return Result(BLOCKED, tier.name, reason)
        if tier is RiskTier.LOW:
            return self._execute(request, approved_by=None)
        self._log("pending", request, reason=reason)
        with self._lock:
            now = time.time()
            self._requests = {k: r for k, r in self._requests.items() if r.expires > now}
            self._requests[request.id] = request
        return Result(PENDING, tier.name, reason, request_id=request.id)

    # ── The human's side ─────────────────────────────────────
    def pending(self) -> list[dict]:
        """Requests waiting for a human, with the exact arguments that will run."""
        now = time.time()
        with self._lock:
            return [{"id": r.id, "agent": r.agent, "tool": r.tool,
                     "arguments": json.loads(r.arguments), "tier": r.tier.name,
                     "expires_in": int(r.expires - now)}
                    for r in self._requests.values() if r.expires > now]

    def approve(self, request_id: str, by: str, passphrase: str) -> Result:
        """Approve one request once, and run exactly what was requested."""
        request = self._authorize(request_id, by, passphrase, need_tier=True)
        if not verify_integrity():
            self._log("blocked", request, reason="constitution integrity check failed")
            return Result(BLOCKED, request.tier.name, "constitution integrity check failed")
        return self._execute(request, approved_by=by)

    def reject(self, request_id: str, by: str, passphrase: str) -> Result:
        request = self._authorize(request_id, by, passphrase, need_tier=False)
        self._log("rejected", request, by=by)
        return Result(BLOCKED, request.tier.name, f"rejected by {by}",
                      request_id=request.id)

    def _authorize(self, request_id, by, passphrase, *, need_tier) -> _Request:
        approver = self._approvers.get(by)
        valid = approver is not None and approver.accepts(passphrase)
        with self._lock:
            request = self._requests.get(request_id)
            if request is None:
                raise ApprovalError("no such request, or it was already used")
            if time.time() >= request.expires:
                del self._requests[request_id]
                outcome, error = "expired", "the request has expired"
            elif not valid:
                request.wrong += 1
                outcome, error = "approval_denied", "unknown approver or wrong passphrase"
                if request.wrong >= MAX_WRONG_PASSPHRASES:
                    del self._requests[request_id]
                    error += "; too many attempts, request cancelled"
            elif need_tier and approver.max_tier < request.tier:
                outcome, error = "approval_denied", f"{by} may not approve {request.tier.name}"
            else:
                del self._requests[request_id]      # one use only
                return request
        self._log(outcome, request, reason=error)
        raise ApprovalError(error)

    # ── Execution ────────────────────────────────────────────
    def _execute(self, request: _Request, approved_by: str | None) -> Result:
        # Logged first: if this write fails, it raises and the tool never runs.
        self._log("started", request, approved_by=approved_by)
        try:
            value = self._tools[request.tool].run(**json.loads(request.arguments))
        except Exception as e:
            self._log_outcome("failed", request, error=type(e).__name__)
            return Result(FAILED, request.tier.name, f"{type(e).__name__}: {e}",
                          request_id=request.id)
        self._log_outcome("done", request)
        return Result(DONE, request.tier.name, "executed", value, request.id)

    def _log_outcome(self, event: str, r: _Request, **extra) -> None:
        try:
            self._log(event, r, **extra)
        except LedgerError as e:
            raise LedgerError(f"{r.tool} RAN ({event}), but the outcome was not logged") from e

    def _log(self, event: str, r: _Request, **extra) -> None:
        shown = ({"arguments": json.loads(r.arguments)} if self._log_arguments else
                 {"arguments_sha256": hashlib.sha256(r.arguments.encode()).hexdigest()})
        self.ledger.append(event, request=r.id, agent=r.agent, tool=r.tool,
                           tier=r.tier.name, **shown, **extra)


class Session:
    """The only object an agent needs."""

    def __init__(self, gate: Gate, agent: str) -> None:
        self._gate, self.agent = gate, agent

    def call(self, tool: str, /, **arguments) -> Result:
        return self._gate._call(self.agent, tool, arguments)


def _scan(value) -> tuple[RiskTier, str]:
    """Highest tier found in any text inside the arguments."""
    if isinstance(value, str):
        return classify(value, unknown=RiskTier.LOW)
    if isinstance(value, dict):
        value = [*value.keys(), *value.values()]
    if isinstance(value, list):
        return max((_scan(v) for v in value), key=lambda x: x[0],
                   default=(RiskTier.LOW, ""))
    return RiskTier.LOW, ""
