"""Fictional event ledger. Every change belongs to a stable provision."""

import hashlib, json, re
from datetime import time
from backend.store import day, seed

SCHEMA = """
CREATE TABLE IF NOT EXISTS events(
 id TEXT NOT NULL, known TEXT NOT NULL, para TEXT NOT NULL,
 provision TEXT NOT NULL, recorded TEXT NOT NULL, seq INTEGER NOT NULL,
 dependency TEXT, reference TEXT, conflict TEXT,
 PRIMARY KEY(id,known,para), UNIQUE(provision,recorded,seq));
CREATE INDEX IF NOT EXISTS provision_time ON events(provision,recorded);
CREATE VIEW IF NOT EXISTS ledger AS
 SELECT * FROM events JOIN chunks USING(id,known,para) JOIN docs USING(id,known);
"""


# One row per amending instrument, only the changed text is published.
def instruments():
    def settlement(n):
        return f"Banks must settle instant transfers within {n} hours of acceptance."

    def log(n):
        return f"Banks must preserve settlement logs for {n} months under the reconciliation standard."

    yield "REC", "Reconciliation Standard", "2023-12-01T10:00", "2024-01-01", "Issued", [
        ("reconcile", "2.1", "Banks must reconcile the transfer ledger every 24 hours.")
    ]
    yield "PAY", "Instant Transfer Directions", "2024-01-02T09:00", "2024-02-01", "Issued", [
        ("settle", "3.1", settlement(12)),
        ("logs", "3.2", log(18), "reconcile"),
        (
            "receipt",
            "3.3",
            "Banks must issue a transfer receipt within 2 hours of settlement.",
        ),
    ]
    yield "PAY", "Instant Transfer Directions", "2024-05-01T10:00", "2024-08-01", "Amended", [
        ("settle", "3.1", settlement(6))
    ]
    yield "PAY", "Instant Transfer Directions", "2024-09-01T09:00", "2024-09-01", "Renumbered", [
        ("logs", "5.4", log(18), "reconcile")
    ]
    yield "PAY", "Instant Transfer Directions", "2025-02-10T09:00", "2025-01-01", "Retrospective", [
        ("settle", "3.1", settlement(4))
    ]
    yield "PAY", "Instant Transfer Directions", "2025-02-10T15:30", "2025-01-01", "Corrected", [
        ("settle", "3.1", settlement(3))
    ]
    yield "PAY", "Instant Transfer Directions", "2025-03-12T09:00", "2025-04-01", "Withdrawn", [
        ("receipt", "3.3", "The transfer receipt deadline is withdrawn.")
    ]
    yield "REC", "Reconciliation Standard", "2025-04-01T09:00", "2025-05-01", "Amended", [
        ("reconcile", "2.1", "Banks must reconcile the transfer ledger every 12 hours.")
    ]
    yield "PAY", "Instant Transfer Directions", "2025-05-01T09:00", "2025-06-01", "Amended", [
        ("logs", "5.4", log(24), "reconcile")
    ]
    yield "CLR", "Clearing Circular", "2025-06-12T08:00", "2025-07-01", "Issued", [
        ("clearing", "1.1", settlement(1), None, "settle", "settle")
    ]
    yield "CLR", "Clearing Circular", "2025-07-25T10:00", "2025-08-01", "Withdrawn", [
        ("clearing", "1.1", "The additional clearing deadline is withdrawn.")
    ]
    yield "CHK", "Settlement Review Notice", "2025-08-01T12:00", "2025-09-01", "Issued", [
        (
            "review",
            "7.1",
            "Banks must review settlement exceptions every 30 days. See the instant transfer time limit.",
            None,
            "settle",
        )
    ]


def records():
    counters = {}
    for code, title, stamp, effective, action, parts in instruments():
        family = "DFA-" + code
        n = counters[code] = counters.get(code, 0) + 1
        yield dict(
            id=f"{family}-{n}",
            family=family,
            title=title,
            entity="Banks",
            published=stamp[:10],
            effective=effective,
            known=stamp[:10],
            action=action,
            prior=f"{family}-{n-1}" if n > 1 else None,
            recorded=stamp,
            issuer="FICTIONAL Demo Financial Authority",
            seq=n,
            parts=parts,
        )


