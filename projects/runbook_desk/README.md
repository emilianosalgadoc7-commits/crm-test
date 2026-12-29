# Runbook Desk

Search versioned runbooks, cite the matching passage and bookmark procedures.

## Try it

From the root of Chat & Data Lab, run the self-contained demo:

```sh
python3 -m lab runbook_desk demo
```

<details><summary>Recorded demo transcript</summary>

```text
> find shipment delay
delay | 1 | …Open a trace if the [shipment] has no new scan for two business days.

> read delay
delay | 1 | Shipment delay | Check the last carrier scan. Open a trace if the shipment has no new scan for two business days.

> save delay
Saved.

> saved
delay | 1 | Shipment delay
```

</details>

## How it works

A SQLite FTS5 index tracks the current revision of each article. Updates replace search terms atomically. Search results identify the source slug and version.

Retrieval is lexical. Bookmarks point to the article and follow its latest revision. The importer rejects two different bodies with the same revision.

## Persistent example

```sh
python3 -m lab runbook_desk init --db demo.db
python3 -m lab runbook_desk import projects/runbook_desk/example.csv --db demo.db
```

Use a different database file per project. Start an interactive session with `python3 -m lab runbook_desk chat --db demo.db`. See the [Telegram setup](../../README.md#telegram) for private messaging.

## Storage and measured workload

The [domain schema](schema.sql) defines the keys and indexes. The capacity run loaded **2,000,000 synthetic rows** into `articles`. The database occupied 268.5 MiB after checkpointing. Read the exact query and its plan in the [recorded results](../../benchmarks/measured.json).

```sh
python3 benchmarks/scale.py --project runbook_desk --rows 2000000
```
