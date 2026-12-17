import random
import time

from cli import reduction_plus_greedy
from dp import dp_settle, hybrid_settle
from generator import generate
from greedy import greedy_settle
from netting import net_balances
from reduction import reduce_opposite_pairs

def time_ms(function, *args):
    start = time.perf_counter()
    result = function(*args)
    end = time.perf_counter()
    return result, (end - start) * 1e3

def make_random_balances(n, n_pairs=0, seed=0):
    rng = random.Random(seed)
    balances = {}
    used = set()
    index = 0

    for i in range(n_pairs):
        amount = rng.randint(500, 15000)
        while amount in used:
            amount += 1
        used.add(amount)
        balances[f"p{index}"] = amount
        balances[f"p{index + 1}"] = -amount
        index += 2

    values = []
    for i in range(n - 2 * n_pairs - 1):
        value = rng.randint(-10000, 10000)
        if value == 0:
            value = 1
        values.append(value)
    values.append(-sum(values))

    for value in values:
        balances[f"p{index}"] = value
        index += 1
    return balances

def make_subgroup_balances(n_groups, seed=0):
    rng = random.Random(seed)
    balances = {}
    used = set()

    for group in range(n_groups):
        while True:
            a = rng.randint(500, 4000)
            b = rng.randint(500, 4000)
            c = -(a + b)
            if a not in used and b not in used and a + b not in used:
                used.add(a)
                used.add(b)
                used.add(a + b)
                break

        values = [a, b, c]
        if group % 2 == 1:
            values = [-a, -b, a + b]

        for i in range(3):
            balances[f"g{group}_p{i}"] = values[i]
    return balances

def run_trip_experiment(trials=5):
    print("# Experiment 1: Realistic Trip Data (generator.py)")
    print("n_people,avg_remaining,greedy_pay,red_greedy_pay,hybrid_pay,dp_pay,"
          "greedy_ms,red_greedy_ms,hybrid_ms,dp_ms")

    for n in (4, 6, 8, 10, 12, 14, 16, 18, 20):
        remaining_total = 0
        greedy_count = 0
        reduced_count = 0
        hybrid_count = 0
        dp_count = 0
        greedy_time = 0
        reduced_time = 0
        hybrid_time = 0
        dp_time = 0

        for trial in range(trials):
            balances = net_balances(generate(n, n * 5, seed=100 + trial))
            pairs, remaining = reduce_opposite_pairs(balances)
            remaining_total += len(remaining)

            payments, ms = time_ms(greedy_settle, balances)
            greedy_count += len(payments)
            greedy_time += ms

            payments, ms = time_ms(reduction_plus_greedy, balances)
            reduced_count += len(payments)
            reduced_time += ms

            payments, ms = time_ms(hybrid_settle, balances)
            hybrid_count += len(payments)
            hybrid_time += ms

            if n <= 16:
                payments, ms = time_ms(dp_settle, balances)
                dp_count += len(payments)
                dp_time += ms

        dp_pay = "NA"
        dp_ms = "NA"
        if n <= 16:
            dp_pay = f"{dp_count / trials:.2f}"
            dp_ms = f"{dp_time / trials:.4f}"

        print(f"{n},{remaining_total / trials:.2f},{greedy_count / trials:.2f},"
              f"{reduced_count / trials:.2f},{hybrid_count / trials:.2f},{dp_pay},"
              f"{greedy_time / trials:.4f},{reduced_time / trials:.4f},"
              f"{hybrid_time / trials:.4f},{dp_ms}")
    print()

