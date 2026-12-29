# Ledger Gate

Reconcile two streaming payment feeds and surface missing references, currency differences and amount mismatches.

## Try it

From the root of Chat & Data Lab, run the self-contained demo:

```sh
python3 -m lab ledger_gate demo
```

<details><summary>Recorded demo transcript</summary>

```text
> exceptions
T-2 | amount mismatch
T-3 | missing bank

> audit T-1
bank | USD | 9800
books | USD | 9800

> audit T-2
bank | USD | 9900
books | USD | 9100
```

</details>

## How it works

Bank and accounting entries use a composite primary key. Comparing both sides exposes missing references, currency differences and signed amount mismatches.

The exceptions command returns the first 100 differences in reference order. An amount correction requires resolving the input conflict. All amounts use integer cents.

## Persistent example

```sh
python3 -m lab ledger_gate init --db demo.db
python3 -m lab ledger_gate import projects/ledger_gate/example.csv --db demo.db
```

Use a different database file per project. The importer commits batches and supports replay. Use the CLI help for examples.

## Storage and measured workload

The [domain schema](schema.sql) defines the keys and indexes. The capacity run loaded **2,000,000 synthetic rows** into `entries`. The database occupied 114.7 MiB after checkpointing. Read the exact query and its plan in the [recorded results](../../benchmarks/measured.json).

```sh
python3 benchmarks/scale.py --project ledger_gate --rows 2000000
```
