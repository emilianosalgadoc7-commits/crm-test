CREATE TABLE bars(symbol TEXT NOT NULL, ts TEXT NOT NULL, close_micros INTEGER NOT NULL CHECK(close_micros>0), PRIMARY KEY(symbol,ts)) WITHOUT ROWID;
