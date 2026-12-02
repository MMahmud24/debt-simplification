"""Hash-map netting: turn a list of expenses into one net balance per person.

The payer is credited the full amount and each participant is debited their
share. Balances are integer cents; positive = is owed money, negative = owes.
Runs in O(total participants across all expenses) with a dict of balances.
"""

from collections import defaultdict
from decimal import Decimal


def to_cents(s):
    """'84.50' -> 8450"""
    return int((Decimal(s) * 100).to_integral_value())


def shares_equal(total, participants):
    # leftover cents go to the first participants so the shares sum exactly
    base, rem = divmod(total, len(participants))
    return {p: base + (1 if i < rem else 0) for i, p in enumerate(participants)}


def shares_percent(total, percents):
    pts = {p: to_cents(v) for p, v in percents.items()}
    denom = sum(pts.values())
    shares = {p: total * v // denom for p, v in pts.items()}
    leftover = total - sum(shares.values())
    # largest remainder gets the leftover cents
    for p in sorted(pts, key=lambda p: -((total * pts[p]) % denom))[:leftover]:
        shares[p] += 1
    return shares


def shares_exact(total, amounts):
    shares = {p: to_cents(v) for p, v in amounts.items()}
    if sum(shares.values()) != total:
        raise ValueError(f"exact split does not sum to the amount: {shares}")
    return shares


def get_shares(expense):
    total = to_cents(expense["amount"])
    split = expense["split"]
    if split["type"] == "equal":
        return total, shares_equal(total, split["participants"])
    if split["type"] == "percent":
        return total, shares_percent(total, split["percents"])
    if split["type"] == "exact":
        return total, shares_exact(total, split["amounts"])
    raise ValueError(f"unknown split type: {split['type']!r}")


def net_balances(expenses):
    """Returns {person: balance_in_cents}; balances sum to zero."""
    balance = defaultdict(int)
    for e in expenses:
        total, shares = get_shares(e)
        balance[e["payer"]] += total
        for person, share in shares.items():
            balance[person] -= share
    return dict(balance)
