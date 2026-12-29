# Receivables Desk

Explain outstanding invoices against an idempotent remittance feed, in integer cents.

## Try it

From the root of Chat & Data Lab, run the self-contained demo:

```sh
python3 -m lab receivables demo
```

<details><summary>Recorded demo transcript</summary>

```text
> balance
Open balance: USD 100.00

> open
INV-17 | 2026-03-01 | 10000

> invoice INV-17
INV-17 | 2026-03-01 | 12500 | 2500 | 10000
```

</details>

## How it works

Payment references prevent double application. Balance checks and remittance inserts share a transaction. Customer identity scopes all queries.

Amounts are integer US cents. The remittance feed records previously settled payments. Excess payments are rejected for review. The open and invoice commands display cents.

## Persistent example

```sh
python3 -m lab receivables init --db demo.db
python3 -m lab receivables import projects/receivables/example.csv --db demo.db
```

Use a different database file per project. Start an interactive session with `python3 -m lab receivables chat --db demo.db`. See the [Telegram setup](../../README.md#telegram) for private messaging.

## Storage and measured workload

The [domain schema](schema.sql) defines the keys and indexes. The capacity run loaded **2,000,000 synthetic rows** into `invoices`. The database occupied 172.7 MiB after checkpointing. Read the exact query and its plan in the [recorded results](../../benchmarks/measured.json).

```sh
python3 benchmarks/scale.py --project receivables --rows 2000000
```
