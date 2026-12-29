"""Read a bounded CSV batch at a time. A failed batch rolls back and is safe to replay."""
import csv
import itertools
import sqlite3
from lab.core import InputError, transaction


def import_csv(db,module,stream,batch_size=1000):
    if not hasattr(module, "ingest"):
        raise InputError("This project does not accept external CSV feeds.")
    reader = csv.DictReader(stream)
    if reader.fieldnames != list(module.FIELDS):
        raise InputError(f"Expected CSV header: {','.join(module.FIELDS)}")
    seen = changed = 0
    while batch := list(itertools.islice(reader,batch_size)):
        with transaction(db):
            for index,row in enumerate(batch):
                try:
                    if None in row or not all(isinstance(s,str) and s.strip() for s in row.values()):
                        raise InputError("Missing or extra fields")
                    changed += int(module.ingest(db,row))
                except (InputError, sqlite3.IntegrityError) as exc:
                    raise InputError(f"Record {seen+index+1}: {exc}. {seen} earlier records committed.") from exc
        seen += len(batch)
    return seen,changed


def export_sales(db,stream):
    writer = csv.writer(stream)
    writer.writerow(("request_id","destination","sku","units","queued_at"))
    for row in db.execute("""SELECT r.id,r.destination,l.sku,l.units,q.queued_at FROM sales_queue q
         JOIN rfqs r ON r.id=q.rfq JOIN lines l ON l.rfq=r.id ORDER BY r.id,l.sku"""):
        # Escape spreadsheet formulas when a field came from chat.
        writer.writerow(("'" + v if isinstance(v,str) and v.lstrip().startswith(("=", "+", "-", "@")) else v for v in row))
