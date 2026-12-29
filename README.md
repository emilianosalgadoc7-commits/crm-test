# Emiliano Salgado | Software portfolio

## My Work

Seven chatbots and three data engineering projects built in Python and SQLite. Open a project below to read its recorded example, inspect the source code and see its database schema.

**Start with [Quote Desk](projects/quote_desk/README.md#try-it)** to see how a wholesale buyer submits a parts list. The [recorded conversation](projects/quote_desk/README.md#try-it) follows a two-model order through review and handoff to sales for pricing. You can read it here on GitHub without installing anything. The demo uses a sample industrial catalog.

| Project | Type | What it does |
|---|---|---|
| [Quote Desk](projects/quote_desk/README.md) | Chatbot | Build a multi-line industrial parts request, confirm its destination and release it to sales. |
| [Stockroom](projects/stockroom/README.md) | Chatbot | Reserve warehouse stock without overselling, inspect holds and release inventory. |
| [Parcel Trace](projects/parcel_trace/README.md) | Chatbot | Answer shipment questions from a carrier scan feed, including late-arriving scans. |
| [Slot Book](projects/slot_book/README.md) | Chatbot | Find bookable equipment slots, enforce exclusive bookings and reclaim canceled slots. |
| [Runbook Desk](projects/runbook_desk/README.md) | Chatbot | Search versioned runbooks, cite the matching passage and bookmark procedures. |
| [Receivables Desk](projects/receivables/README.md) | Chatbot | Explain outstanding invoices against an idempotent remittance feed, in integer cents. |
| [Incident Room](projects/incident_room/README.md) | Chatbot | Coordinate team incidents with atomic claims, owner-only resolution and an audit trail. |
| [Ledger Gate](projects/ledger_gate/README.md) | Data engine | Reconcile two streaming payment feeds and surface missing references, currency differences and amount mismatches. |
| [Signal Replay](projects/signal_replay/README.md) | Data engine | Replay a moving-average signal over historical bars with next-bar exposure and explicit transaction costs. |
| [Catalog History](projects/catalog_history/README.md) | Data engine | Track effective-dated product versions and reconstruct the catalog at a past instant. |

## Run the projects locally

Use Python 3.10+ with SQLite 3.35+ and FTS5 enabled. All dependencies are part of the standard library. Run these commands from this directory.

```sh
python3 -m lab quote_desk demo
python3 -m lab ledger_gate demo
python3 -m lab stockroom init --db stockroom.db
python3 -m lab stockroom chat --db stockroom.db
python3 -m unittest discover -s tests -v
```

Try `hold FILTER 3`, then `mine` and `release 1` in the stockroom chat. Type `/quit` to exit. Demo commands use a fresh in-memory database. Persistent commands take an explicit database path. The `--actor` flag simulates identity for trusted local testing.

## Interactive demo

Run `python3 -m lab.showcase` from this directory and open http://127.0.0.1:8765 on your computer. Select a project and click **Run example**, or write your own commands. Each transcript runs against fresh sample data. The local viewer supports up to 40 turns and discards the session on reset.

The seven chatbots also accept a small English/Spanish phrase grammar. Try “nueva cotización”, “agrega 12 unidades de AX-10”, “destino México”, “revisa mi solicitud”, and “confirma solicitud” in Quote Desk. Stockroom understands “reserva 3 FILTER”; Receivables Desk understands “¿cuánto debo?”. Phrase parsing is deterministic, without an external model.

## Architecture

Each domain has an independent SQLite schema and Python module. Seven projects accept structured chat commands through local sessions and the Telegram adapter. Three data engines accept local queries and CSV. A shared dispatcher opens a write transaction, enforces actor-scoped event IDs, and commits the domain change and reply together. Replaying the same payload returns the recorded reply. Conflicting reuse of an event ID raises an error.

Quote Desk exports a sales queue as CSV. Parcel Trace ingests carrier scans. Runbook Desk ingests versioned articles. Receivables Desk accepts remittance files. Each importer validates the header, processes bounded batches, identifies the failed record and can replay previously committed rows. The implementation and samples live alongside the relevant schema.

## Telegram

Use one bot token, database and polling process per project. Set `TELEGRAM_BOT_TOKEN` privately and `TELEGRAM_ACTORS` to a JSON mapping of authorized Telegram user IDs to distinct local actors. For example, replace the dummy ID in `{"123456":"demo"}` with your own. Provision the identities needed by that domain, then run:

```sh
python3 -m lab stockroom init --db stockroom.db
python3 -m lab stockroom telegram --db stockroom.db
```

The adapter long-polls private text messages and sends the recorded reply. It persists the next update offset after delivery. A crash after successful external delivery can repeat a reply, while domain writes remain idempotent. Follow the [Telegram Bot API](https://core.telegram.org/bots/api#getupdates) for bot registration and polling constraints. Adapter tests use a simulated transport. Production credentials and live vendor sessions are outside the recorded test run.

## Measured scale

Each project's actual schema was loaded with **2,000,000 synthetic domain rows** in its own database. The script verifies row counts and runs 30 warm, indexed read probes per project. Bulk SQL bypasses the chat adapter. Exact queries, query plans, database size, runtime versions and per-project timings are in [measured.json](benchmarks/measured.json).

An additional [end-to-end feed benchmark](benchmarks/feed-measured.json) generates two CSV rows for each of a million bank references, feeds them through the normal importer, and reconciles both sources. The recorded run stored 2,000,000 rows in 10.504 s, then located the deliberately mismatched final reference in 1.015 s.

```sh
python3 benchmarks/scale.py --rows 2000000 --output capacity.json
python3 benchmarks/feed.py --pairs 1000000 --output feed.json
```

These are local storage and workflow measurements on synthetic data. Reader latency depends on cache, hardware and data distribution. SQLite serializes writers. Multi-host deployments, concurrent-user load, service uptime and real customer outcomes require separate testing. Commands use deterministic logic and structured text. No hosted AI service is required.

## Data and provenance

Records, customers, catalogs and transcripts in this portfolio are synthetic. These runnable demonstrations are intended for code review, experimentation and technical interviews.
