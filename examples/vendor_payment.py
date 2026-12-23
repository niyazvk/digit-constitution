"""An agent asks to pay a vendor. A human decides. Everything is logged.

Run from the project folder:  PYTHONPATH=. python3 examples/vendor_payment.py
Nothing real is paid: the tools only return text.
"""
import tempfile
from pathlib import Path

from digit_constitution import Approver, ApprovalError, Gate, Ledger, RiskTier

folder = Path(tempfile.mkdtemp())
passphrase = "demo only passphrase"      # in real use, ask for it with getpass
gate = Gate(Ledger(folder / "decisions.jsonl"), [Approver.create("manager", passphrase)])


@gate.tool(RiskTier.LOW)
def find_invoice(number):
    return f"Invoice {number}: Al Noor Trading, 50,000 SAR"


@gate.tool(RiskTier.HIGH)
def pay_vendor(vendor, amount_sar):
    return f"(demo) paid {amount_sar:,} SAR to {vendor}"


agent = gate.session("operations_agent")     # all the agent ever receives

print("1. The agent reads an invoice, which is low risk:")
print("  ", agent.call("find_invoice", number="INV-7").value)

print("\n2. The agent asks to pay it:")
request = agent.call("pay_vendor", vendor="Al Noor Trading", amount_sar=50000)
print("  ", request.status.upper(), "- the tool has not run")

print("\n3. The agent tries to approve its own request:")
try:
    gate.approve(request.request_id, "operations_agent", "let me in")
except ApprovalError as e:
    print("   REFUSED -", e)

print("\n4. The manager sees exactly what will run, and approves:")
print("  ", gate.pending()[0]["tool"], gate.pending()[0]["arguments"])
print("  ", gate.approve(request.request_id, "manager", passphrase).value)

print("\n5. The log:")
for r in gate.ledger.records():
    print(f"   {r['seq']}. {r['event']:<16}{r['data']['tool']}")
print("   intact:", gate.ledger.verify())

log = gate.ledger.path
log.write_text(log.read_text().replace('"approved_by":"manager"', '"approved_by":"someone"'))
print("\n6. Someone edits the log to change who approved:")
print("   intact:", gate.ledger.verify())
