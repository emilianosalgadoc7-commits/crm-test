"""Isolated SQLite capacity run on synthetic domain rows. No chat tokens or API traffic."""
import argparse
import json
import platform
import sqlite3
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lab.core import PROJECTS, app, setup, transaction

# Each row is inserted into an application's actual schema. The lookup matches the
# corresponding operational access pattern and probes an existing key late in the dataset.
CASES = {
    "quote_desk": ("rfqs", "INSERT INTO rfqs SELECT n,'b'||(n%50000),'MX','submitted' FROM nums",
                   "SELECT id FROM rfqs WHERE buyer=? ORDER BY id DESC LIMIT 10", lambda n: ("b"+str(n%50000),)),
    "stockroom": ("inventory","INSERT INTO inventory SELECT 'sku'||n,'A1',50 FROM nums",
                  "SELECT units FROM inventory WHERE sku=?",lambda n: ("sku"+str(n),)),
    "parcel_trace": ("scans","INSERT INTO scans SELECT 'e'||n, 'P'||(n%1000),printf('%012d',n),'in transit','HUB' FROM nums",
                     "SELECT happened,status FROM scans WHERE tracking=? ORDER BY happened DESC,carrier_event DESC LIMIT 10",lambda n:("P"+str(n%1000),)),
    "slot_book": ("slots","INSERT INTO slots SELECT n,'R'||(n%1000),printf('%012d',n) FROM nums",
                  """SELECT id FROM slots s WHERE room=? AND NOT EXISTS (SELECT 1 FROM bookings b WHERE b.slot=s.id AND b.active=1)
                  ORDER BY begins LIMIT 8""",lambda n:("R"+str(n%1000),)),
    "runbook_desk": ("articles","INSERT INTO articles SELECT n,'run-'||n,1,'Runbook '||n,'Shipment checklist for zone '||n FROM nums",
                     "SELECT rowid FROM search_index WHERE search_index MATCH ? LIMIT 3",lambda n:(str(n),)),
    "receivables": ("invoices","INSERT INTO invoices SELECT 'I'||n,'A'||(n%1000),10000,0,'2026-01-01' FROM nums",
                    "SELECT SUM(amount_cents-applied_cents) FROM invoices WHERE account=? AND applied_cents<amount_cents",lambda n:("A"+str(n%1000),)),
    "incident_room": ("incidents","INSERT INTO incidents SELECT n,'T'||(n%1000),'Alert '||n,'open',NULL FROM nums",
                      "SELECT id FROM incidents WHERE team=? AND state='open' ORDER BY id DESC LIMIT 10",lambda n:("T"+str(n%1000),)),
    "ledger_gate": ("entries","INSERT INTO entries SELECT CASE n%2 WHEN 1 THEN 'bank' ELSE 'books' END,printf('R%012d',(n+1)/2),'USD',9900 FROM nums",
                    "SELECT source,cents FROM entries WHERE ref=? ORDER BY source",lambda n:(f'R{(n+1)//2:012}',)),
    "signal_replay": ("bars","INSERT INTO bars SELECT 'S'||(n%128),strftime('%Y-%m-%dT%H:%M:%S+00:00',n,'unixepoch'),100000+n%500 FROM nums",
                      "SELECT close_micros FROM bars WHERE symbol=? ORDER BY ts DESC LIMIT 100",lambda n:("S"+str(n%128),)),
    "catalog_history": ("catalog_versions","INSERT INTO catalog_versions SELECT 'P'||n,'2026-01-01T00:00:00+00:00',NULL,500,'Widget' FROM nums",
                       """SELECT price_cents FROM catalog_versions WHERE sku=? AND valid_from<=? AND (valid_to IS NULL OR valid_to>?)
                        ORDER BY valid_from DESC LIMIT 1""",lambda n:("P"+str(n),"2026-04-01","2026-04-01")),
}
PARENTS = {"parcel_trace": "INSERT INTO parcels SELECT 'P'||n,'demo','carrier' FROM nums",
           "slot_book":"INSERT INTO rooms SELECT 'R'||n,'room '||n FROM nums",
           "receivables":"INSERT INTO accounts SELECT 'A'||n,'owner'||n FROM nums",
           "incident_room":"INSERT INTO teams SELECT 'T'||n FROM nums"}
SEQ = "WITH RECURSIVE nums(n) AS (SELECT ? UNION ALL SELECT n+1 FROM nums WHERE n<?) "


def run(name,count):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)/"capacity.db"
        db = setup(name,path)
        table,insert,query,args = CASES[name]
        start = time.perf_counter()
        if name in PARENTS:
            db.execute(SEQ+PARENTS[name],(0,999))
        for first in range(1,count+1,25000):
            with transaction(db):
                db.execute(SEQ+insert,(first,min(count, first+24999)))
        written = db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        assert written == count
        db.execute("ANALYZE")
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        seconds = time.perf_counter()-start
        samples = []
        plan = [r[3] for r in db.execute("EXPLAIN QUERY PLAN "+query,args(count))]
        for i in range(30):
            before = time.perf_counter_ns()
            rows = db.execute(query,args(max(1,count-i*17))).fetchall()
            assert rows
            samples.append((time.perf_counter_ns()-before)/1e6)
        db.close()
        return {"project":name,"table":table,"rows":written,"load_and_analyze_seconds":round(seconds,2),
                "database_mib":round(path.stat().st_size/2**20,1),"lookup_sql":query,"query_plan":plan,
                "warm_30_lookup_median_ms":round(statistics.median(samples),4)}


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows",type=int,default=2000000)
    parser.add_argument("--project",choices=PROJECTS)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if args.rows<1:
        parser.error("rows must be positive")
    result={"python":platform.python_version(),"sqlite":sqlite3.sqlite_version,"machine":platform.machine(),
            "method":"Sequential bulk SQL into isolated real schemas; count checked, 30 warm read queries; synthetic workload.","runs":[]}
    for name in ([args.project] if args.project else PROJECTS):
        entry=run(name,args.rows)
        result["runs"].append(entry)
        print(json.dumps(entry),flush=True)
        if args.output:
            args.output.write_text(json.dumps(result,indent=2)+"\n")
