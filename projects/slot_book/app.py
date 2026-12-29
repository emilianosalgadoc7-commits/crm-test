import sqlite3
from lab.core import output, positive, words

TITLE = "Slot Book"
SUMMARY = "Find bookable equipment slots, enforce exclusive bookings and reclaim canceled slots."
HELP = "slots room | book slot_id | mine | cancel booking_id"
DEMO = ["slots STUDIO", "book 1", "mine", "cancel 1", "slots STUDIO"]


def seed(db):
    db.execute("INSERT OR IGNORE INTO rooms VALUES('STUDIO','Prototype studio')")
    db.executemany("INSERT OR IGNORE INTO slots(id,room,begins) VALUES(?,'STUDIO',?)",
                   [(1, "2030-02-04T10:00:00+00:00"), (2, "2030-02-04T11:00:00+00:00")])


def respond(db, actor, text):
    match words(text):
        case ["slots", room]:
            return output(db.execute("""SELECT s.id,s.begins FROM slots s WHERE s.room=? AND NOT EXISTS
                (SELECT 1 FROM bookings b WHERE b.slot=s.id AND b.active=1) ORDER BY s.begins LIMIT 8""", (room.upper(),)))
        case ["book", value]:
            key = positive(value)
            if not db.execute("SELECT 1 FROM slots WHERE id=?", (key,)).fetchone():
                return "Unknown slot."
            try:
                row = db.execute("INSERT INTO bookings(slot,owner,active) VALUES(?,?,1)", (key, actor))
            except sqlite3.IntegrityError:
                return "Slot already booked. Choose another."
            return f"Confirmed booking {row.lastrowid}."
        case ["mine"]:
            return output(db.execute("""SELECT b.id,s.room,s.begins FROM bookings b JOIN slots s ON s.id=b.slot
                WHERE owner=? AND active=1 ORDER BY b.id DESC LIMIT 10""", (actor,)))
        case ["cancel", value]:
            changed = db.execute("UPDATE bookings SET active=0 WHERE id=? AND owner=? AND active=1", (positive(value), actor))
            return "Booking canceled." if changed.rowcount else "Active booking not found."
        case _:
            return HELP
