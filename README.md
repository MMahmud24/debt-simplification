# Debt Simplification Project

Settle shared expenses (trips, groceries, rent) using the fewest possible payments between people. See the project proposal PDF for the algorithms and goals.

## Project Layout

| File | Purpose |
|---|---|
| `netting.py` | Hash-map netting algorithm (expenses -> one balance per person) |
| `reduction.py` | Opposite-pair reduction algorithm |
| `greedy.py` | Greedy settlement with two max-heaps (largest debtor pays largest creditor) |
| `dp.py` | Bitmask DP exact settlement and hybrid (reduction + greedy + DP) pipeline |
| `cli.py` | Runs the algorithms on a data file and prints results and timings |
| `generator.py` | Generates a test data file into `data/` |
| `tests.py` | Correctness and optimality tests across all algorithms |
| `experiments.py` | Timing and optimality-gap experiments outputting CSV tables for charts |

The algorithm files contain only the algorithm. `cli.py` does the setup (loading data, timing, printing).

## Running

```
python3 generator.py                                       # creates data/trip.json
python3 cli.py data/trip.json                              # run the algorithms
python3 cli.py data/trip.json --repeat 1000                # average timing over 1000 runs
python3 tests.py                                           # run correctness tests
python3 experiments.py                                     # run timing/optimality experiments
```

Requires Python 3.6+, standard library only.

## Generating Test Data

`generator.py` writes one JSON file to `data/` simulating a whole trip (flights, hotel, meals, drinks, taxis, activities, etc.). Every file includes a mix of opposite pairs (people whose balances are exactly +x and -x) and people who are in no pair.

| Option | Default | Description |
|---|---|---|
| `--people N` | `6` | Number of people (3-20) |
| `--transactions N` | `30` | Number of expenses |
| `--name NAME` | `trip` | Output file name, written to `data/NAME.json` |

```
python3 generator.py --people 10 --transactions 50 --name big
```

The file is overwritten if the name already exists. Output is random each run.

### Output format

Each file is a JSON array of expense entries:

```json
[
  {"description": "Dinner", "payer": "cy", "amount": "84.50",
   "split": {"type": "exact",
             "amounts": {"alice": "20.00", "bob": "30.50", "cy": "14.00", "dana": "20.00"}}}
]
```

Fields:

- `description`: what the expense was (Dinner, Hotel, Flights, ...)
- `payer`: the person who paid the full amount
- `amount`: total cost as a string with exactly 2 decimals
- `split`: how the cost is divided among participants (see below)

All money values are strings with 2 decimals, generated in integer cents so splits always add up exactly. Parse them with `decimal.Decimal` or convert to integer cents, not floats.

### Split types

| Type | Format | Meaning |
|---|---|---|
| `exact` | `{"type": "exact", "amounts": {"alice": "20.00", "bob": "30.50"}}` | Each person owes the listed amount. Amounts sum exactly to `amount`. |
| `equal` | `{"type": "equal", "participants": ["alice", "bob", "cy"]}` | The amount is divided evenly among the participants (round to cents; distribute leftover cents so the total is exact). |
| `percent` | `{"type": "percent", "percents": {"alice": "60.00", "bob": "40.00"}}` | Each person owes that percentage of `amount`. Percents sum to exactly 100.00. |

Notes:

- The payer is not always a participant in the split, and not everyone participates in every expense.
- Big bookings (flights, lodging, car rental) are usually paid by one "organizer" per trip, which creates realistic lopsided balances.
- Roughly a third of the people are placed in opposite pairs by adding small exact-split "Reimbursement" / "Venmo settle-up" / "Cash advance" entries. One extra person absorbs the adjustments.
- The generator validates every `exact` and `percent` split before writing the file.

### Computing balances from a file

For each entry: the payer's balance increases by `amount`, and each participant's balance decreases by their share. After all entries, positive balances are creditors (owed money) and negative balances are debtors (owe money). Balances across everyone sum to zero.
