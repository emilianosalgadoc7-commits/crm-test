from lab.core import InputError, output, positive, timestamp, words
TITLE = "Catalog History"
SUMMARY = "Track effective-dated product versions and reconstruct the catalog at a past instant."
FIELDS = ("sku","as_of","price_cents","label")
HELP = "asof SKU timestamp | history SKU"
DEMO = ["history A100","asof A100 2026-01-15T00:00:00Z"]


def ingest(db,row):
    sku, at = row["sku"], timestamp(row["as_of"])
    state = (positive(row["price_cents"]),row["label"])
    watermark = db.execute("SELECT last_seen FROM observations WHERE sku=?", (sku,)).fetchone()
    if watermark and at <= watermark[0]:
        old = db.execute("""SELECT price_cents,label FROM catalog_versions WHERE sku=? AND valid_from<=?
            AND (valid_to IS NULL OR valid_to>?) ORDER BY valid_from DESC LIMIT 1""",(sku,at,at)).fetchone()
        if old and tuple(old) == state:
            return False
        raise InputError("Conflicting historical observation; correct the source and rebuild")
    current = db.execute("SELECT price_cents,label FROM catalog_versions WHERE sku=? AND valid_to IS NULL", (sku,)).fetchone()
    changed = not current or tuple(current) != state
    if changed:
        db.execute("UPDATE catalog_versions SET valid_to=? WHERE sku=? AND valid_to IS NULL",(at,sku))
        db.execute("INSERT INTO catalog_versions VALUES(?,?,NULL,?,?)",(sku,at,*state))
    db.execute("INSERT INTO observations VALUES(?,?) ON CONFLICT(sku) DO UPDATE SET last_seen=excluded.last_seen",(sku,at))
    return changed


def seed(db):
    for day,price in [("2026-01-01",8900),("2026-02-01",9300)]:
        ingest(db,dict(zip(FIELDS,("A100",day+"T00:00:00Z",price,"Thermal sensor"))))


def report(db,text):
    match words(text):
        case ["history",sku]:
            return output(db.execute("SELECT valid_from,COALESCE(valid_to,'current'),price_cents,label FROM catalog_versions WHERE sku=? ORDER BY valid_from DESC LIMIT 20",(sku,)))
        case ["asof",sku,at]:
            at = timestamp(at)
            return output(db.execute("""SELECT sku,price_cents,label FROM catalog_versions WHERE sku=? AND valid_from<=?
                AND (valid_to IS NULL OR valid_to>?) ORDER BY valid_from DESC LIMIT 1""",(sku,at,at)))
        case _:
            return HELP
