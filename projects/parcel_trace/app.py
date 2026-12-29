from lab.core import InputError, output, timestamp, words

TITLE = "Parcel Trace"
SUMMARY = "Answer shipment questions from a carrier scan feed, including late-arriving scans."
HELP = "shipments | track reference | timeline reference"
DEMO = ["shipments", "track PK-101", "timeline PK-101"]
FIELDS = ("event", "tracking", "timestamp", "status", "location")


def ingest(db, row):
    values = (row["event"], row["tracking"], timestamp(row["timestamp"]), row["status"], row["location"])
    old = db.execute("SELECT * FROM scans WHERE carrier_event=?", (values[0],)).fetchone()
    if old:
        if tuple(old) != values:
            raise InputError("Carrier event reused with different data")
        return False
    db.execute("INSERT INTO scans VALUES(?,?,?,?,?)", values)
    return True


def seed(db):
    db.execute("INSERT OR IGNORE INTO parcels VALUES('PK-101','demo','Example Freight')")
    for e, time, status, place in [("S1","07:00","Accepted","Hub A"), ("S2","12:00","In transit","Hub B")]:
        ingest(db, dict(zip(FIELDS,[e,"PK-101",f"2026-01-04T{time}:00+00:00",status,place])))


def respond(db, actor, text):
    match words(text):
        case ["shipments"]:
            return output(db.execute("SELECT tracking,carrier FROM parcels WHERE recipient=? ORDER BY tracking LIMIT 10", (actor,)))
        case [cmd, ref] if cmd in {"track", "timeline"}:
            return output(db.execute("""SELECT s.happened,s.status,s.location FROM parcels p JOIN scans s USING(tracking)
                WHERE p.recipient=? AND p.tracking=? ORDER BY s.happened DESC,s.carrier_event DESC LIMIT ?""",
                (actor, ref, 1 if cmd == "track" else 10)))
        case _:
            return HELP
