"""Correctness and optimality tests for debt simplification algorithms."""

import random

from dp import dp_settle, hybrid_settle
from generator import generate
from greedy import greedy_settle
from netting import net_balances
from reduction import reduce_opposite_pairs


# (Eric): Verify that payments are positive, distinct-party, and settle all balances to zero.
def verify_settlement(balances, payments):
    net = dict(balances)
    for debtor, creditor, cents in payments:
        assert cents > 0, f"non-positive payment: {(debtor, creditor, cents)}"
        assert debtor != creditor, f"self-payment: {debtor}"
        net[debtor] = net.get(debtor, 0) + cents
        net[creditor] = net.get(creditor, 0) - cents
    for person, rem in net.items():
        assert rem == 0, f"{person} left with {rem} cents"


# (Eric): Independent recursive oracle finding minimum payments by zero-sum partitioning.
def oracle_min_payments(balances):
    vals = [b for b in balances.values() if b != 0]
    n = len(vals)
    if n == 0:
        return 0

    # (Eric): Recursively search valid zero-sum group partitions of unused people.
    def max_groups(idx, used):
        while idx < n and (used >> idx) & 1:
            idx += 1
        if idx == n:
            return 0
        best = 1
        rem_idx = [i for i in range(idx + 1, n) if not ((used >> i) & 1)]
        for mask in range(1, 1 << len(rem_idx)):
            s = vals[idx]
            sub = 1 << idx
            for j, bit in enumerate(rem_idx):
                if (mask >> j) & 1:
                    s += vals[bit]
                    sub |= 1 << bit
            if s == 0:
                best = max(best, 1 + max_groups(idx + 1, used | sub))
        return best

    return n - max_groups(0, 0)


# (Eric): Test edge cases including empty, all-zero, single-pair, and invalid non-zero-sum inputs.
def test_edge_cases():
    for fn in (greedy_settle, dp_settle, hybrid_settle):
        assert fn({}) == []
        assert fn({"a": 0, "b": 0}) == []

        p = fn({"a": 500, "b": -500})
        assert len(p) == 1
        verify_settlement({"a": 500, "b": -500}, p)

        bal = {"a": 0, "b": 250, "c": -250, "d": 0}
        p = fn(bal)
        assert len(p) == 1
        verify_settlement(bal, p)

    try:
        dp_settle({"a": 100, "b": -50})
        raise AssertionError("expected ValueError for non-zero-sum balances")
    except ValueError:
        pass


# (Eric): Test cases with hidden zero-sum subgroups where DP and hybrid beat greedy.
def test_greedy_suboptimal_cases():
    cases = [
        # Two 3-person zero-sum groups with no opposite pairs: opt=4, greedy=5
        ({"a": 10, "b": -6, "c": -4, "d": 7, "e": 2, "f": -9}, 4),
        # Three 3-person zero-sum groups with no opposite pairs: opt=6, greedy=8
        ({"a1": 100, "a2": -51, "a3": -49, "b1": 70, "b2": 25, "b3": -95, "c1": 60, "c2": 22, "c3": -82}, 6),
        # Opposite pair + two 3-person groups: opt=5, greedy=6
        ({"x": 20, "y": -20, "a": 10, "b": -6, "c": -4, "d": 7, "e": 2, "f": -9}, 5),
    ]
    for bal, opt_count in cases:
        g = greedy_settle(bal)
        pairs, rem = reduce_opposite_pairs(bal)
        rg = pairs + greedy_settle(rem)
        d = dp_settle(bal)
        h = hybrid_settle(bal)
        for p in (g, rg, d, h):
            verify_settlement(bal, p)
        assert len(d) == opt_count
        assert len(h) == opt_count
        assert len(d) < len(g)
        assert len(d) < len(rg)


# (Eric): Cross-check DP and hybrid optimality against the independent brute-force oracle.
def test_against_oracle():
    rng = random.Random(123)
    for trial in range(40):
        n = rng.randint(4, 8)
        vals = [rng.randint(-10, 10) for _ in range(n - 1)]
        vals.append(-sum(vals))
        bal = {f"p{i}": v for i, v in enumerate(vals)}
        opt = oracle_min_payments(bal)
        d = dp_settle(bal)
        h = hybrid_settle(bal)
        g = greedy_settle(bal)
        verify_settlement(bal, d)
        verify_settlement(bal, h)
        assert len(d) == opt, f"trial {trial}: DP={len(d)} != oracle={opt}"
        assert len(h) == opt, f"trial {trial}: hybrid={len(h)} != oracle={opt}"
        assert opt <= len(g)


# (Eric): Verify settlement invariants and optimality across generated trips and hybrid limits.
def test_randomized_trips_and_hybrid():
    for people in (3, 5, 6, 8, 10, 12):
        for seed in range(5):
            expenses = generate(people, people * 5, seed=seed)
            bal = net_balances(expenses)
            assert sum(bal.values()) == 0

            g = greedy_settle(bal)
            pairs, rem = reduce_opposite_pairs(bal)
            rg = pairs + greedy_settle(rem)
            d = dp_settle(bal)
            h = hybrid_settle(bal)
            h_capped = hybrid_settle(bal, dp_limit=4)

            for p in (g, rg, d, h, h_capped):
                verify_settlement(bal, p)
            assert len(d) <= len(g)
            assert len(d) <= len(rg)
            if len(rem) <= 14:
                assert len(h) == len(d)

    # When dp_limit=0, hybrid falls back completely to reduction + greedy
    rng = random.Random(99)
    vals = [rng.randint(100, 999) for _ in range(9)]
    vals.append(-sum(vals))
    bal = {f"p{i}": v for i, v in enumerate(vals)}
    pairs, rem = reduce_opposite_pairs(bal)
    assert len(hybrid_settle(bal, dp_limit=0)) == len(pairs) + len(greedy_settle(rem))
    for lim in (0, 4, 6, 14):
        p = hybrid_settle(bal, dp_limit=lim)
        verify_settlement(bal, p)


if __name__ == "__main__":
    test_edge_cases()
    test_greedy_suboptimal_cases()
    test_against_oracle()
    test_randomized_trips_and_hybrid()
    print("All correctness tests passed.")
