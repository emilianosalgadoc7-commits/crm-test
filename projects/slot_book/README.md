# Slot Book

Find bookable equipment slots, enforce exclusive bookings and reclaim canceled slots.

## Try it

From the root of Chat & Data Lab, run the self-contained demo:

```sh
python3 -m lab slot_book demo
```

<details><summary>Recorded demo transcript</summary>

```text
> slots STUDIO
1 | 2030-02-04T10:00:00+00:00
2 | 2030-02-04T11:00:00+00:00

> book 1
Confirmed booking 1.

> mine
1 | STUDIO | 2030-02-04T10:00:00+00:00

> cancel 1
Booking canceled.

> slots STUDIO
1 | 2030-02-04T10:00:00+00:00
2 | 2030-02-04T11:00:00+00:00
```

</details>

## How it works

A partial unique index allows exactly one active booking per slot. Canceled bookings remain in the history, freeing the slot for another user.

Availability uses discrete administrator-defined slots in UTC. The sample models fixed bookable inventory, including historical slots if loaded.

## Persistent example

```sh
python3 -m lab slot_book init --db demo.db
python3 -m lab slot_book ask 'book 2' --db demo.db
```

Use a different database file per project. Start an interactive session with `python3 -m lab slot_book chat --db demo.db`. See the [Telegram setup](../../README.md#telegram) for private messaging.

## Storage and measured workload

The [domain schema](schema.sql) defines the keys and indexes. The capacity run loaded **2,000,000 synthetic rows** into `slots`. The database occupied 105.5 MiB after checkpointing. Read the exact query and its plan in the [recorded results](../../benchmarks/measured.json).

```sh
python3 benchmarks/scale.py --project slot_book --rows 2000000
```
