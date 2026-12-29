CREATE TABLE parcels(tracking TEXT PRIMARY KEY, recipient TEXT NOT NULL, carrier TEXT NOT NULL);
CREATE INDEX parcel_recipient ON parcels(recipient,tracking);
CREATE TABLE scans(carrier_event TEXT PRIMARY KEY, tracking TEXT NOT NULL REFERENCES parcels, happened TEXT NOT NULL, status TEXT NOT NULL, location TEXT NOT NULL);
CREATE INDEX tracking_timeline ON scans(tracking,happened DESC,carrier_event DESC);
