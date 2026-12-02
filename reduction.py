"""Opposite-pair reduction: cancel balances that are exact opposites (+x / -x).

One pass with a hash map from |debt| -> debtors owing exactly that amount.
For each creditor, look up the same amount in O(1). O(N) overall.

Why it is safe: a {+x, -x} pair is a zero-sum group of size 2, which needs
at least 1 payment, so settling it with exactly 1 is optimal. Removing a
zero-sum group leaves an independent subproblem, and the minimum total is
(people - number of zero-sum groups), so each cancelled pair is a gain.
"""

from collections import defaultdict


def reduce_opposite_pairs(balances):
    """balances: {person: cents} summing to zero.

    Returns (payments, remaining):
      payments  - list of (debtor, creditor, cents), one per cancelled pair
      remaining - {person: cents} for everyone still unsettled (nonzero)
    """
    debtors = defaultdict(list)  # |amount| -> [debtors]
    for person, b in balances.items():
        if b < 0:
            debtors[-b].append(person)

    payments, remaining = [], {}
    for person, b in balances.items():
        if b > 0:
            if debtors.get(b):
                payments.append((debtors[b].pop(), person, b))
            else:
                remaining[person] = b

    for amount, people in debtors.items():
        for person in people:
            remaining[person] = -amount

    return payments, remaining
