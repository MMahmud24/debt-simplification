"""Timing and optimality-gap experiments outputting CSV tables for charts."""

import random
import time

from dp import dp_settle, hybrid_settle
from generator import generate
from greedy import greedy_settle
from netting import net_balances
from reduction import reduce_opposite_pairs


# (Eric): Measure elapsed milliseconds for a single algorithm call.
def time_ms(fn, *args):
    t0 = time.perf_counter()
    res = fn(*args)
    return res, (time.perf_counter() - t0) * 1e3


# (Eric): Run reduction followed by greedy settlement as a baseline.
def reduce_then_greedy(balances):
    pairs, rem = reduce_opposite_pairs(balances)
    return pairs + greedy_settle(rem)


# (Eric): Generate random zero-sum balances with optional planted opposite pairs.
def make_random_balances(n, n_pairs=0, seed=0):
    rng = random.Random(seed)
    bal = {}
    used = set()
    idx = 0
    for _ in range(n_pairs):
        x = rng.randint(500, 15000)
        while x in used:
            x += 1
        used.add(x)
        bal[f"p{idx}"] = x
        bal[f"p{idx + 1}"] = -x
        idx += 2
    rem_n = n - 2 * n_pairs
    vals = [rng.randint(-10000, 10000) or 1 for _ in range(rem_n - 1)]
    vals.append(-sum(vals))
    for v in vals:
        bal[f"p{idx}"] = v
        idx += 1
    return bal


# (Eric): Generate balances built from disjoint 3-person zero-sum subgroups with no opposite pairs.
def make_subgroup_balances(n_groups, seed=0):
    rng = random.Random(seed)
    bal = {}
    used_abs = set()
    for g in range(n_groups):
        while True:
            a = rng.randint(500, 4000)
            b = rng.randint(500, 4000)
            c = -(a + b)
            vals = (a, b, c)
            if all(abs(v) not in used_abs for v in vals):
                used_abs.update(abs(v) for v in vals)
                break
        # Alternate sign orientation across groups so max creditor and max debtor sit in different groups
        if g % 2 == 1:
            vals = (-a, -b, a + b)
        for j, v in enumerate(vals):
            bal[f"g{g}_p{j}"] = v
    return bal


# (Eric): Experiment 1 - Optimality gap and runtime on realistic generated trips.
def run_trip_experiment(trials=5):
    print("# Experiment 1: Realistic Trip Data (generator.py)")
    print("n_people,avg_remaining,greedy_pay,red_greedy_pay,hybrid_pay,dp_pay,"
          "greedy_ms,red_greedy_ms,hybrid_ms,dp_ms")
    for n in (4, 6, 8, 10, 12, 14, 16, 18, 20):
        totals = [0.0] * 9
        for s in range(trials):
            bal = net_balances(generate(n, n * 5, seed=100 + s))
            _, rem = reduce_opposite_pairs(bal)
            g, tg = time_ms(greedy_settle, bal)
            rg, trg = time_ms(reduce_then_greedy, bal)
            h, th = time_ms(hybrid_settle, bal)
            totals[0] += len(rem)
            totals[1] += len(g)
            totals[2] += len(rg)
            totals[3] += len(h)
            totals[5] += tg
            totals[6] += trg
            totals[7] += th
            if n <= 16:
                d, td = time_ms(dp_settle, bal)
                totals[4] += len(d)
                totals[8] += td
        avgs = [x / trials for x in totals]
        dp_p = f"{avgs[4]:.2f}" if n <= 16 else "NA"
        dp_t = f"{avgs[8]:.4f}" if n <= 16 else "NA"
        print(f"{n},{avgs[0]:.2f},{avgs[1]:.2f},{avgs[2]:.2f},{avgs[3]:.2f},{dp_p},"
              f"{avgs[5]:.4f},{avgs[6]:.4f},{avgs[7]:.4f},{dp_t}")
    print()


