from lab.core import output, positive, words

TITLE = "Stockroom"
SUMMARY = "Reserve warehouse stock without overselling, inspect holds and release inventory."
HELP = "stock SKU | hold SKU units | mine | release hold_id"
DEMO = ["stock FILTER", "hold FILTER 5", "mine", "release 1", "stock FILTER"]


def seed(db):
    db.executemany("INSERT OR IGNORE INTO inventory VALUES(?,?,?)", [("FILTER", "A1", 12), ("PUMP", "B4", 4)])


def respond(db, actor, text):
    match words(text):
        case ["stock", sku]:
            return output(db.execute("SELECT sku,site,units FROM inventory WHERE sku=?", (sku.upper(),)))
        case ["hold", sku, units]:
            sku, qty = sku.upper(), positive(units)
            changed = db.execute("UPDATE inventory SET units=units-? WHERE sku=? AND units>=?", (qty, sku, qty))
            if not changed.rowcount:
                return "Stock unavailable. No hold created."
            hold = db.execute("INSERT INTO holds(owner,sku,qty,state) VALUES(?,?,?,'held')", (actor, sku, qty))
            return f"Hold {hold.lastrowid} reserved {qty} × {sku}."
        case ["mine"]:
            return output(db.execute("SELECT id,sku,qty FROM holds WHERE owner=? AND state='held' ORDER BY id DESC LIMIT 10", (actor,)))
        case ["release", hold_id]:
            row = db.execute("UPDATE holds SET state='released' WHERE id=? AND owner=? AND state='held' RETURNING sku,qty",
                             (positive(hold_id), actor)).fetchone()
            if not row:
                return "Active hold not found."
            db.execute("UPDATE inventory SET units=units+? WHERE sku=?", (row['qty'], row['sku']))
            return "Hold released. Inventory restored."
        case _:
            return HELP
