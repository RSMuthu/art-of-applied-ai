"""From a mail to the ledger: read, check, ask a person if needed, post once."""

import hashlib
import os
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
FOLDER = Path(os.getenv("INVOICE_DATA", "data"))
LIMIT = float(os.getenv("INVOICE_LIMIT", "1000"))  # above it, a person decides
APPROVERS = os.getenv("INVOICE_APPROVERS", "marek,camille,jonas").split(",")
WAIT = timedelta(days=2)                           # then the next one is asked


class Invoice(BaseModel):
    supplier: str
    number: str
    net: float
    vat: float
    total: float
    iban: str


class State(TypedDict, total=False):
    mail: str
    invoice: dict
    problems: list[str]
    tries: int
    decision: dict
    result: str


def flat(text):
    return re.sub(r"\s", "", text).upper()


def iban_ok(iban):
    if not (iban.isalnum() and iban.isascii() and 15 <= len(iban) <= 34):
        return False
    return int("".join(str(int(c, 36)) for c in iban[4:] + iban[:4])) % 97 == 1


def ledger():
    FOLDER.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(FOLDER / "ledger.db")
    db.execute("CREATE TABLE IF NOT EXISTS payments (supplier_iban TEXT, number TEXT, "
               "total REAL, approved_by TEXT, PRIMARY KEY (supplier_iban, number))")
    db.execute("CREATE TABLE IF NOT EXISTS suppliers (iban TEXT PRIMARY KEY)")
    return db


def run_id(mail):
    """The same mail always gets the same id, so sending it twice starts one run."""
    return hashlib.sha256(mail.strip().encode()).hexdigest()[:12]


def read(state):
    hint = "".join(f"\n- {p}" for p in state.get("problems", []))
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=300, timeout=120, num_ctx=4096,
        response_format=Invoice, messages=[{"role": "user", "content":
            f"{state['mail']}\n\nWrite down the supplier, the invoice number, the net "
            "amount, the VAT, the invoice total and the IBAN."
            + (f"\nLast time you got this wrong:{hint}" if hint else "")}])
    invoice = Invoice.model_validate_json(reply.choices[0].message.content)
    return {"invoice": invoice.model_dump() | {"iban": flat(invoice.iban)},
            "tries": state.get("tries", 0) + 1}


def check(state):
    """The gate. No model in here."""
    i, found = state["invoice"], []
    if round(i["net"] + i["vat"] - i["total"], 2) != 0 or i["total"] <= 0:
        found.append(f"net {i['net']} + VAT {i['vat']} isn't {i['total']}")
    if not i["number"] or i["number"] not in state["mail"]:
        found.append(f"there's no number {i['number']!r} in the mail")
    if not iban_ok(i["iban"]) or i["iban"] not in flat(state["mail"]):
        found.append(f"the IBAN {i['iban']} is wrong, or not in the mail")
    return {"problems": found}


def after_check(state):
    if state["problems"]:
        return "read" if state["tries"] < 2 else "person"
    with ledger() as db:
        known = db.execute("SELECT 1 FROM suppliers WHERE iban = ?",
                           (state["invoice"]["iban"],)).fetchone()
    small = state["invoice"]["total"] <= LIMIT
    return "post" if small and known else "person"  # a new account is never small


def person(state):
    return {"decision": interrupt({
        "invoice": state["invoice"], "problems": state["problems"],
        "since": datetime.now(timezone.utc).isoformat()})}


def post(state):
    """The key of the table makes sure that nobody is paid twice."""
    i = state["invoice"]
    who = state.get("decision", {}).get("who", "rule")
    with ledger() as db:
        new = db.execute(
            "INSERT INTO payments VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING",
            (i["iban"], i["number"], i["total"], who)).rowcount
        db.execute("INSERT OR IGNORE INTO suppliers VALUES (?)", (i["iban"],))
    return {"result": f"posted, approved by {who}" if new else "already posted"}


def after_person(state):
    ok = state["decision"]["ok"] and not state["problems"]
    return "post" if ok else "reject"  # nobody can approve a sum that doesn't add up


def reject(state):
    return {"result": "rejected"}


def build(saver):
    graph = StateGraph(State)
    for step in (read, check, person, post, reject):
        graph.add_node(step.__name__, step)
    graph.add_edge(START, "read")
    graph.add_edge("read", "check")
    graph.add_conditional_edges("check", after_check, ["read", "person", "post"])
    graph.add_conditional_edges("person", after_person, ["post", "reject"])
    graph.add_edge("post", END)
    graph.add_edge("reject", END)
    return graph.compile(checkpointer=saver)


def whose_turn(since, now=None):
    """Who has to decide now? After two days without an answer it's the next one."""
    late = (now or datetime.now(timezone.utc)) - datetime.fromisoformat(since)
    return APPROVERS[min(int(late / WAIT), len(APPROVERS) - 1)]
