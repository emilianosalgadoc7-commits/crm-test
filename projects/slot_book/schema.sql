CREATE TABLE rooms(code TEXT PRIMARY KEY, label TEXT NOT NULL);
CREATE TABLE slots(id INTEGER PRIMARY KEY, room TEXT NOT NULL REFERENCES rooms, begins TEXT NOT NULL, UNIQUE(room,begins));
CREATE TABLE bookings(id INTEGER PRIMARY KEY, slot INTEGER NOT NULL REFERENCES slots, owner TEXT NOT NULL, active INTEGER NOT NULL CHECK(active IN (0,1)));
CREATE UNIQUE INDEX single_booking ON bookings(slot) WHERE active=1;
CREATE INDEX bookings_owner ON bookings(owner,active,id);
