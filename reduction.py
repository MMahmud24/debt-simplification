def reduce_opposite_pairs(balances):
    debtors = {}
    for person in balances:
        amount = balances[person]
        if amount < 0:
            owed = -amount
            if owed not in debtors:
                debtors[owed] = []
            debtors[owed].append(person)

    payments = []
    remaining = {}
    for person in balances:
        amount = balances[person]
        if amount > 0:
            if amount in debtors and len(debtors[amount]) > 0:
                debtor = debtors[amount].pop()
                payments.append((debtor, person, amount))
            else:
                remaining[person] = amount

    for owed in debtors:
        for person in debtors[owed]:
            remaining[person] = -owed

    return payments, remaining
