#!/usr/bin/env python3
import argparse
import json
import time

from dp import dp_settle, hybrid_settle
from greedy import greedy_settle
from netting import net_balances
from reduction import reduce_opposite_pairs

DP_MAX_PEOPLE = 18
DP_FULL_REPEAT_PEOPLE = 12

def reduction_plus_greedy(balances):
    pair_payments, remaining = reduce_opposite_pairs(balances)
    return pair_payments + greedy_settle(remaining)

def money(cents):
    sign = ""
    if cents < 0:
        sign = "-"
    dollars = abs(cents) // 100
    leftover_cents = abs(cents) % 100
    return f"{sign}${dollars:,}.{leftover_cents:02d}"

def timed(function, data, repeat):
    start = time.perf_counter()
    for i in range(repeat):
        result = function(data)
    end = time.perf_counter()
    return result, (end - start) / repeat

def check_settles(balances, payments):
    left = dict(balances)
    for debtor, creditor, cents in payments:
        left[debtor] += cents
        left[creditor] -= cents

    for person in left:
        if left[person] != 0:
            return False
    return True

def print_balances(balances):
    people = sorted(balances, key=balances.get, reverse=True)
    for person in people:
        print(f"  {person:<8} {money(balances[person]):>12}")

def print_payments(payments):
    for debtor, creditor, cents in payments:
        print(f"  {debtor} pays {creditor} {money(cents)}")

def print_comparison(results):
    payment_counts = []
    for name, payments, seconds in results:
        payment_counts.append(len(payments))
    best = min(payment_counts)

    print("\n== Comparison ==")
    print(f"  {'Algorithm':<20} {'Payments':>8} {'vs best':>8} {'Time (µs)':>10}")
    for name, payments, seconds in results:
        count = len(payments)
        print(f"  {name:<20} {count:>8} {count - best:>+8} {seconds * 1e6:>10.2f}")

def main():
    parser = argparse.ArgumentParser(description="Compare debt settlement algorithms on a data file.")
    parser.add_argument("file", help="expense JSON file")
    parser.add_argument("--repeat", type=int, default=1, help="runs per algorithm for timing (default 1)")
    parser.add_argument("--quiet", action="store_true", help="skip payment lists, show only the comparison table")
    args = parser.parse_args()

    with open(args.file) as f:
        expenses = json.load(f)

    balances, net_time = timed(net_balances, expenses, args.repeat)
    print(f"{args.file}: {len(expenses)} expenses, {len(balances)} people")
    print(f"\n== Netting (time: {net_time * 1e6:.2f} µs) ==")
    print_balances(balances)

    nonzero = 0
    for person in balances:
        if balances[person] != 0:
            nonzero += 1

    algorithms = [
        ("Greedy", greedy_settle),
        ("Reduction + Greedy", reduction_plus_greedy),
        ("Exact DP", dp_settle),
        ("Hybrid", hybrid_settle),
    ]

    results = []
    for name, function in algorithms:
        repeat = args.repeat

        if name == "Exact DP":
            if nonzero > DP_MAX_PEOPLE:
                print(f"\n== {name} ==\n  skipped ({nonzero} nonzero people > {DP_MAX_PEOPLE})")
                continue
            if nonzero > DP_FULL_REPEAT_PEOPLE:
                repeat = min(repeat, 10)

        if name == "Hybrid":
            pairs, remaining = reduce_opposite_pairs(balances)
            if len(remaining) > DP_FULL_REPEAT_PEOPLE:
                repeat = min(repeat, 10)

        payments, seconds = timed(function, balances, repeat)
        assert check_settles(balances, payments), f"{name} did not settle all debts"
        results.append((name, payments, seconds))

        if not args.quiet:
            print(f"\n== {name} ==")
            print_payments(payments)

    print_comparison(results)

if __name__ == "__main__":
    main()
