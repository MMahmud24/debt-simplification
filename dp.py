"""Exact bitmask DP settlement and hybrid reduction + greedy + DP pipeline.

Bitmask DP partitions nonzero balances into the maximum number of disjoint
zero-sum groups in O(n * 2^n) time, achieving the minimum number of payments
(n - max_groups). The hybrid pipeline cancels opposite pairs first, shrinks
large instances down to dp_limit with greedy steps, and finishes with DP.
"""

import heapq

from reduction import reduce_opposite_pairs


# (Eric): Find the minimum-payment settlement via O(n * 2^n) bitmask DP over zero-sum groups.
def dp_settle(balances):
    """balances: {person: cents} summing to zero.

    Returns a minimum-length list of payments (debtor, creditor, cents).
    """
    people = [(p, b) for p, b in balances.items() if b != 0]
    n = len(people)
    if n == 0:
        return []
    if sum(b for _, b in people) != 0:
        raise ValueError("balances must sum to zero")

    amounts = [b for _, b in people]
    size = 1 << n
    sub_sum = [0] * size
    for mask in range(1, size):
        lsb = mask & -mask
        sub_sum[mask] = sub_sum[mask ^ lsb] + amounts[lsb.bit_length() - 1]

    # dp[mask] = max completed zero-sum groups along any single-bit build-up of mask
    dp = [0] * size
    for mask in range(1, size):
        best = 0
        rem = mask
        while rem:
            lsb = rem & -rem
            cand = dp[mask ^ lsb]
            if cand > best:
                best = cand
            rem ^= lsb
        dp[mask] = best + (sub_sum[mask] == 0)

    # Reconstruct the zero-sum groups from full mask down to 0
    groups, group = [], []
    cur = size - 1
    while cur:
        target = dp[cur] - (sub_sum[cur] == 0)
        rem = cur
        while rem:
            lsb = rem & -rem
            if dp[cur ^ lsb] == target:
                group.append(lsb.bit_length() - 1)
                cur ^= lsb
                break
            rem ^= lsb
        if sub_sum[cur] == 0:
            groups.append(group)
            group = []

    # Settle each minimal zero-sum group independently in |g| - 1 payments
    payments = []
    for g in groups:
        debtors = [[people[i][0], -people[i][1]] for i in g if people[i][1] < 0]
        creditors = [[people[i][0], people[i][1]] for i in g if people[i][1] > 0]
        di = ci = 0
        while di < len(debtors) and ci < len(creditors):
            pay = min(debtors[di][1], creditors[ci][1])
            payments.append((debtors[di][0], creditors[ci][0], pay))
            debtors[di][1] -= pay
            creditors[ci][1] -= pay
            if debtors[di][1] == 0:
                di += 1
            if creditors[ci][1] == 0:
                ci += 1
    return payments


# (Eric): Combine opposite-pair reduction, greedy shrinkage down to dp_limit, and exact DP.
def hybrid_settle(balances, dp_limit=14):
    """balances: {person: cents} summing to zero.

    Cancels opposite pairs first, uses max-heap greedy steps until at most
    dp_limit unsettled people remain, then solves the remainder with bitmask DP.
    """
    payments, remaining = reduce_opposite_pairs(balances)
    if len(remaining) <= dp_limit:
        return payments + dp_settle(remaining)

    creditors = [(-b, p) for p, b in remaining.items() if b > 0]
    debtors = [(b, p) for p, b in remaining.items() if b < 0]
    heapq.heapify(creditors)
    heapq.heapify(debtors)

    while len(creditors) + len(debtors) > dp_limit and creditors and debtors:
        neg_credit, creditor = heapq.heappop(creditors)
        neg_debt, debtor = heapq.heappop(debtors)
        credit, debt = -neg_credit, -neg_debt
        pay = min(credit, debt)
        payments.append((debtor, creditor, pay))
        if credit > pay:
            heapq.heappush(creditors, (-(credit - pay), creditor))
        if debt > pay:
            heapq.heappush(debtors, (-(debt - pay), debtor))

    leftover = {p: -neg_c for neg_c, p in creditors}
    for neg_d, p in debtors:
        leftover[p] = neg_d
    return payments + dp_settle(leftover)
