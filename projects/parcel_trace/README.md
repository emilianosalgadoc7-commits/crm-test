# Parcel Trace

Answer shipment questions from a carrier scan feed, including late-arriving scans.

## Try it

From the root of Chat & Data Lab, run the self-contained demo:

```sh
python3 -m lab parcel_trace demo
```

<details><summary>Recorded demo transcript</summary>

```text
> shipments
PK-101 | Example Freight

> track PK-101
2026-01-04T12:00:00+00:00 | In transit | Hub B

> timeline PK-101
2026-01-04T12:00:00+00:00 | In transit | Hub B
2026-01-04T07:00:00+00:00 | Accepted | Hub A
```

</details>

## How it works

A carrier event ID identifies each scan. Sorting uses event time and a stable tie breaker, so delayed uploads do not overwrite newer milestones.

The example carrier feed is CSV. A tracking number must already be provisioned to a recipient. The recipient can view only their own parcels.

## Persistent example

```sh
python3 -m lab parcel_trace init --db demo.db
python3 -m lab parcel_trace import projects/parcel_trace/example.csv --db demo.db
```

Use a different database file per project. Start an interactive session with `python3 -m lab parcel_trace chat --db demo.db`. See the [Telegram setup](../../README.md#telegram) for private messaging.

## Storage and measured workload

The [domain schema](schema.sql) defines the keys and indexes. The capacity run loaded **2,000,000 synthetic rows** into `scans`. The database occupied 245.9 MiB after checkpointing. Read the exact query and its plan in the [recorded results](../../benchmarks/measured.json).

```sh
python3 benchmarks/scale.py --project parcel_trace --rows 2000000
```
