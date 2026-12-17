from greedy import make_heaps, pay_largest
from reduction import reduce_opposite_pairs

def get_subset_sums(amounts):
    size = 1 << len(amounts)
    sums = [0] * size
    for mask in range(1, size):
        lowest_bit = mask & -mask
        index = lowest_bit.bit_length() - 1
        sums[mask] = sums[mask ^ lowest_bit] + amounts[index]
    return sums

def count_groups(sums):
    size = len(sums)
    dp = [0] * size
    for mask in range(1, size):
        best = 0
        bits_left = mask
        while bits_left:
            lowest_bit = bits_left & -bits_left
            if dp[mask ^ lowest_bit] > best:
                best = dp[mask ^ lowest_bit]
            bits_left ^= lowest_bit

        if sums[mask] == 0:
            best += 1
        dp[mask] = best
    return dp

def find_groups(sums, dp):
    groups = []
    group = []
    mask = len(sums) - 1
    while mask:
        target = dp[mask]
        if sums[mask] == 0:
            target -= 1

        bits_left = mask
        while bits_left:
            lowest_bit = bits_left & -bits_left
            if dp[mask ^ lowest_bit] == target:
                group.append(lowest_bit.bit_length() - 1)
                mask ^= lowest_bit
                break
            bits_left ^= lowest_bit

        if sums[mask] == 0:
            groups.append(group)
            group = []
    return groups

def settle_group(group, names, amounts, payments):
    debtors = []
    creditors = []
    for i in group:
        if amounts[i] < 0:
            debtors.append([names[i], -amounts[i]])
        else:
            creditors.append([names[i], amounts[i]])

    d = 0
    c = 0
    while d < len(debtors) and c < len(creditors):
        amount = min(debtors[d][1], creditors[c][1])
        payments.append((debtors[d][0], creditors[c][0], amount))
        debtors[d][1] -= amount
        creditors[c][1] -= amount
        if debtors[d][1] == 0:
            d += 1
        if creditors[c][1] == 0:
            c += 1

def dp_settle(balances):
    names = []
    amounts = []
    for person in balances:
        if balances[person] != 0:
            names.append(person)
            amounts.append(balances[person])

    sums = get_subset_sums(amounts)
    dp = count_groups(sums)
    groups = find_groups(sums, dp)

    payments = []
    for group in groups:
        settle_group(group, names, amounts, payments)
    return payments

def hybrid_settle(balances, dp_limit=14):
    payments, remaining = reduce_opposite_pairs(balances)

    if len(remaining) <= dp_limit:
        return payments + dp_settle(remaining)

    creditors, debtors = make_heaps(remaining)
    while len(creditors) + len(debtors) > dp_limit:
        pay_largest(creditors, debtors, payments)

    leftover = {}
    for amount, person in creditors:
        leftover[person] = -amount
    for amount, person in debtors:
        leftover[person] = amount

    return payments + dp_settle(leftover)