def run_subgroup_experiment(trials=5):
    print("# Experiment 2: Subgroup Balances (3-person zero-sum cliques, no opposite pairs)")
    print("n_people,optimal_pay,greedy_pay,red_greedy_pay,hybrid_pay,"
          "greedy_gap,red_greedy_gap,hybrid_gap,greedy_ms,hybrid_ms,dp_ms")

    for group_count in (2, 3, 4, 5, 6):
        n = 3 * group_count
        optimal = 2 * group_count
        greedy_count = 0
        reduced_count = 0
        hybrid_count = 0
        greedy_time = 0
        hybrid_time = 0
        dp_time = 0

        for trial in range(trials):
            balances = make_subgroup_balances(group_count, seed=200 + trial)

            payments, ms = time_ms(greedy_settle, balances)
            greedy_count += len(payments)
            greedy_time += ms

            payments = reduction_plus_greedy(balances)
            reduced_count += len(payments)

            payments, ms = time_ms(hybrid_settle, balances)
            hybrid_count += len(payments)
            hybrid_time += ms

            if n <= 15:
                payments, ms = time_ms(dp_settle, balances)
                dp_time += ms

        greedy_avg = greedy_count / trials
        reduced_avg = reduced_count / trials
        hybrid_avg = hybrid_count / trials

        dp_ms = "NA"
        if n <= 15:
            dp_ms = f"{dp_time / trials:.4f}"

        print(f"{n},{optimal},{greedy_avg:.2f},{reduced_avg:.2f},{hybrid_avg:.2f},"
              f"{greedy_avg - optimal:.2f},{reduced_avg - optimal:.2f},{hybrid_avg - optimal:.2f},"
              f"{greedy_time / trials:.4f},{hybrid_time / trials:.4f},{dp_ms}")
    print()

def run_scaling_experiment(trials=3):
    print("# Experiment 3: Runtime Scaling (unreduced random balances)")
    print("n_people,greedy_ms,hybrid_ms,dp_ms")

    for n in (4, 6, 8, 10, 12, 14, 16, 18, 20, 24, 30):
        greedy_time = 0
        hybrid_time = 0
        dp_time = 0

        for trial in range(trials):
            balances = make_random_balances(n, n_pairs=0, seed=300 + trial)

            payments, ms = time_ms(greedy_settle, balances)
            greedy_time += ms

            payments, ms = time_ms(hybrid_settle, balances)
            hybrid_time += ms

            if n <= 18:
                payments, ms = time_ms(dp_settle, balances)
                dp_time += ms

        dp_ms = "NA"
        if n <= 18:
            dp_ms = f"{dp_time / trials:.4f}"

        print(f"{n},{greedy_time / trials:.4f},{hybrid_time / trials:.4f},{dp_ms}")
    print()

def run_reduction_effect_experiment(trials=3):
    print("# Experiment 4: Effect of Opposite-Pair Reduction (N=16, varying planted pairs)")
    print("n_people,n_pairs,remaining_people,dp_no_red_ms,hybrid_ms,speedup_x,greedy_pay,hybrid_pay")
    n = 16

    for pair_count in (0, 1, 2, 3, 4, 5):
        remaining_total = 0
        dp_time = 0
        hybrid_time = 0
        greedy_count = 0
        hybrid_count = 0

        for trial in range(trials):
            balances = make_random_balances(n, n_pairs=pair_count, seed=400 + trial)
            pairs, remaining = reduce_opposite_pairs(balances)
            remaining_total += len(remaining)

            greedy_payments = greedy_settle(balances)
            greedy_count += len(greedy_payments)

            dp_payments, ms = time_ms(dp_settle, balances)
            dp_time += ms

            hybrid_payments, ms = time_ms(hybrid_settle, balances)
            hybrid_time += ms
            hybrid_count += len(hybrid_payments)

        dp_ms = dp_time / trials
        hybrid_ms = hybrid_time / trials
        print(f"{n},{pair_count},{remaining_total / trials:.2f},{dp_ms:.4f},{hybrid_ms:.4f},"
              f"{dp_ms / hybrid_ms:.2f},{greedy_count / trials:.2f},{hybrid_count / trials:.2f}")
    print()

def run_dp_limit_experiment(trials=3):
    print("# Experiment 5: Hybrid dp_limit Tradeoff (N=18, six 3-person subgroups, opt=12)")
    print("dp_limit,optimal_pay,hybrid_pay,optimality_gap,hybrid_ms")
    optimal = 12

    for limit in (0, 6, 9, 12, 14, 18):
        hybrid_count = 0
        hybrid_time = 0

        for trial in range(trials):
            balances = make_subgroup_balances(6, seed=500 + trial)
            payments, ms = time_ms(hybrid_settle, balances, limit)
            hybrid_count += len(payments)
            hybrid_time += ms

        hybrid_avg = hybrid_count / trials
        print(f"{limit},{optimal},{hybrid_avg:.2f},{hybrid_avg - optimal:.2f},{hybrid_time / trials:.4f}")
    print()

if __name__ == "__main__":
    run_trip_experiment()
    run_subgroup_experiment()
    run_scaling_experiment()
    run_reduction_effect_experiment()
    run_dp_limit_experiment()
