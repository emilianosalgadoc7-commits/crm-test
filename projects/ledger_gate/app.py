import re
from lab.core import InputError, output
TITLE = "Ledger Gate"
SUMMARY = "Reconcile two streaming payment feeds and surface missing references, currency differences and amount mismatches."
FIELDS = ("source", "ref", "currency", "cents")
DEMO = ["exceptions", "audit T-1", "audit T-2"]
HELP = "exceptions | audit transaction_reference"


def ingest(db, row):
    raw = str(row["cents"])
    if not re.fullmatch(r"-?[0-9]{1,12}", raw) or not int(raw):
        raise InputError("Amount must be nonzero signed integer cents")
    vals = (row["source"], row["ref"], row["currency"].upper(), int(raw))
    if vals[0] not in {"bank","books"} or not re.fullmatch("[A-Z]{3}", vals[2]):
        raise InputError("Unknown source or invalid currency")
    old = db.execute("SELECT currency,cents FROM entries WHERE source=? AND ref=?", vals[:2]).fetchone()
    if old and tuple(old) != vals[2:]:
        raise InputError("Conflicting transaction from same source")
    return bool(db.execute("INSERT OR IGNORE INTO entries VALUES(?,?,?,?)", vals).rowcount)


def seed(db):
    for src,ref,cents in [("bank","T-1",9800),("books","T-1",9800),("bank","T-2",9900),("books","T-2",9100),("books","T-3",420)]:
        ingest(db, dict(zip(FIELDS,(src,ref,"USD",cents))))


def report(db, text):
    if text == "exceptions":
        return output(db.execute("""SELECT ref,CASE WHEN count(*)=1 THEN 'missing '||CASE min(source) WHEN 'bank' THEN 'books' ELSE 'bank' END
            WHEN min(currency)<>max(currency) THEN 'currency mismatch' ELSE 'amount mismatch' END AS issue
            FROM entries GROUP BY ref HAVING count(*)=1 OR min(currency)<>max(currency) OR min(cents)<>max(cents)
            ORDER BY ref LIMIT 100"""), "Feeds reconcile.")
    if text.startswith("audit "):
        return output(db.execute("SELECT source,currency,cents FROM entries WHERE ref=? ORDER BY source", (text[6:],)))
    return HELP
