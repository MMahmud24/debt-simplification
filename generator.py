#!/usr/bin/env python3
"""Generate one realistic trip-expense file in the data/ folder.

Usage:
    python3 generator.py                                  # 6 people, 30 transactions -> data/trip.json
    python3 generator.py --people 10 --transactions 50 --name big

Every file includes a mix of "opposite pairs" (people whose net balances are
exactly +x and -x) alongside people who are not part of any pair.
"""

import argparse
import json
import random
from pathlib import Path

from netting import net_balances

DATA_DIR = Path(__file__).parent / "data"

NAMES = ["alice", "bob", "cy", "dana", "eli", "fay", "gus", "hana", "ivan", "jo",
         "kai", "lena", "milo", "nora", "omar", "pia", "quinn", "raj", "sue", "tom"]

# description: (min $, max $, scales with group size?, split types, weight)
BIG = {  # one-off bookings, usually paid by one organizer
    "Flights":    (150, 450,  True,  ["exact", "equal"]),
    "Hotel":      (300, 1800, False, ["equal", "exact", "percent"]),
    "Car rental": (150, 600,  False, ["equal", "percent"]),
}
DAILY = {  # everyday expenses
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
    """Split `total` into integer parts proportional to weights; parts sum exactly."""
    s = sum(weights)
    parts = [total * w // s for w in weights]
    for i in sorted(range(len(weights)), key=lambda i: -((total * weights[i]) % s))[:total - sum(parts)]:
        parts[i] += 1
    return parts


def make_split(rng, kind, total, group):
    people = rng.sample(group, rng.randint(2, len(group))) if rng.random() < 0.45 else list(group)
    people.sort(key=group.index)
    if kind == "equal":
        return {"type": "equal", "participants": people}
    if kind == "percent":
        parts = divide(10000, [rng.randint(1, 6) for _ in people])
        return {"type": "percent", "percents": {p: money(x) for p, x in zip(people, parts)}}
    parts = divide(total, [rng.randint(5, 30) for _ in people])
    return {"type": "exact", "amounts": {p: money(x) for p, x in zip(people, parts)}}


def make_expense(rng, desc, spec, group, payer=None):
    lo, hi, scales, kinds = spec[:4]
    amount = rng.uniform(lo, hi)
    if scales:
        amount *= max(2, len(group) * rng.uniform(0.6, 1.0))
    total = max(100, round(amount * 100))
    return {"description": desc, "payer": payer or rng.choice(group), "amount": money(total),
            "split": make_split(rng, rng.choice(kinds), total, group)}


def plant_pairs(rng, entries, group, n_pairs):
    """Add 'settle-up' entries so n_pairs pairs end with exactly opposite balances.

    One person is held out as a sink that absorbs each adjustment, so pairs
    never disturb each other.
    """
    people = rng.sample(group, len(group))
    sink, rest = people[0], people[1:]
    balance = net_balances(entries)
    for i in range(n_pairs):
        u, v = rest[2 * i], rest[2 * i + 1]
        t = -(balance.get(u, 0) + balance.get(v, 0))  # u pays t so bal[u] == -bal[v]
        if t == 0:
            continue
        payer, owes = (u, sink) if t > 0 else (sink, u)
        entries.append({"description": rng.choice(["Reimbursement", "Venmo settle-up", "Cash advance"]),
                        "payer": payer, "amount": money(abs(t)),
                        "split": {"type": "exact", "amounts": {owes: money(abs(t))}}})
        balance[u] = balance.get(u, 0) + t
        balance[sink] = balance.get(sink, 0) - t


def generate(people, transactions, seed=None):
    rng = random.Random(seed)
    group = rng.sample(NAMES, people)
    n_pairs = max(1, (people - 1) // 3)  # roughly a third of people sit in pairs, rest do not
    n_regular = max(1, transactions - n_pairs)

    entries = []
    organizer = rng.choice(group)
    for desc in list(BIG)[:n_regular // 4]:
        entries.append(make_expense(rng, desc, BIG[desc], group, organizer if rng.random() < 0.7 else None))
    daily = list(DAILY)
    weights = [DAILY[d][4] for d in daily]
    while len(entries) < n_regular:
        desc = rng.choices(daily, weights)[0]
        entries.append(make_expense(rng, desc, DAILY[desc], group))

    plant_pairs(rng, entries, group, n_pairs)
    rng.shuffle(entries)
    return entries


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--people", type=int, default=6, help="number of people, 3-20 (default 6)")
    ap.add_argument("--transactions", type=int, default=30, help="number of expenses (default 30)")
    ap.add_argument("--name", default="trip", help="output file name, written to data/ (default trip)")
    args = ap.parse_args()
    if not 3 <= args.people <= len(NAMES):
        ap.error(f"--people must be between 3 and {len(NAMES)}")
    if args.transactions < 1:
        ap.error("--transactions must be at least 1")

    name = Path(args.name).name
    if not name.endswith(".json"):
        name += ".json"
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / name
    entries = generate(args.people, args.transactions)
    path.write_text(json.dumps(entries, indent=2) + "\n")
    print(f"wrote {path.relative_to(Path(__file__).parent)} ({args.people} people, {len(entries)} transactions)")


if __name__ == "__main__":
    main()
