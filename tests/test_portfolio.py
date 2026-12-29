import csv
import io
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lab.core import PROJECTS, InputError, app, canned, handle, setup, transaction
from lab.files import import_csv, export_sales
from lab.telegram import process
from projects.signal_replay.app import replay


class PortfolioTests(unittest.TestCase):
    def project(self,name):
        module = app(name)
        db = setup(name,":memory:")
        self.addCleanup(db.close)
        canned(db,module)
        return db,module

    def test_demo_entrypoints(self):
        for name in PROJECTS:
            with self.subTest(name=name):
                r = subprocess.run([sys.executable,"-m","lab",name,"demo"],capture_output=True,text=True,check=True)
                self.assertIn("> ",r.stdout)

    def test_request_replay_is_bound_to_original_command(self):
        db,m=self.project("quote_desk")
        for i,t in enumerate(m.DEMO[:6]):
            reply=handle(db,m,"demo",str(i),t)
            self.assertEqual(reply,handle(db,m,"demo",str(i),t))
        with self.assertRaises(InputError):
            handle(db,m,"demo","0","destination UK")
        self.assertEqual(1,db.execute("SELECT COUNT(*) FROM sales_queue").fetchone()[0])
        s=io.StringIO()
        export_sales(db,s)
        self.assertEqual(["AX-10","BX-02"], [r["sku"] for r in csv.DictReader(io.StringIO(s.getvalue()))])

    def test_incomplete_rfq(self):
        db,m=self.project("quote_desk")
        handle(db,m,"demo","a","new")
        self.assertIn("before submitting",handle(db,m,"demo","b","submit"))
        self.assertEqual(db.execute("SELECT count(*) FROM sales_queue").fetchone()[0],0)

    def test_concurrent_inventory_reservations(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"inventory.db"
            m=app("stockroom")
            db=setup("stockroom",path)
            canned(db,m)
            try:
                barrier=threading.Barrier(2)
                def buy(actor):
                    conn=setup("stockroom",path)
                    try:
                        barrier.wait(timeout=10)
                        return handle(conn,m,actor,"once","hold FILTER 9")
                    finally:
                        conn.close()
                with ThreadPoolExecutor(2) as pool:
                    replies=list(pool.map(buy,("a","b")))
                self.assertEqual(1,sum(r.startswith("Hold ") for r in replies))
                self.assertEqual(3,db.execute("SELECT units FROM inventory WHERE sku='FILTER'").fetchone()[0])
            finally:
                db.close()

    def test_booking_competition_and_cancel(self):
        db,m=self.project("slot_book")
        self.assertIn("Confirmed",handle(db,m,"a","1","book 1"))
        self.assertIn("already booked",handle(db,m,"b","1","book 1"))
        self.assertIn("not found",handle(db,m,"b","2","cancel 1"))
        handle(db,m,"a","2","cancel 1")
        self.assertIn("Confirmed booking 2",handle(db,m,"b","3","book 1"))

    def test_event_time_and_privacy(self):
        db,m=self.project("parcel_trace")
        feed=m.FIELDS
        with transaction(db):
            m.ingest(db,dict(zip(feed,["late","PK-101","2026-01-04T08:00:00+00:00","Sorting","Hub A"])))
        self.assertIn("In transit",handle(db,m,"demo","x","track PK-101"))
        self.assertNotIn("In transit",handle(db,m,"stranger","x","track PK-101"))

    def test_search_revisions_replace_index(self):
        db,m=self.project("runbook_desk")
        with transaction(db):
            m.ingest(db,{"slug":"delay","version":2,"title":"New label","body":"Escalate lost parcels."})
        self.assertIn("No matching",handle(db,m,"demo","a","find shipment"))
        self.assertIn("delay | 2",handle(db,m,"demo","b","find parcels"))

    def test_remittance_integrity_and_scope(self):
        db,m=self.project("receivables")
        with self.assertRaises(InputError),transaction(db):
            m.ingest(db,dict(zip(m.FIELDS,("PAY-X","INV-17",10001))))
        self.assertEqual("Open balance: USD 100.00",handle(db,m,"demo","a","balance"))
        self.assertEqual("No matching records.",handle(db,m,"stranger","a","invoice INV-17"))

    def test_incident_auth_and_state(self):
        db,m=self.project("incident_room")
        for actor,text in [("demo","open broken feed"),("oncall","claim 1"),("demo","resolve 1")]:
            handle(db,m,actor,text,text)
        self.assertIn("claimed",handle(db,m,"demo","a","queue"))
        handle(db,m,"oncall","r","resolve 1")
        self.assertIn("resolved",handle(db,m,"demo","b","trail 1"))
        self.assertIn("membership required",handle(db,m,"stranger","c","trail 1"))

    def test_feed_idempotency_and_partial_restart(self):
        db,m=self.project("ledger_gate")
        header="source,ref,currency,cents\n"
        data="bank,X,USD,12\nbooks,X,USD,12\nbank,Y,USD,100\nbank,X,USD,999\n"
        with self.assertRaisesRegex(InputError,"2 earlier records committed"):
            import_csv(db,m,io.StringIO(header+data),2)
        self.assertEqual(0,db.execute("SELECT count(*) FROM entries WHERE ref='Y'").fetchone()[0])
        self.assertEqual((3,1),import_csv(db,m,io.StringIO(header+data.rsplit("bank,X,USD,999",1)[0]),2))
        self.assertIn("amount mismatch",m.report(db,"exceptions"))
        self.assertIn("missing books",m.report(db,"exceptions"))

    def test_signal_timing_and_fee(self):
        # Jump to 20 triggers entry after the jump; only 20 -> 10 is held.
        count,trades,equity,dd=replay([10,10,20,10],2,100)
        self.assertEqual((count,trades),(4,2))
        self.assertAlmostEqual(equity,0.99*0.5*0.99)
        self.assertAlmostEqual(dd,1-equity)

    def test_catalog_half_open_intervals(self):
        db,m=self.project("catalog_history")
        self.assertIn("9300",m.report(db,"asof A100 2026-02-01T00:00:00Z"))
        self.assertIn("8900",m.report(db,"asof A100 2026-01-31T23:59:59Z"))
        with self.assertRaises(InputError),transaction(db):
            m.ingest(db,dict(zip(m.FIELDS,("A100","2026-01-20T00:00:00Z",9200,"Thermal sensor"))))

    def test_telegram_private_identity_and_replay(self):
        db,m=self.project("stockroom")
        sent=[]
        def fake(method,payload):
            sent.append((method,payload))
        update={"update_id":17,"message":{"text":"hold FILTER 4","from":{"id":123},"chat":{"type":"private","id":123}}}
        process(db,m,update,{"123":"demo"},fake)
        process(db,m,update,{"123":"demo"},fake)
        self.assertEqual(sent[0],sent[1])
        self.assertEqual("sendMessage",sent[0][0])
        self.assertEqual(8,db.execute("SELECT units FROM inventory WHERE sku='FILTER'").fetchone()[0])
        update["message"]["chat"]["type"]="group"
        process(db,m,update,{"123":"demo"},fake)
        self.assertEqual(2,len(sent))

    def test_project_database_guard(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"test.db"
            setup("stockroom",path).close()
            with self.assertRaises(InputError):
                setup("slot_book",path)


if __name__ == "__main__":
    unittest.main()
