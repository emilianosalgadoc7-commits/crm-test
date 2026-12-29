from lab.core import output, positive, words

TITLE = "Incident Room"
SUMMARY = "Coordinate team incidents with atomic claims, owner-only resolution and an audit trail."
HELP = "open description | queue | claim id | resolve id | trail id"
DEMO = ["open Nightly import stalled", "queue", "claim 1", "resolve 1", "trail 1"]


def seed(db):
    db.execute("INSERT OR IGNORE INTO teams VALUES('OPS')")
    db.executemany("INSERT OR IGNORE INTO members VALUES(?,'OPS')", [("demo",), ("oncall",)])


def respond(db, actor, text):
    team = db.execute("SELECT team FROM members WHERE actor=?", (actor,)).fetchone()
    if not team:
        return "Team membership required."
    match words(text):
        case ["open", *subject] if subject:
            key = db.execute("INSERT INTO incidents(team,subject,state) VALUES(?,?,'open')",
                             (team[0], " ".join(subject))).lastrowid
            state = "open"
        case ["queue"]:
            return output(db.execute("""SELECT id,subject,state FROM incidents WHERE team=? AND state IN ('open','claimed')
                 ORDER BY id DESC LIMIT 10""", (team[0],)))
        case [verb, raw] if verb in {"claim","resolve"}:
            key = positive(raw)
            if verb == "claim":
                changed = db.execute("UPDATE incidents SET state='claimed',assignee=? WHERE id=? AND team=? AND state='open'",
                                     (actor,key,team[0]))
                state = "claimed"
            else:
                changed = db.execute("UPDATE incidents SET state='resolved' WHERE id=? AND team=? AND state='claimed' AND assignee=?",
                                     (key,team[0],actor))
                state = "resolved"
            if not changed.rowcount:
                return "Transition unavailable for this actor or state."
        case ["trail", raw]:
            return output(db.execute("""SELECT t.state,t.actor,t.created FROM transitions t JOIN incidents i ON i.id=t.incident
                WHERE t.incident=? AND i.team=? ORDER BY t.id DESC LIMIT 10""", (positive(raw),team[0])))
        case _:
            return HELP
    db.execute("INSERT INTO transitions(incident,actor,state) VALUES(?,?,?)", (key,actor,state))
    return f"Incident {key} is {state}."
