#!/usr/bin/env python3
import argparse
import json
import random
from pathlib import Path

from netting import net_balances

DATA_DIR = Path(__file__).parent / "data"

NAMES = ["alice", "bob", "cy", "dana", "eli", "fay", "gus", "hana", "ivan", "jo",
         "kai", "lena", "milo", "nora", "omar", "pia", "quinn", "raj", "sue", "tom"]

BIG = {
    "Flights":    (150, 450,  True,  ["exact", "equal"]),
    "Hotel":      (300, 1800, False, ["equal", "exact", "percent"]),
    "Car rental": (150, 600,  False, ["equal", "percent"]),
}

DAILY = {
    "Dinner":         (15, 55,  True,  ["exact", "equal"], 6),
    "Lunch":          (8,  30,  True,  ["exact", "equal"], 5),
    "Breakfast":      (6,  20,  True,  ["equal", "exact"], 3),
    "Groceries":      (25, 60,  True,  ["equal", "percent"], 3),
    "Drinks":         (10, 40,  True,  ["exact", "equal"], 3),
    "Gas":            (30, 90,  False, ["equal"], 2),
    "Taxi/Uber":      (12, 70,  False, ["equal", "exact"], 4),
    "Museum tickets": (12, 35,  True,  ["exact", "equal"], 2),
    "Activity":       (25, 120, True,  ["exact", "equal"], 3),
    "Souvenirs":      (10, 80,  False, ["exact"], 2),
}

def money(cents):
    return f"{cents // 100}.{cents % 100:02d}"

def divide(total, weights):
    weight_sum = sum(weights)
    parts = []
    remainders = []
    for i in range(len(weights)):
        parts.append(total * weights[i] // weight_sum)
        remainder = total * weights[i] % weight_sum
        remainders.append((-remainder, i))

    leftover = total - sum(parts)
    remainders.sort()
    for j in range(leftover):
        i = remainders[j][1]
        parts[i] += 1
    return parts

def random_weights(rng, count, low, high):
    weights = []
    for i in range(count):
        weights.append(rng.randint(low, high))
    return weights

def to_money_dict(people, parts):
    result = {}
    for i in range(len(people)):
        result[people[i]] = money(parts[i])
    return result

def make_split(rng, kind, total, group):
    if rng.random() < 0.45:
        size = rng.randint(2, len(group))
        people = rng.sample(group, size)
    else:
        people = list(group)
    people.sort(key=group.index)

    if kind == "equal":
        return {"type": "equal", "participants": people}

    if kind == "percent":
        weights = random_weights(rng, len(people), 1, 6)
        parts = divide(10000, weights)
        return {"type": "percent", "percents": to_money_dict(people, parts)}

    weights = random_weights(rng, len(people), 5, 30)
    parts = divide(total, weights)
    return {"type": "exact", "amounts": to_money_dict(people, parts)}

def make_expense(rng, description, spec, group, payer=None):
    low = spec[0]
    high = spec[1]
    scales_with_group = spec[2]
    split_types = spec[3]

    amount = rng.uniform(low, high)
    if scales_with_group:
        amount *= max(2, len(group) * rng.uniform(0.6, 1.0))
    total = round(amount * 100)

    if payer is None:
        payer = rng.choice(group)

    kind = rng.choice(split_types)
    split = make_split(rng, kind, total, group)
    return {"description": description, "payer": payer, "amount": money(total), "split": split}

def plant_pairs(rng, entries, group, pair_count):
    people = rng.sample(group, len(group))
    sink = people[0]
    others = people[1:]
    balances = net_balances(entries)

    for i in range(pair_count):
        first = others[2 * i]
        second = others[2 * i + 1]

        difference = -(balances.get(first, 0) + balances.get(second, 0))
        if difference == 0:
            continue

        if difference > 0:
            payer = first
            owes = sink
        else:
            payer = sink
            owes = first

        amount = money(abs(difference))
        description = rng.choice(["Reimbursement", "Venmo settle-up", "Cash advance"])
        entries.append({"description": description, "payer": payer, "amount": amount,
                        "split": {"type": "exact", "amounts": {owes: amount}}})

        balances[first] = balances.get(first, 0) + difference
        balances[sink] = balances.get(sink, 0) - difference

def generate(people, transactions, seed=None):
    rng = random.Random(seed)
    group = rng.sample(NAMES, people)
    pair_count = max(1, (people - 1) // 3)
    regular_count = max(1, transactions - pair_count)

    entries = []
    organizer = rng.choice(group)
    big_names = list(BIG)
    for description in big_names[:regular_count // 4]:
        if rng.random() < 0.7:
            payer = organizer
        else:
            payer = None
        entries.append(make_expense(rng, description, BIG[description], group, payer))

    daily_names = list(DAILY)
    daily_weights = []
    for name in daily_names:
        daily_weights.append(DAILY[name][4])

    while len(entries) < regular_count:
        description = rng.choices(daily_names, daily_weights)[0]
        entries.append(make_expense(rng, description, DAILY[description], group))

    plant_pairs(rng, entries, group, pair_count)
    rng.shuffle(entries)
    return entries

def main():
    parser = argparse.ArgumentParser(description="Generate one realistic trip-expense file in the data/ folder.")
    parser.add_argument("--people", type=int, default=6, help="number of people, 3-20 (default 6)")
    parser.add_argument("--transactions", type=int, default=30, help="number of expenses (default 30)")
    parser.add_argument("--name", default="trip", help="output file name, written to data/ (default trip)")
    args = parser.parse_args()

    if args.people < 3 or args.people > len(NAMES):
        parser.error(f"--people must be between 3 and {len(NAMES)}")
    if args.transactions < 1:
        parser.error("--transactions must be at least 1")

    name = args.name
    if not name.endswith(".json"):
        name += ".json"
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / name

    entries = generate(args.people, args.transactions)
    with open(path, "w") as f:
        f.write(json.dumps(entries, indent=2) + "\n")

    short_path = path.relative_to(Path(__file__).parent)
    print(f"wrote {short_path} ({args.people} people, {len(entries)} transactions)")

if __name__ == "__main__":
    main()
