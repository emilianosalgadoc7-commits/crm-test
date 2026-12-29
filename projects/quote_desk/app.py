from lab.core import InputError, output, positive, words

TITLE = "Quote Desk"
SUMMARY = "Build a multi-line industrial parts request, confirm its destination and release it to sales."
HELP = "new | add SKU quantity | destination country | review | submit | history"
DEMO = ["new", "add AX-10 14", "add BX-02 8", "destination Mexico", "review", "submit", "history"]


def seed(db):
    db.executemany("INSERT OR IGNORE INTO parts VALUES(?,?)",
                   [("AX-10", "Flange adapter"), ("BX-02", "Drive belt")])


def respond(db, actor, text):
    args = words(text)
    cmd = args[0].lower() if args else ""
    args = args[1:]
    if cmd == "history":
        return output(db.execute("SELECT id,destination,status FROM rfqs WHERE buyer=? ORDER BY id DESC LIMIT 10", (actor,)))
    if cmd not in {"new", "add", "destination", "review", "submit"}:
        return HELP
    draft = db.execute("SELECT id,destination FROM rfqs WHERE buyer=? AND status='draft'", (actor,)).fetchone()
    if cmd == "new":
        if not draft:
            db.execute("INSERT INTO rfqs(buyer,status) VALUES(?,'draft')", (actor,))
        return "Draft open. Add a line with: add AX-10 14"
    if not draft:
        return "Start a request with: new"
    key, destination = draft
    if cmd == "add" and len(args) == 2:
        sku, qty = args[0].upper(), positive(args[1], 1000000)
        if not db.execute("SELECT 1 FROM parts WHERE sku=?", (sku,)).fetchone():
            return "Unknown part. Check your SKU."
        db.execute("INSERT INTO lines VALUES(?,?,?) ON CONFLICT(rfq,sku) DO UPDATE SET units=excluded.units", (key, sku, qty))
        return f"Saved {qty} × {sku}. Adding the same SKU replaces its quantity."
    if cmd == "destination" and args:
        db.execute("UPDATE rfqs SET destination=? WHERE id=?", (" ".join(args), key))
        return "Destination saved. Type review."
    lines = list(db.execute("SELECT sku,units FROM lines WHERE rfq=? ORDER BY sku", (key,)))
    if cmd == "review":
        return f"RFQ {key} → {destination or 'destination needed'}\n" + output(lines, "No lines yet.") + "\nType submit when correct."
    if cmd == "submit":
        if not destination or not lines:
            raise InputError("Add a part and a destination before submitting.")
        db.execute("UPDATE rfqs SET status='submitted' WHERE id=?", (key,))
        db.execute("INSERT INTO sales_queue(rfq) VALUES(?)", (key,))
        return f"RFQ {key} is queued for sales review. Pricing comes from sales."
    return HELP