def append(db, m, reprocess=False):
    raw = json.dumps(m, sort_keys=True, indent=2).encode()
    digest = hashlib.sha256(raw).hexdigest()
    old = db.execute(
        "SELECT hash FROM docs WHERE id=? AND known=?", (m["id"], m["known"])
    ).fetchone()
    if old:
        if old[0] != digest:
            raise ValueError("Immutable revision collision")
        if not reprocess:
            return 0
        for table in ("chunks", "events"):
            db.execute(
                f"DELETE FROM {table} WHERE id=? AND known=?", (m["id"], m["known"])
            )
    else:
        if (
            not m["parts"]
            or day(m["known"]) < day(m["published"])
            or m["recorded"][:10] != m["known"]
        ):
            raise ValueError("Bad metadata")
        day(m["effective"])
        time.fromisoformat(m["recorded"][11:])
        if (
            m["prior"]
            and not db.execute(
                "SELECT 1 FROM docs WHERE id=? AND family=?", (m["prior"], m["family"])
            ).fetchone()
        ):
            raise ValueError("Missing predecessor")
        db.execute("INSERT INTO archive VALUES(?,?)", (digest, raw))
        db.execute(
            """INSERT INTO docs VALUES(:id,:family,:title,:entity,:published,:effective,:known,:action,:prior,'json',:digest,'fictional')""",
            dict(m, digest=digest),
        )
    for key, para, body, *links in m["parts"]:
        links += [None] * (3 - len(links))
        if not body.strip() or any(
            x
            and not db.execute(
                "SELECT 1 FROM events WHERE provision=?", (x,)
            ).fetchone()
            for x in links
        ):
            raise ValueError("Missing content or dependency")
        db.execute(
            "INSERT INTO chunks VALUES(?,?,?,?)", (m["id"], m["known"], para, body)
        )
        db.execute(
            "INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)",
            (m["id"], m["known"], para, key, m["recorded"], m["seq"], *links),
        )
    return 1


def load(db, reprocess=False):
    db.executescript(SCHEMA)
    with db:
        db.execute("BEGIN IMMEDIATE")
        return sum(append(db, m, reprocess) for m in records())


def bootstrap(db):
    return seed(db) + load(db)


def cutoff(known, clock):
    day(known)
    if not isinstance(clock, str) or not re.fullmatch(r"\d\d:\d\d", clock):
        raise ValueError("Invalid time")
    time.fromisoformat(clock)
    return known + "T" + clock


def active(db, asof, known, clock="23:59"):
    end = cutoff(known, clock)
    return {
        r["provision"]: dict(r)
        for r in db.execute(
            """WITH ranked AS (
 SELECT *,ROW_NUMBER() OVER(PARTITION BY provision ORDER BY effective DESC, recorded DESC,seq DESC) AS rn
 FROM ledger WHERE effective<=? AND published<=? AND recorded<=? AND source='fictional' AND entity='Banks')
 SELECT * FROM ranked WHERE rn=1 AND action!='Withdrawn'""",
            (day(asof), known, end),
        )
    }


PATTERNS = {
    "logs": r"settlement logs?|transfer logs?",
    "reconcile": r"reconcil\w*|transfer ledger",
    "receipt": r"transfer receipts?",
    "review": r"settlement exceptions?",
    "settle": r"instant transfers?|settlement (?:deadline|time|limit)|settle\b|clearing deadline",
}


def lookup(s):
    keys = [k for k, p in PATTERNS.items() if re.search(p, s["query"], re.I)]
    if not keys:
        return False
    s["event_query"] = True
    if s["entity"] != "Banks":
        return True
    for date in [s["asof"], s.get("compare")]:
        if not date:
            continue
        rows = active(s["db"], date, s["known"], s["clock"])
        requested = list(keys)
        for key in requested:
            if key not in rows:
                s["reason"] = "No active provision at this cutoff"
                s["hits"] = []
                return True
            r = rows[key]
            if any(x["conflict"] == key for x in rows.values()):
                s["reason"] = "Conflicting deadlines in the active instruments"
                s["conflicts"] = [r] + [
                    x for x in rows.values() if x["conflict"] == key
                ]
                s["hits"] = []
                return True
            if r["dependency"] and r["dependency"] not in requested:
                requested.append(r["dependency"])
            s["hits"].append(dict(r, answer_date=date))
    return True
