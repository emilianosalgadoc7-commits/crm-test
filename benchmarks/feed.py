"""End-to-end reconciliation benchmark using the normal CSV importer and reporting code."""
import argparse
import csv
import json
from pathlib import Path
import sys
import tempfile
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab.core import app, setup
from lab.files import import_csv


def run(pairs):
    module = app("ledger_gate")
    with tempfile.TemporaryDirectory() as tmp:
        feed = Path(tmp)/"events.csv"
        with feed.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(module.FIELDS)
            for n in range(pairs):
                writer.writerow(("bank",f"T{n:09}","USD",100+n%900))
                writer.writerow(("books",f"T{n:09}","USD",100+n%900+(n==pairs-1)))
        db = setup("ledger_gate",Path(tmp)/"engine.db")
        try:
            begin=perf_counter()
            with feed.open(newline="") as stream:
                seen, changed = import_csv(db,module,stream)
            imported=perf_counter()
            exceptions=module.report(db,"exceptions")
            done=perf_counter()
            count=db.execute("SELECT count(*) FROM entries").fetchone()[0]
            assert seen==changed==count==2*pairs
            assert exceptions==f"T{pairs-1:09} | amount mismatch"
            return {"input_records":seen,"stored_records":count,"batch_size":1000,
                    "input_bytes":feed.stat().st_size,"import_seconds":round(imported-begin,3),
                    "reconciliation_seconds":round(done-imported,3),"exception":exceptions}
        finally:
            db.close()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pairs", type=int, default=1000000)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    if args.pairs < 1:
        p.error("pairs must be positive")
    result=json.dumps(run(args.pairs),indent=2)+"\n"
    print(result,end="")
    if args.output:
        args.output.write_text(result)
