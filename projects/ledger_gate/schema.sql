CREATE TABLE entries(source TEXT NOT NULL CHECK(source IN ('bank','books')), ref TEXT NOT NULL, currency TEXT NOT NULL, cents INTEGER NOT NULL CHECK(cents<>0), PRIMARY KEY(source,ref)) WITHOUT ROWID;
CREATE INDEX by_reference ON entries(ref,source);
