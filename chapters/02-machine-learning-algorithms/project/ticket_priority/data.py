"""Banking77: 13,083 customer service queries for a bank, labelled with 77 topics.

The first call downloads two CSV files (1.1 MB) to data/, which git ignores.
Casanueva et al. 2020, https://arxiv.org/abs/2003.04807, licence CC BY 4.0.
"""

import csv
import hashlib
import random
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
URL = ("https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/master/"
       "banking_data/")
SHA256 = {
    "train": "b06e26ac675513959a63135f11b94ea7786ed02da65db93a5650d8838cbc664b",
    "test": "d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d",
}
# The dataset has topics and no priorities. These two lists are our decision, and
# every topic that isn't on them is a question, so it's low.
HIGH = set("""
    compromised_card lost_or_stolen_card lost_or_stolen_phone cancel_transfer
    card_payment_not_recognised cash_withdrawal_not_recognised
    direct_debit_payment_not_recognised
""".split())
NORMAL = set("""
    Refund_not_showing_up balance_not_updated_after_bank_transfer
    balance_not_updated_after_cheque_or_cash_deposit beneficiary_not_allowed
    card_arrival card_not_working card_payment_fee_charged
    card_payment_wrong_exchange_rate card_swallowed cash_withdrawal_charge
    contactless_not_working declined_card_payment declined_cash_withdrawal
    declined_transfer extra_charge_on_statement failed_transfer passcode_forgotten
    pending_card_payment pending_cash_withdrawal pending_top_up pending_transfer
    pin_blocked request_refund reverted_card_payment? top_up_failed top_up_reverted
    transaction_charged_twice transfer_fee_charged
    transfer_not_received_by_recipient unable_to_verify_identity
    virtual_card_not_working wrong_amount_of_cash_received
    wrong_exchange_rate_for_cash_withdrawal
""".split())


def priority(topic):
    return "high" if topic in HIGH else "normal" if topic in NORMAL else "low"


def fetch(name):
    path = DATA / f"banking77_{name}.csv"
    if not path.exists():
        DATA.mkdir(exist_ok=True)
        urllib.request.urlretrieve(f"{URL}{name}.csv", path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256[name]:
        raise SystemExit(f"{path} is not the file this project was tested with")
    return path


def load(name):
    """(text, priority) pairs in a fixed random order. The files are sorted by topic."""
    with fetch(name).open(newline="", encoding="utf-8") as f:
        rows = [(r["text"].strip(), priority(r["category"])) for r in csv.DictReader(f)]
    random.Random(0).shuffle(rows)
    return rows
