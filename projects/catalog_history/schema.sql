CREATE TABLE catalog_versions(sku TEXT NOT NULL, valid_from TEXT NOT NULL, valid_to TEXT, price_cents INTEGER NOT NULL CHECK(price_cents>0), label TEXT NOT NULL, PRIMARY KEY(sku,valid_from), CHECK(valid_to IS NULL OR valid_to>valid_from)) WITHOUT ROWID;
CREATE UNIQUE INDEX one_current_version ON catalog_versions(sku) WHERE valid_to IS NULL;
CREATE TABLE observations(sku TEXT PRIMARY KEY, last_seen TEXT NOT NULL);
