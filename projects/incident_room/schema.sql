CREATE TABLE teams(name TEXT PRIMARY KEY);
CREATE TABLE members(actor TEXT PRIMARY KEY, team TEXT NOT NULL REFERENCES teams);
CREATE TABLE incidents(id INTEGER PRIMARY KEY, team TEXT NOT NULL REFERENCES teams, subject TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('open','claimed','resolved')), assignee TEXT REFERENCES members(actor));
CREATE INDEX team_queue ON incidents(team,state,id DESC);
CREATE TABLE transitions(id INTEGER PRIMARY KEY, incident INTEGER NOT NULL REFERENCES incidents, actor TEXT NOT NULL REFERENCES members(actor), state TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX incident_trail ON transitions(incident,id DESC);
