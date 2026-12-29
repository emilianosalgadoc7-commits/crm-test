from lab.core import InputError, output, positive, words

TITLE = "Receivables Desk"
SUMMARY = "Explain outstanding invoices against an idempotent remittance feed, in integer cents."
HELP = "balance | open | invoice reference"
DEMO = ["balance", "open", "invoice INV-17"]
FIELDS = ("payment", "invoice", "cents")


def ingest(db, row):
    data = (row["payment"], row["invoice"], positive(row["cents"]))
    prior = db.execute("SELECT * FROM remittances WHERE ref=?", (data[0],)).fetchone()
    if prior:
        if tuple(prior) != data:
            raise InputError("Conflicting remittance reference")
        return False
    invoice = db.execute("""UPDATE invoices SET applied_cents=applied_cents+? WHERE ref=?
                        AND amount_cents-applied_cents>=?""", (data[2], data[1], data[2]))
    if invoice.rowcount != 1:
        raise InputError("Unknown invoice or excess payment")
    db.execute("INSERT INTO remittances VALUES(?,?,?)", data)
    return True


def seed(db):
    db.execute("INSERT OR IGNORE INTO accounts VALUES('AC-1','demo')")
    db.execute("INSERT OR IGNORE INTO invoices VALUES('INV-17','AC-1',12500,0,'2026-03-01')")
    ingest(db, {"payment":"PAY-44","invoice":"INV-17","cents":"2500"})


def respond(db, actor, text):
    table = " FROM invoices i JOIN accounts a ON a.id=i.account WHERE a.owner=? "
    match words(text):
        case ["balance"]:
            cents = db.execute("SELECT COALESCE(SUM(amount_cents-applied_cents),0)" + table +
                               "AND applied_cents<amount_cents", (actor,)).fetchone()[0]
            return f"Open balance: USD {cents//100}.{cents%100:02d}"
        case ["open"]:
            return output(db.execute("SELECT i.ref,due,amount_cents-applied_cents AS outstanding_cents"+table+
                "AND applied_cents<amount_cents ORDER BY due,i.ref LIMIT 10", (actor,)))
        case ["invoice", ref]:
            return output(db.execute("SELECT ref,due,amount_cents,applied_cents,amount_cents-applied_cents"+table+"AND ref=?", (actor,ref)))
        case _:
            return HELP
