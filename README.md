# Debt Simplification Project

Settle shared expenses using as few payments between people as possible.

Requires Python 3.6 or newer, with nothing to install. Run all commands from the project folder.

## Run the Algorithms

```
python3 cli.py data/trip.json
```

## Run the Tests

```
python3 tests.py
```

## Run the Experiments

```
python3 experiments.py
```

## Test on New Data

Generate a new data file, then run the algorithms on it:

```
python3 generator.py --people 10 --transactions 50 --name new
python3 cli.py data/new.json
```

`--people` can be 3 to 20.
