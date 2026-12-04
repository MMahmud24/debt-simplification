#!/usr/bin/env python3
"""Run the debt simplification algorithms on a data file and print results.

Usage:
    python3 cli.py data/trip.json
    python3 cli.py data/trip.json --repeat 1000   # average timing over many runs
"""

import argparse
import json
import time

from dp import dp_settle, hybrid_settle
from greedy import greedy_settle
from netting import net_balances
from reduction import reduce_opposite_pairs


def money(cents):
    sign = "-" if cents < 0 else ""
    return f"{sign}${abs(cents) // 100:,}.{abs(cents) % 100:02d}"


def timed(fn, arg, repeat):
    """Run fn(arg) `repeat` times; return (result, average seconds)."""
    start = time.perf_counter()
    for _ in range(repeat):
        result = fn(arg)
    return result, (time.perf_counter() - start) / repeat


def reduce_then_greedy(balances):
    """Reduction first, then greedy on whoever is left. Returns all payments."""
    pair_payments, remaining = reduce_opposite_pairs(balances)
    return pair_payments + greedy_settle(remaining)


def print_payments(payments):
    for debtor, creditor, cents in payments:
        print(f"    {debtor} pays {creditor} {money(cents)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", help="expense JSON file")
    ap.add_argument("--repeat", type=int, default=1, help="runs per algorithm for timing (default 1)")
    args = ap.parse_args()

    with open(args.file) as f:
        expenses = json.load(f)

    # 1. Hash-map netting
    balances, t_net = timed(net_balances, expenses, args.repeat)
    print(f"{args.file}: {len(expenses)} expenses, {len(balances)} people\n")
    print("== Hash-map netting ==")
    for p in sorted(balances, key=balances.get, reverse=True):
        print(f"  {p:<8} {money(balances[p]):>12}")
    print(f"  time: {t_net * 1e6:.2f} µs\n")

    # 2. Opposite-pair reduction
    (pairs, remaining), t_red = timed(reduce_opposite_pairs, balances, args.repeat)
    print("== Opposite-pair reduction ==")
    print(f"  pairs cancelled: {len(pairs)}")
    print_payments(pairs)
    print(f"  still unsettled: {len(remaining)} people")
    print(f"  time: {t_red * 1e6:.2f} µs\n")

    # 3. Greedy alone (baseline) vs. reduction + greedy
    greedy_only, t_greedy = timed(greedy_settle, balances, args.repeat)
    print("== Greedy alone ==")
    print(f"  payments: {len(greedy_only)}")
    print_payments(greedy_only)
    print(f"  time: {t_greedy * 1e6:.2f} µs\n")

    combined, t_combined = timed(reduce_then_greedy, balances, args.repeat)
    print("== Reduction + greedy ==")
    print(f"  payments: {len(combined)}")
    print_payments(combined)
    print(f"  time: {t_combined * 1e6:.2f} µs\n")

    # (Eric): 4. Bitmask DP alone (exact) vs. 5. Hybrid (reduction + greedy + DP)
    nonzero_count = sum(1 for b in balances.values() if b != 0)
    if nonzero_count <= 18:
        dp_rep = args.repeat if nonzero_count <= 12 else min(args.repeat, 10)
        dp_only, t_dp = timed(dp_settle, balances, dp_rep)
        print("== Bitmask DP ==")
        print(f"  payments: {len(dp_only)}")
        print_payments(dp_only)
        print(f"  time: {t_dp * 1e6:.2f} µs\n")
    else:
        dp_only = None
        print(f"== Bitmask DP ==\n  skipped ({nonzero_count} nonzero people > 18)\n")

    hyb_rep = args.repeat if len(remaining) <= 12 else min(args.repeat, 10)
    hybrid, t_hybrid = timed(hybrid_settle, balances, hyb_rep)
    print("== Hybrid (reduction + greedy + DP) ==")
    print(f"  payments: {len(hybrid)}")
    print_payments(hybrid)
    print(f"  time: {t_hybrid * 1e6:.2f} µs\n")

    dp_summary = f", bitmask DP = {len(dp_only)} payments" if dp_only is not None else ""
    print(f"Summary: greedy alone = {len(greedy_only)} payments, "
          f"reduction + greedy = {len(combined)} payments"
          f"{dp_summary}, hybrid = {len(hybrid)} payments")


if __name__ == "__main__":
    main()
