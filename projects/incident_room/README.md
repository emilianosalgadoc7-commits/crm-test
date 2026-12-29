# Incident Room

Coordinate team incidents with atomic claims, owner-only resolution and an audit trail.

## Try it

From the root of Chat & Data Lab, run the self-contained demo:

```sh
python3 -m lab incident_room demo
```

<details><summary>Recorded demo transcript</summary>

```text
> open Nightly import stalled
Incident 1 is open.

> queue
1 | Nightly import stalled | open

> claim 1
Incident 1 is claimed.

> resolve 1
Incident 1 is resolved.

> trail 1
resolved | demo | 2026-12-29 00:06:46
claimed | demo | 2026-12-29 00:06:46
open | demo | 2026-12-29 00:06:46
```

</details>

## How it works

An incident moves from open to claimed to resolved. Only a team member may claim an open incident and only its assignee may resolve it. Every transition appends an audit event.

Use demo and oncall as two sample teammates. Telegram identities must be explicitly mapped to their local accounts.

## Persistent example

```sh
python3 -m lab incident_room init --db demo.db
python3 -m lab incident_room ask 'open Feed stalled' --db demo.db
```

Use a different database file per project. Start an interactive session with `python3 -m lab incident_room chat --db demo.db`. See the [Telegram setup](../../README.md#telegram) for private messaging.

## Storage and measured workload

The [domain schema](schema.sql) defines the keys and indexes. The capacity run loaded **2,000,000 synthetic rows** into `incidents`. The database occupied 135.4 MiB after checkpointing. Read the exact query and its plan in the [recorded results](../../benchmarks/measured.json).

```sh
python3 benchmarks/scale.py --project incident_room --rows 2000000
```
