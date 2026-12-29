# Signal Replay

Replay a moving-average signal over historical bars with next-bar exposure and explicit transaction costs.

## Try it

From the root of Chat & Data Lab, run the self-contained demo:

```sh
python3 -m lab signal_replay demo
```

<details><summary>Recorded demo transcript</summary>

```text
> backtest COPPER 3 5
Bars=9 Trades=4 Equity=0.686126 MaxDrawdown=31.3874%
```

</details>

## How it works

A rolling sum and a bounded deque process an ordered price cursor. The position set at one close earns the next close-to-close return. Each change of exposure incurs a one-way fee.

The simulation uses one symbol, long/cash exposure and close prices. The final position is marked to market. Real execution latency, spreads, borrow, taxes and terminal liquidation are outside the model. Sample data are synthetic.

## Persistent example

```sh
python3 -m lab signal_replay init --db demo.db
python3 -m lab signal_replay import projects/signal_replay/example.csv --db demo.db
```

Use a different database file per project. The importer commits batches and supports replay. Use the CLI help for examples.

## Storage and measured workload

The [domain schema](schema.sql) defines the keys and indexes. The capacity run loaded **2,000,000 synthetic rows** into `bars`. The database occupied 81.7 MiB after checkpointing. Read the exact query and its plan in the [recorded results](../../benchmarks/measured.json).

```sh
python3 benchmarks/scale.py --project signal_replay --rows 2000000
```
