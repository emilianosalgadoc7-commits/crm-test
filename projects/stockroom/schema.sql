CREATE TABLE inventory(sku TEXT PRIMARY KEY, site TEXT NOT NULL, units INTEGER NOT NULL CHECK(units>=0));
CREATE TABLE holds(id INTEGER PRIMARY KEY, owner TEXT NOT NULL, sku TEXT NOT NULL REFERENCES inventory, qty INTEGER NOT NULL CHECK(qty>0), state TEXT NOT NULL CHECK(state IN ('held','released')));
CREATE INDEX owner_holds ON holds(owner,state,id DESC);
