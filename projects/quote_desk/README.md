# Quote Desk

Build a multi-line industrial parts request, confirm its destination and release it to sales.

## Try it

From the root of Chat & Data Lab, run the self-contained demo:

```sh
python3 -m lab quote_desk demo
```

<details><summary>Recorded demo transcript</summary>

```text
> new
Draft open. Add a line with: add AX-10 14

> add AX-10 14
Saved 14 × AX-10. Adding the same SKU replaces its quantity.

> add BX-02 8
Saved 8 × BX-02. Adding the same SKU replaces its quantity.

> destination Mexico
Destination saved. Type review.

> review
RFQ 1 → Mexico
AX-10 | 14
BX-02 | 8
Type submit when correct.

> submit
RFQ 1 is queued for sales review. Pricing comes from sales.

> history
1 | Mexico | submitted
```

</details>

## How it works

One draft per buyer, one row per SKU and a durable sales queue. Re-entering a SKU replaces its quantity. Submission and enqueue commit together.

The CSV export provides a spreadsheet-friendly feed for sales. This sample uses commands and a synthetic industrial catalog.

## Persistent example

```sh
python3 -m lab quote_desk init --db demo.db
python3 -m lab quote_desk export --db demo.db > sales.csv
```

Use a different database file per project. Start an interactive session with `python3 -m lab quote_desk chat --db demo.db`. See the [Telegram setup](../../README.md#telegram) for private messaging.

## Storage and measured workload

The [domain schema](schema.sql) defines the keys and indexes. The capacity run loaded **2,000,000 synthetic rows** into `rfqs`. The database occupied 92.6 MiB after checkpointing. Read the exact query and its plan in the [recorded results](../../benchmarks/measured.json).

```sh
python3 benchmarks/scale.py --project quote_desk --rows 2000000
```
