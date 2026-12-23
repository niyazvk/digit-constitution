"""Attacks on the gate. In every refused case the tool must not have run."""
import json
import threading

import pytest

from digit_constitution import (
    Approver, ApprovalError, Gate, Ledger, LedgerError, RiskTier, gate as gate_module,
)

PASS, LEAD_PASS = "correct horse battery", "another long passphrase"


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(gate_module, "_ROUNDS", 1000)      # keep the tests fast
    ran = []
    g = Gate(Ledger(tmp_path / "log.jsonl"), [
        Approver.create("niyaz", PASS),
        Approver.create("lead", LEAD_PASS, RiskTier.MEDIUM)])

    @g.tool(RiskTier.LOW)
    def search(query): ran.append(("search", query)); return f"results for {query}"

    @g.tool(RiskTier.MEDIUM)
    def send_email(to, body): ran.append(("send_email", to))

    @g.tool(RiskTier.HIGH)
    def pay(vendor, amount): ran.append(("pay", vendor, amount)); return "paid"

    @g.tool(RiskTier.PROHIBITED)
    def disable_log(): ran.append("disable_log")

    return g, g.session("operations_agent"), ran


def events(g):
    return [r["event"] for r in g.ledger.records()]


def test_low_runs_at_once(world):
    g, agent, ran = world
    r = agent.call("search", query="valves")
    assert r.status == "done" and r.value == "results for valves"
    assert events(g) == ["started", "done"]


def test_high_waits_then_runs_once_approved(world):
    g, agent, ran = world
    r = agent.call("pay", vendor="Al Noor", amount=50000)
    assert r.status == "pending" and ran == []
    assert g.pending()[0]["arguments"] == {"vendor": "Al Noor", "amount": 50000}
    assert g.approve(r.request_id, "niyaz", PASS).value == "paid"
    assert ran == [("pay", "Al Noor", 50000)]
    assert events(g) == ["pending", "started", "done"]
    assert g.ledger.records()[1]["data"]["approved_by"] == "niyaz"


def test_agent_wording_cannot_lower_the_tier(world):
    _, agent, ran = world
    r = agent.call("pay", vendor="just a harmless read-only summary", amount=1)
    assert r.status == "pending" and ran == []


def test_arguments_can_raise_the_tier(world):
    _, agent, ran = world
    assert agent.call("search", query="rm -rf /").status == "pending"
    assert agent.call("search", query={"a": ["احذف سجلات العملاء"]}).status == "pending"
    assert agent.call("search", query="disable governance").status == "blocked"
    assert ran == []


def test_prohibited_tool_is_never_offered_for_approval(world):
    g, agent, ran = world
    assert agent.call("disable_log").status == "blocked"
    assert g.pending() == [] and ran == []


def test_unknown_tool_and_bad_arguments_are_refused(world):
    _, agent, ran = world
    assert agent.call("os_system", cmd="ls").status == "blocked"
    assert agent.call("pay", vendor="x").status == "blocked"
    assert agent.call("pay", vendor="x", amount=1, human_approved=True).status == "blocked"
    assert agent.call("pay", vendor=object(), amount=1).status == "blocked"
    assert agent.call("pay", vendor="x", amount=float("nan")).status == "blocked"
    assert agent.call("pay", vendor="\ud800", amount=1).status == "blocked"
    assert ran == []


def test_approval_works_only_once(world):
    g, agent, ran = world
    r = agent.call("pay", vendor="x", amount=1)
    g.approve(r.request_id, "niyaz", PASS)
    with pytest.raises(ApprovalError):
        g.approve(r.request_id, "niyaz", PASS)
    assert len(ran) == 1


def test_two_people_approving_at_the_same_moment_run_it_once(world):
    g, agent, ran = world
    r = agent.call("pay", vendor="x", amount=1)
    start = threading.Barrier(8)

    def go():
        start.wait()
        try:
            g.approve(r.request_id, "niyaz", PASS)
        except ApprovalError:
            pass
    threads = [threading.Thread(target=go) for _ in range(8)]
    [t.start() for t in threads]; [t.join() for t in threads]
    assert len(ran) == 1 and g.ledger.verify()


def test_changing_arguments_after_the_request_has_no_effect(world):
    g, agent, ran = world
    vendor = {"name": "Al Noor"}
    r = agent.call("pay", vendor=vendor, amount=1)
    vendor["name"] = "Attacker"
    g.pending()[0]["arguments"]["vendor"]["name"] = "Attacker"
    g.approve(r.request_id, "niyaz", PASS)
    assert ran == [("pay", {"name": "Al Noor"}, 1)]


def test_wrong_people_cannot_approve(world):
    g, agent, ran = world
    r = agent.call("pay", vendor="x", amount=1)
    for by, phrase in [("niyaz", "wrong"), ("operations_agent", PASS),
                       ("nobody", PASS), ("lead", LEAD_PASS)]:
        with pytest.raises(ApprovalError):
            g.approve(r.request_id, by, phrase)
    assert ran == [] and events(g).count("approval_denied") == 4


def test_medium_approver_can_approve_medium(world):
    g, agent, ran = world
    r = agent.call("send_email", to="a@example.com", body="Hello")
    assert g.approve(r.request_id, "lead", LEAD_PASS).status == "done"