# (Eric): Experiment 2 - Optimality gap on 3-person subgroup balances where greedy fails.
def run_subgroup_experiment(trials=5):
    print("# Experiment 2: Subgroup Balances (3-person zero-sum cliques, no opposite pairs)")
    print("n_people,optimal_pay,greedy_pay,red_greedy_pay,hybrid_pay,"
          "greedy_gap,red_greedy_gap,hybrid_gap,greedy_ms,hybrid_ms,dp_ms")
    for k in (2, 3, 4, 5, 6):
        n = 3 * k
        opt = 2 * k
        totals = [0.0] * 6
        for s in range(trials):
            bal = make_subgroup_balances(k, seed=200 + s)
            g, tg = time_ms(greedy_settle, bal)
            rg, _ = time_ms(reduce_then_greedy, bal)
            h, th = time_ms(hybrid_settle, bal)
            totals[0] += len(g)
            totals[1] += len(rg)
            totals[2] += len(h)
            totals[3] += tg
            totals[4] += th
            if n <= 15:
                _, td = time_ms(dp_settle, bal)
                totals[5] += td
        avgs = [x / trials for x in totals]
        dp_t = f"{avgs[5]:.4f}" if n <= 15 else "NA"
        print(f"{n},{opt},{avgs[0]:.2f},{avgs[1]:.2f},{avgs[2]:.2f},"
              f"{avgs[0] - opt:.2f},{avgs[1] - opt:.2f},{avgs[2] - opt:.2f},"
              f"{avgs[3]:.4f},{avgs[4]:.4f},{dp_t}")
    print()


# (Eric): Experiment 3 - Runtime scaling across unreduced random instances up to N=30.
def run_scaling_experiment(trials=3):
    print("# Experiment 3: Runtime Scaling (unreduced random balances)")
    print("n_people,greedy_ms,hybrid_ms,dp_ms")
    for n in (4, 6, 8, 10, 12, 14, 16, 18, 20, 24, 30):
        tg_sum = th_sum = td_sum = 0.0
        for s in range(trials):
            bal = make_random_balances(n, n_pairs=0, seed=300 + s)
            _, tg = time_ms(greedy_settle, bal)
            _, th = time_ms(hybrid_settle, bal)
            tg_sum += tg
            th_sum += th
            if n <= 18:
                _, td = time_ms(dp_settle, bal)
                td_sum += td
        dp_t = f"{td_sum / trials:.4f}" if n <= 18 else "NA"
        print(f"{n},{tg_sum / trials:.4f},{th_sum / trials:.4f},{dp_t}")
    print()


# (Eric): Experiment 4 - Effect of opposite-pair reduction on hybrid runtime and payments at N=16.
def run_reduction_effect_experiment(trials=3):
    print("# Experiment 4: Effect of Opposite-Pair Reduction (N=16, varying planted pairs)")
    print("n_people,n_pairs,remaining_people,dp_no_red_ms,hybrid_ms,speedup_x,greedy_pay,hybrid_pay")
    n = 16
    for pairs in (0, 1, 2, 3, 4, 5):
        rem_sum = td_sum = th_sum = gp_sum = hp_sum = 0.0
        for s in range(trials):
            bal = make_random_balances(n, n_pairs=pairs, seed=400 + s)
            _, rem = reduce_opposite_pairs(bal)
            g, _ = time_ms(greedy_settle, bal)
            _, td = time_ms(dp_settle, bal)
            h, th = time_ms(hybrid_settle, bal)
            rem_sum += len(rem)
            td_sum += td
            th_sum += th
            gp_sum += len(g)
            hp_sum += len(h)
        dp_ms = td_sum / trials
        hy_ms = th_sum / trials
        print(f"{n},{pairs},{rem_sum / trials:.2f},{dp_ms:.4f},{hy_ms:.4f},"
              f"{dp_ms / hy_ms:.2f},{gp_sum / trials:.2f},{hp_sum / trials:.2f}")
    print()


# (Eric): Experiment 5 - Cost vs optimality-gap tradeoff as hybrid dp_limit varies on N=18 subgroups.
def run_dp_limit_experiment(trials=3):
    print("# Experiment 5: Hybrid dp_limit Tradeoff (N=18, six 3-person subgroups, opt=12)")
    print("dp_limit,optimal_pay,hybrid_pay,optimality_gap,hybrid_ms")
    opt = 12
    for lim in (0, 6, 9, 12, 14, 18):
        hp_sum = th_sum = 0.0
        for s in range(trials):
            bal = make_subgroup_balances(6, seed=500 + s)
            h, th = time_ms(hybrid_settle, bal, lim)
            hp_sum += len(h)
            th_sum += th
        hp_avg = hp_sum / trials
        print(f"{lim},{opt},{hp_avg:.2f},{hp_avg - opt:.2f},{th_sum / trials:.4f}")
    print()


if __name__ == "__main__":
    run_trip_experiment()
    run_subgroup_experiment()
    run_scaling_experiment()
    run_reduction_effect_experiment()
    run_dp_limit_experiment()
