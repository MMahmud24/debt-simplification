import random

from dp import dp_settle, hybrid_settle
from generator import generate
from greedy import greedy_settle
from netting import net_balances
from reduction import reduce_opposite_pairs

def verify_settlement(balances, payments):
    left = dict(balances)
    for debtor, creditor, cents in payments:
        assert cents > 0, f"non-positive payment: {(debtor, creditor, cents)}"
        assert debtor != creditor, f"self-payment: {debtor}"
        left[debtor] = left.get(debtor, 0) + cents
        left[creditor] = left.get(creditor, 0) - cents

    for person in left:
        assert left[person] == 0, f"{person} left with {left[person]} cents"

def most_zero_groups(values, start, used):
    n = len(values)
    while start < n and used[start]:
        start += 1
    if start == n:
        return 0

    others = []
    for i in range(start + 1, n):
        if not used[i]:
            others.append(i)

    best = 1
    for mask in range(1, 1 << len(others)):
        total = values[start]
        group = [start]
        for j in range(len(others)):
            if mask & (1 << j):
                total += values[others[j]]
                group.append(others[j])

        if total == 0:
            for i in group:
                used[i] = True
            best = max(best, 1 + most_zero_groups(values, start + 1, used))
            for i in group:
                used[i] = False
    return best

def oracle_min_payments(balances):
    values = []
    for amount in balances.values():
        if amount != 0:
            values.append(amount)

    used = [False] * len(values)
    return len(values) - most_zero_groups(values, 0, used)

def reduce_then_greedy(balances):
    pairs, remaining = reduce_opposite_pairs(balances)
    return pairs + greedy_settle(remaining)

def make_balances(values):
    balances = {}
    for i in range(len(values)):
        balances[f"p{i}"] = values[i]
    return balances

def test_edge_cases():
    for settle in (greedy_settle, dp_settle, hybrid_settle):
        assert settle({}) == []
        assert settle({"a": 0, "b": 0}) == []

        payments = settle({"a": 500, "b": -500})
        assert len(payments) == 1
        verify_settlement({"a": 500, "b": -500}, payments)

        balances = {"a": 0, "b": 250, "c": -250, "d": 0}
        payments = settle(balances)
        assert len(payments) == 1
        verify_settlement(balances, payments)

def test_greedy_suboptimal_cases():
    cases = [
        ({"a": 10, "b": -6, "c": -4, "d": 7, "e": 2, "f": -9}, 4),
        ({"a1": 100, "a2": -51, "a3": -49, "b1": 70, "b2": 25, "b3": -95, "c1": 60, "c2": 22, "c3": -82}, 6),
        ({"x": 20, "y": -20, "a": 10, "b": -6, "c": -4, "d": 7, "e": 2, "f": -9}, 5),
    ]

    for balances, optimal in cases:
        greedy = greedy_settle(balances)
        reduced = reduce_then_greedy(balances)
        exact = dp_settle(balances)
        hybrid = hybrid_settle(balances)

        for payments in (greedy, reduced, exact, hybrid):
            verify_settlement(balances, payments)

        assert len(exact) == optimal
        assert len(hybrid) == optimal
        assert len(exact) < len(greedy)
        assert len(exact) < len(reduced)

def test_against_oracle():
    rng = random.Random(123)
    for trial in range(40):
        n = rng.randint(4, 8)
        values = []
        for i in range(n - 1):
            values.append(rng.randint(-10, 10))
        values.append(-sum(values))
        balances = make_balances(values)

        optimal = oracle_min_payments(balances)
        exact = dp_settle(balances)
        hybrid = hybrid_settle(balances)
        greedy = greedy_settle(balances)

        verify_settlement(balances, exact)
        verify_settlement(balances, hybrid)
        assert len(exact) == optimal, f"trial {trial}: DP={len(exact)} != oracle={optimal}"
        assert len(hybrid) == optimal, f"trial {trial}: hybrid={len(hybrid)} != oracle={optimal}"
        assert optimal <= len(greedy)

def test_randomized_trips_and_hybrid():
    for people in (3, 5, 6, 8, 10, 12):
        for seed in range(5):
            expenses = generate(people, people * 5, seed=seed)
            balances = net_balances(expenses)
            assert sum(balances.values()) == 0

            pairs, remaining = reduce_opposite_pairs(balances)
            greedy = greedy_settle(balances)
            reduced = reduce_then_greedy(balances)
            exact = dp_settle(balances)
            hybrid = hybrid_settle(balances)
            hybrid_small = hybrid_settle(balances, dp_limit=4)

            for payments in (greedy, reduced, exact, hybrid, hybrid_small):
                verify_settlement(balances, payments)

            assert len(exact) <= len(greedy)
            assert len(exact) <= len(reduced)
            if len(remaining) <= 14:
                assert len(hybrid) == len(exact)

def test_hybrid_limits():
    rng = random.Random(99)
    values = []
    for i in range(9):
        values.append(rng.randint(100, 999))
    values.append(-sum(values))
    balances = make_balances(values)

    assert len(hybrid_settle(balances, dp_limit=0)) == len(reduce_then_greedy(balances))

    for limit in (0, 4, 6, 14):
        payments = hybrid_settle(balances, dp_limit=limit)
        verify_settlement(balances, payments)

if __name__ == "__main__":
    test_edge_cases()
    test_greedy_suboptimal_cases()
    test_against_oracle()
    test_randomized_trips_and_hybrid()
    test_hybrid_limits()
    print("All correctness tests passed.")
