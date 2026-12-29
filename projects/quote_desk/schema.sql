CREATE TABLE parts(sku TEXT PRIMARY KEY, description TEXT NOT NULL);
CREATE TABLE rfqs(id INTEGER PRIMARY KEY, buyer TEXT NOT NULL, destination TEXT, status TEXT NOT NULL CHECK(status IN ('draft','submitted')));
CREATE UNIQUE INDEX one_draft_per_buyer ON rfqs(buyer) WHERE status='draft';
CREATE INDEX buyer_history ON rfqs(buyer,id DESC);
CREATE TABLE lines(rfq INTEGER NOT NULL REFERENCES rfqs, sku TEXT NOT NULL REFERENCES parts, units INTEGER NOT NULL CHECK(units>0), PRIMARY KEY(rfq,sku)) WITHOUT ROWID;
CREATE TABLE sales_queue(rfq INTEGER PRIMARY KEY REFERENCES rfqs, queued_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
