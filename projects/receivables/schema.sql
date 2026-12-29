CREATE TABLE accounts(id TEXT PRIMARY KEY, owner TEXT NOT NULL UNIQUE);
CREATE TABLE invoices(ref TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts, amount_cents INTEGER NOT NULL CHECK(amount_cents>0), applied_cents INTEGER NOT NULL DEFAULT 0 CHECK(applied_cents BETWEEN 0 AND amount_cents), due TEXT NOT NULL);
CREATE INDEX open_invoices ON invoices(account,due,ref) WHERE applied_cents<amount_cents;
CREATE TABLE remittances(ref TEXT PRIMARY KEY, invoice TEXT NOT NULL REFERENCES invoices, cents INTEGER NOT NULL CHECK(cents>0));
