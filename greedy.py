import heapq

def make_heaps(balances):
    creditors = []
    debtors = []
    for person in balances:
        amount = balances[person]
        if amount > 0:
            creditors.append((-amount, person))
        elif amount < 0:
            debtors.append((amount, person))
    heapq.heapify(creditors)
    heapq.heapify(debtors)
    return creditors, debtors

def pay_largest(creditors, debtors, payments):
    credit, creditor = heapq.heappop(creditors)
    debt, debtor = heapq.heappop(debtors)
    credit = -credit
    debt = -debt

    amount = min(credit, debt)
    payments.append((debtor, creditor, amount))

    if credit > amount:
        heapq.heappush(creditors, (-(credit - amount), creditor))
    if debt > amount:
        heapq.heappush(debtors, (-(debt - amount), debtor))

def greedy_settle(balances):
    creditors, debtors = make_heaps(balances)
    payments = []
    while creditors and debtors:
        pay_largest(creditors, debtors, payments)
    return payments
