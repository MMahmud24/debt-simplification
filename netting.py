from decimal import Decimal

def to_cents(s):
    return int((Decimal(s) * 100).to_integral_value())

def shares_equal(total, participants):
    count = len(participants)
    base = total // count
    leftover = total % count

    shares = {}
    for i in range(count):
        person = participants[i]
        shares[person] = base
        if i < leftover:
            shares[person] += 1
    return shares

def shares_percent(total, percents):
    points = {}
    for person in percents:
        points[person] = to_cents(percents[person])
    total_points = sum(points.values())

    shares = {}
    remainders = []
    position = 0
    for person in points:
        shares[person] = total * points[person] // total_points
        remainder = total * points[person] % total_points
        remainders.append((-remainder, position, person))
        position += 1

    leftover = total - sum(shares.values())
    remainders.sort()
    for i in range(leftover):
        person = remainders[i][2]
        shares[person] += 1
    return shares

def shares_exact(total, amounts):
    shares = {}
    for person in amounts:
        shares[person] = to_cents(amounts[person])

    if sum(shares.values()) != total:
        raise ValueError(f"exact split does not sum to the amount: {shares}")
    return shares

def get_shares(expense):
    total = to_cents(expense["amount"])
    split = expense["split"]

    if split["type"] == "equal":
        shares = shares_equal(total, split["participants"])
    elif split["type"] == "percent":
        shares = shares_percent(total, split["percents"])
    elif split["type"] == "exact":
        shares = shares_exact(total, split["amounts"])
    else:
        raise ValueError(f"unknown split type: {split['type']!r}")

    return total, shares

def net_balances(expenses):
    balances = {}
    for expense in expenses:
        total, shares = get_shares(expense)

        payer = expense["payer"]
        if payer not in balances:
            balances[payer] = 0
        balances[payer] += total

        for person in shares:
            if person not in balances:
                balances[person] = 0
            balances[person] -= shares[person]
    return balances
