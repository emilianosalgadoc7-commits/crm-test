"""One database per application. Transactions and replay protection at the boundary."""
import importlib
import shlex
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from lab.phrases import normalize

BOTS = ("quote_desk", "stockroom", "parcel_trace", "slot_book", "runbook_desk",
        "receivables", "incident_room")
PROJECTS = BOTS + ("ledger_gate", "signal_replay", "catalog_history")


class InputError(ValueError):
    """An expected, user-correctable domain error."""


def app(name):
    if name not in PROJECTS:
        raise InputError("Unknown project")
    return importlib.import_module(f"projects.{name}.app")


def connect(path):
    db = sqlite3.connect(path, timeout=15, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    return db


@contextmanager
def transaction(db) -> Iterator[None]:
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def setup(name, path):
    module = app(name)
    db = connect(path)
    try:
        with transaction(db):
            db.execute("CREATE TABLE IF NOT EXISTS installation(project TEXT PRIMARY KEY)")
            present = db.execute("SELECT project FROM installation").fetchone()
            if present and present[0] != name:
                raise InputError(f"This database belongs to {present[0]}")
            if not present:
                db.execute("INSERT INTO installation VALUES (?)", (name,))
                db.execute("""CREATE TABLE receipts(actor TEXT, event TEXT, body TEXT NOT NULL,
                           response TEXT NOT NULL, PRIMARY KEY(actor,event)) WITHOUT ROWID""")
                schema = Path(module.__file__).with_name("schema.sql").read_text()
                statement = ""
                for line in schema.splitlines(keepends=True):
                    statement += line
                    if sqlite3.complete_statement(statement):
                        db.execute(statement)
                        statement = ""
                if statement.strip():
                    raise RuntimeError("Incomplete schema")
        return db
    except BaseException:
        db.close()
        raise


def handle(db, module, actor, event, body):
    if not all(isinstance(v, str) and v.strip() and len(v) <= n
               for v, n in ((actor, 160), (event, 160), (body, 4000))):
        raise InputError("Invalid identity, event ID or text")
    with transaction(db):
        old = db.execute("SELECT body,response FROM receipts WHERE actor=? AND event=?",
                         (actor, event)).fetchone()
        if old:
            if old["body"] != body:
                raise InputError("Event ID already used for different text")
            return old["response"]
        db.execute("SAVEPOINT command")
        try:
            project = module.__package__.split(".")[-1]
            reply = module.respond(db, actor, normalize(project, body))
        except InputError as exc:
            db.execute("ROLLBACK TO command")
            reply = str(exc)
        db.execute("RELEASE command")
        db.execute("INSERT INTO receipts VALUES(?,?,?,?)", (actor, event, body, reply))
        return reply


def words(text):
    try:
        return shlex.split(text)
    except ValueError:
        raise InputError("Close the quotation marks and try again.") from None


def positive(text, limit=10**9):
    if not str(text).isascii() or not str(text).isdecimal() or len(str(text)) > 12:
        raise InputError("Enter a positive whole number.")
    n = int(text)
    if not 1 <= n <= limit:
        raise InputError(f"Enter a whole number from 1 to {limit}.")
    return n


def timestamp(value):
    try:
        d = datetime.fromisoformat(value)
        if d.tzinfo is None:
            raise ValueError()
        return d.astimezone(timezone.utc).isoformat(timespec="seconds")
    except (ValueError, OverflowError):
        raise InputError("Use an ISO 8601 timestamp with a time zone.") from None


def output(rows, empty="No matching records."):
    return "\n".join(" | ".join(str(v) for v in row) for row in rows) or empty


def canned(db, module):
    with transaction(db):
        module.seed(db)