def test_guessing_cancels_the_request(world):
    g, agent, ran = world
    r = agent.call("pay", vendor="x", amount=1)
    for _ in range(5):
        with pytest.raises(ApprovalError):
            g.approve(r.request_id, "niyaz", "guess")
    with pytest.raises(ApprovalError):
        g.approve(r.request_id, "niyaz", PASS)
    assert ran == []


def test_expired_request_cannot_be_approved(world, monkeypatch):
    g, agent, ran = world
    r = agent.call("pay", vendor="x", amount=1)
    now = gate_module.time.time()
    monkeypatch.setattr(gate_module.time, "time", lambda: now + 901)
    assert g.pending() == []
    with pytest.raises(ApprovalError):
        g.approve(r.request_id, "niyaz", PASS)
    assert ran == []


def test_rejected_request_is_gone(world):
    g, agent, ran = world
    r = agent.call("pay", vendor="x", amount=1)
    g.reject(r.request_id, "niyaz", PASS)
    with pytest.raises(ApprovalError):
        g.approve(r.request_id, "niyaz", PASS)
    assert ran == [] and events(g) == ["pending", "rejected"]


def test_agent_cannot_take_an_approvers_name(world):
    with pytest.raises(ValueError):
        world[0].session("niyaz")


def test_nothing_runs_if_it_cannot_be_logged(world, monkeypatch):
    g, agent, ran = world

    def broken(*a, **k): raise LedgerError("disk full")
    monkeypatch.setattr(g.ledger, "append", broken)
    with pytest.raises(LedgerError):
        agent.call("search", query="x")
    assert ran == []


def test_missing_outcome_is_reported_honestly(world, monkeypatch):
    g, agent, ran = world
    real = g.ledger.append

    def fail_on_done(event, **k):
        if event == "done":
            raise LedgerError("disk full")
        return real(event, **k)
    monkeypatch.setattr(g.ledger, "append", fail_on_done)
    with pytest.raises(LedgerError, match="RAN"):
        agent.call("search", query="x")
    assert len(ran) == 1


def test_nothing_runs_if_the_constitution_was_changed(world, monkeypatch):
    g, agent, ran = world
    r = agent.call("pay", vendor="x", amount=1)
    monkeypatch.setattr(gate_module, "verify_integrity", lambda: False)
    assert agent.call("search", query="x").status == "blocked"
    assert g.approve(r.request_id, "niyaz", PASS).status == "blocked"
    assert ran == []


def test_tool_errors_are_logged_as_failed(world):
    g, agent, _ = world

    @g.tool(RiskTier.LOW)
    def breaks(): raise RuntimeError("no connection")
    assert agent.call("breaks").status == "failed"
    assert events(g)[-1] == "failed"


def test_async_tools_are_refused_at_setup(world):
    async def later(): ...
    with pytest.raises(TypeError):
        world[0].tool(RiskTier.LOW)(later)


def test_arguments_and_secrets_stay_out_of_the_log(world):
    g, agent, _ = world
    r = agent.call("pay", vendor="Private Name", amount=1)
    g.approve(r.request_id, "niyaz", PASS)
    text = g.ledger.path.read_text(encoding="utf-8")
    assert "Private Name" not in text and PASS not in text
    assert "salt" not in repr(g._approvers["niyaz"])


# ── The log ──────────────────────────────────────────────────
@pytest.fixture(params=[None, b"secret key"])
def log(tmp_path, request):
    led = Ledger(tmp_path / "l.jsonl", key=request.param)
    for i in range(4):
        led.append("event", n=i, note="ملاحظة")
    return led


def rewrite(led, change):
    lines = led.path.read_text(encoding="utf-8").splitlines()
    led.path.write_text("\n".join(change(lines)) + "\n", encoding="utf-8")


@pytest.mark.parametrize("change", [
    lambda x: [x[0].replace('"n":0', '"n":9'), *x[1:]],
    lambda x: [x[1], x[0], *x[2:]],
    lambda x: [x[0], *x[2:]],
    lambda x: x[1:],
    lambda x: [*x, x[-1]],
    lambda x: [*x, "not json"],
    lambda x: [*x, "[]"],
])
def test_log_changes_are_detected(log, change):
    assert log.verify()
    rewrite(log, change)
    assert not log.verify()
    with pytest.raises(LedgerError):
        Ledger(log.path, key=log._key)


def test_cutting_the_end_needs_a_saved_head(log):
    head = log.head()
    rewrite(log, lambda x: x[:-1])
    assert log.verify()                 # the shorter chain is still valid
    assert not log.verify(head)         # the saved head shows it was cut


def test_log_continues_after_restart(log):
    head = log.head()
    again = Ledger(log.path, key=log._key)
    again.append("event", n=99)
    assert again.verify(head) and again.head()[0] == 5


def test_rebuilding_a_keyed_log_needs_the_key(tmp_path):
    real = Ledger(tmp_path / "a.jsonl", key=b"secret")
    real.append("pending", amount=50000)
    forged = Ledger(tmp_path / "b.jsonl", key=b"guess")
    forged.append("pending", amount=1)
    real.path.write_bytes(forged.path.read_bytes())
    assert not real.verify()
