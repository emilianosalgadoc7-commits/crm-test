# Catalog History

Track effective-dated product versions and reconstruct the catalog at a past instant.

## Try it

From the root of Chat & Data Lab, run the self-contained demo:

```sh
python3 -m lab catalog_history demo
```

<details><summary>Recorded demo transcript</summary>

```text
> history A100
2026-02-01T00:00:00+00:00 | current | 9300 | Thermal sensor
2026-01-01T00:00:00+00:00 | 2026-02-01T00:00:00+00:00 | 8900 | Thermal sensor

> asof A100 2026-01-15T00:00:00Z
A100 | 8900 | Thermal sensor
```

</details>

## How it works

Half-open validity intervals preserve historical prices. A watermark per SKU distinguishes replayed observations from a late conflicting correction. Unchanged snapshots advance the watermark without creating versions.

Feeds should be ordered within each SKU. Out-of-order observations matching history can be replayed. Conflicting historical changes require rebuilding from the corrected source.

## Persistent example

```sh
python3 -m lab catalog_history init --db demo.db
python3 -m lab catalog_history import projects/catalog_history/example.csv --db demo.db
```

Use a different database file per project. The importer commits batches and supports replay. Use the CLI help for examples.

## Storage and measured workload

The [domain schema](schema.sql) defines the keys and indexes. The capacity run loaded **2,000,000 synthetic rows** into `catalog_versions`. The database occupied 184.7 MiB after checkpointing. Read the exact query and its plan in the [recorded results](../../benchmarks/measured.json).

```sh
python3 benchmarks/scale.py --project catalog_history --rows 2000000
```
