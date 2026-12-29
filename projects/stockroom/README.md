# Stockroom

Reserve warehouse stock without overselling, inspect holds and release inventory.

## Try it

From the root of Chat & Data Lab, run the self-contained demo:

```sh
python3 -m lab stockroom demo
```

<details><summary>Recorded demo transcript</summary>

```text
> stock FILTER
FILTER | A1 | 12

> hold FILTER 5
Hold 1 reserved 5 × FILTER.

> mine
1 | FILTER | 5

> release 1
Hold released. Inventory restored.

> stock FILTER
FILTER | A1 | 12
```

</details>

## How it works

Conditional updates debit only available units. A hold records its owner. Releasing it restores stock within the same transaction.

Each SKU has one bin in this example. Holds persist until released. The race test starts two reservations against the same 12 units.

## Persistent example

```sh
python3 -m lab stockroom init --db demo.db
python3 -m lab stockroom ask 'hold FILTER 3' --db demo.db
```

Use a different database file per project. Start an interactive session with `python3 -m lab stockroom chat --db demo.db`. See the [Telegram setup](../../README.md#telegram) for private messaging.

## Storage and measured workload

The [domain schema](schema.sql) defines the keys and indexes. The capacity run loaded **2,000,000 synthetic rows** into `inventory`. The database occupied 82.0 MiB after checkpointing. Read the exact query and its plan in the [recorded results](../../benchmarks/measured.json).

```sh
python3 benchmarks/scale.py --project stockroom --rows 2000000
```
