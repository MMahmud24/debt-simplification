"""Greedy settlement with two max-heaps.

Repeatedly take the largest debtor and the largest creditor; the debtor pays
the creditor min(debt, credit). That settles at least one of the two, and any
leftover goes back on its heap. Each payment settles at least one person and
the last payment settles two, so it makes at most N-1 payments for N people.
Runs in O(N log N). Not always optimal (it ignores zero-sum subgroups), which
is what the reduction step and bitmask DP are for.
"""

import heapq


def greedy_settle(balances):
    """balances: {person: cents} summing to zero.

    Returns a list of payments (debtor, creditor, cents).
    """
    # heapq is a min-heap, so store negated amounts to get max-heaps.
    # Ties break on name so results are deterministic.
    creditors = [(-b, p) for p, b in balances.items() if b > 0]
    debtors = [(b, p) for p, b in balances.items() if b < 0]  # b is already negative
    heapq.heapify(creditors)
    heapq.heapify(debtors)

    payments = []
    while creditors and debtors:
        neg_credit, creditor = heapq.heappop(creditors)
        neg_debt, debtor = heapq.heappop(debtors)
        credit, debt = -neg_credit, -neg_debt
        pay = min(credit, debt)
        payments.append((debtor, creditor, pay))
        if credit > pay:
            heapq.heappush(creditors, (-(credit - pay), creditor))
        if debt > pay:
            heapq.heappush(debtors, (-(debt - pay), debtor))
    return payments
