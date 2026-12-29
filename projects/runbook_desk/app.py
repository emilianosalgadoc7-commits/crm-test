import re
from lab.core import InputError, output, positive, words

TITLE = "Runbook Desk"
SUMMARY = "Search versioned runbooks, cite the matching passage and bookmark procedures."
HELP = "find words | read slug | save slug | saved"
DEMO = ["find shipment delay", "read delay", "save delay", "saved"]
FIELDS = ("slug", "version", "title", "body")


def ingest(db, row):
    vals = (row["slug"], positive(row["version"]), row["title"], row["body"])
    prior = db.execute("SELECT version,title,body FROM articles WHERE slug=?", (vals[0],)).fetchone()
    if prior and prior[0] == vals[1] and tuple(prior) != vals[1:]:
        raise InputError("Conflicting article revision")
    result = db.execute("""INSERT INTO articles(slug,version,title,body) VALUES(?,?,?,?)
          ON CONFLICT(slug) DO UPDATE SET version=excluded.version,title=excluded.title,body=excluded.body
          WHERE excluded.version>articles.version""", vals)
    return bool(result.rowcount)


def seed(db):
    ingest(db, dict(zip(FIELDS, ("delay","1","Shipment delay","Check the last carrier scan. Open a trace if the shipment has no new scan for two business days."))))
    ingest(db, dict(zip(FIELDS, ("return","1","Return labels","Collect the order reference before issuing a return label."))))


def respond(db, actor, text):
    match words(text):
        case ["find", *terms] if terms:
            tokens = re.findall(r"\w+", " ".join(terms))[:8]
            if not tokens:
                return HELP
            query = " AND ".join(f'"{t}"' for t in tokens)
            return output(db.execute("""SELECT a.slug,a.version,snippet(search_index,1,'[',']','…',16)
                FROM search_index JOIN articles a ON a.id=search_index.rowid WHERE search_index MATCH ?
                ORDER BY rank LIMIT 3""", (query,)))
        case ["read", slug]:
            return output(db.execute("SELECT slug,version,title,substr(body,1,2800) FROM articles WHERE slug=?", (slug,)))
        case ["save", slug]:
            row = db.execute("SELECT id FROM articles WHERE slug=?", (slug,)).fetchone()
            if not row:
                return "Unknown article."
            db.execute("INSERT OR IGNORE INTO bookmarks VALUES(?,?)", (actor,row[0]))
            return "Saved."
        case ["saved"]:
            return output(db.execute("""SELECT a.slug,a.version,a.title FROM bookmarks b JOIN articles a ON a.id=b.article
                WHERE owner=? ORDER BY a.slug LIMIT 10""", (actor,)))
        case _:
            return HELP
