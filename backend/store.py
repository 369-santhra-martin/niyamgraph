"""Immutable source archive and point-in-time paragraph index."""

import hashlib, io, json, os, re, sqlite3
from datetime import date
from pathlib import Path
from html import escape
from bs4 import BeautifulSoup
import pymupdf as fitz
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit

ROOT = Path(os.getenv("NIYAM_DATA", ".state"))
TOPICS = [
    (
        "Record Retention",
        "retain transaction records for {} years after the transaction date",
        "preserve customer identification files for {} years after account closure",
    ),
    (
        "Customer Due Diligence",
        "verify customer identity within {} days of onboarding",
        "refresh high-risk customer profiles every {} months",
    ),
    (
        "Incident Reporting",
        "report material cyber incidents within {} hours of detection",
        "submit a root cause analysis within {} days of discovery",
    ),
    (
        "Liquidity Risk",
        "maintain a liquid asset buffer of at least {} percent of deposits",
        "run liquidity stress tests every {} weeks",
    ),
    (
        "Fraud Monitoring",
        "review flagged transfers within {} hours",
        "escalate suspected fraud within {} hours of confirmation",
    ),
    (
        "Consumer Protection",
        "resolve customer complaints within {} days",
        "acknowledge disputed charges within {} hours",
    ),
    (
        "Capital Adequacy",
        "maintain a minimum capital ratio of {} percent",
        "review capital plans every {} months",
    ),
    (
        "Outsourcing Controls",
        "reassess critical service providers every {} months",
        "notify customers of vendor changes {} days in advance",
    ),
    (
        "Credit Risk",
        "review collateral valuations every {} months",
        "reassess borrower credit limits every {} months",
    ),
    (
        "Operational Resilience",
        "test disaster recovery procedures every {} months",
        "restore critical services within {} hours",
    ),
    (
        "Internal Audit",
        "review internal audit findings within {} days",
        "rotate audit leads every {} years",
    ),
    (
        "Data Privacy",
        "process consent withdrawal requests within {} days",
        "delete redundant personal data within {} days",
    ),
]
ENTITIES = ["Banks", "Non-bank lenders", "Payment institutions", "Credit unions"]
SCHEMA = """create table if not exists archive(hash text primary key, original blob);
create table if not exists docs(id text, family text,title text,entity text,published text,effective text,known text,action text,prior text,format text,hash text,source text,primary key(id,known));
create table if not exists chunks(id text,known text,para text,body text,primary key(id,known,para));
create view if not exists history as select *,lead(known) over(partition by id order by known) recorded_until from docs;
"""


def connect():
    ROOT.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(ROOT / "index.db", timeout=30)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def day(x):
    if not isinstance(x, str) or date.fromisoformat(x).isoformat() != x:
        raise ValueError("Use YYYY-MM-DD")
    return x


def fixtures():
    for i, entity in enumerate(ENTITIES):
        for j, (title, *rules) in enumerate(TOPICS):
            family = f"DFA-{i+1}{j+1:02}"
            for v, (year, value) in enumerate(
                zip([2020, 2022, 2024, 2025], [3, 5, 7, 8])
            ):
                action = (
                    "Issued"
                    if not v
                    else "Withdrawn" if v == 3 and j % 4 == 3 else "Amended"
                )
                pub = f"{year}-02-15"
                meta = dict(
                    id=f"{family}-V{v+1}",
                    family=family,
                    title=title + " Directions",
                    entity=entity,
                    published=pub,
                    effective=f"{year}-04-01",
                    known=f"{year}-02-17",
                    action=action,
                    prior=f"{family}-V{v}" if v else None,
                )
                body = (
                    [
                        f"{entity} must " + r.format(value + i + (j % 3) * 2 + k) + "."
                        for k, r in enumerate(rules)
                    ]
                    if action != "Withdrawn"
                    else ["These directions are withdrawn in full."]
                )
                yield meta, body, ["pdf", "html", "json"][(i + j + v) % 3]


def encode(meta, body, fmt):
    header = "FICTIONAL | Demo Financial Authority | " + meta["title"]
    lines = [
        header,
        meta["id"] + " | " + meta["action"] + " | Effective " + meta["effective"],
        "Published "
        + meta["published"]
        + " | "
        + meta["entity"]
        + " | Prior "
        + (meta["prior"] or "None"),
    ]
    data = json.dumps(meta)
    if fmt == "json":
        return json.dumps(
            dict(metadata=meta, issuer=header, paragraphs=body), indent=2
        ).encode()
    if fmt == "html":
        return (
            '<meta name="record" content="'
            + escape(data)
            + '">'
            + "".join("<h3>" + escape(l) + "</h3>" for l in lines)
            + "".join(f"<p>4.{k} {escape(b)}</p>" for k, b in enumerate(body, 1))
        ).encode()
    stream = io.BytesIO()
    c = Canvas(stream, invariant=1)
    c.setSubject(data)
    y = 780
    for line in lines + [f"4.{k} {b}" for k, b in enumerate(body, 1)]:
        for part in simpleSplit(line, "Helvetica", 12, 490):
            c.drawString(48, y, part)
            y -= 20
        y -= 12
    c.save()
    return stream.getvalue()


def parse(raw, fmt, official=False):
    if fmt == "json":
        d = json.loads(raw)
        return d["metadata"], d["paragraphs"]
    if fmt == "html":
        soup = BeautifulSoup(raw, "html.parser")
        for node in soup(["script", "style", "template", "noscript"]):
            node.decompose()
        parts = [
            p.get_text(" ", strip=True)
            for p in soup.select("p,li")
            if p.get_text(strip=True)
        ]
        if official:
            return {}, parts
        return json.loads(soup.select_one("meta[name=record]")["content"]), [
            p[4:] for p in parts
        ]
    with fitz.open(stream=raw, filetype="pdf") as doc:
        text = "\n".join(p.get_text() for p in doc)
        if official:
            return {}, [s.strip() for s in text.splitlines() if s.strip()]
        return json.loads(doc.metadata["subject"]), [
            " ".join(p.split()) for p in re.split(r"(?m)^4\.\d+ ", text)[1:]
        ]


def ingest(db, raw, fmt, source="fictional", metadata=None):
    digest = hashlib.sha256(raw).hexdigest()
    if db.execute(
        "select 1 from docs where hash=? and source=?", (digest, source)
    ).fetchone():
        return 0
    m, parts = parse(raw, fmt, source != "fictional")
    if metadata:
        m = metadata
    for key in ("effective", "published", "known"):
        day(m[key])
    if not parts or m["known"] < m["published"]:
        raise ValueError("Invalid source or dates")
    db.execute("insert or ignore into archive values(?,?)", (digest, raw))
    db.execute(
        "insert into docs values(:id,:family,:title,:entity,:published,:effective,:known,:action,:prior,:format,:hash,:source)",
        dict(m, format=fmt, hash=digest, source=source),
    )
    db.executemany(
        "insert into chunks values(?,?,?,?)",
        [
            (m["id"], m["known"], f"4.{k}" if source == "fictional" else str(k), p)
            for k, p in enumerate(parts, 1)
        ],
    )
    return 1


def seed(db):
    with db:
        db.execute("BEGIN IMMEDIATE")
        return sum(ingest(db, encode(m, b, f), f) for m, b, f in fixtures())


def catalog(db, known="9999-12-31"):
    return [
        dict(r)
        for r in db.execute(
            "select * from history where known<=? and (recorded_until is null or recorded_until>?) order by family,effective desc",
            (known, known),
        )
    ]


def resolve(db, asof, known, entity):
    return [
        dict(r)
        for r in db.execute(
            """with eligible as (
 select *,dense_rank() over(partition by family order by effective desc) pos from history
 where family not in ('DFA-PAY','DFA-REC','DFA-CLR','DFA-CHK') and source='fictional' and entity=? and published<=? and effective<=? and known<=? and (recorded_until is null or recorded_until>?)),
 winners as (select *,count(*) over(partition by family) competing from eligible where pos=1)
 select * from winners join chunks using(id,known) where action!='Withdrawn' and competing=1 order by family,para""",
            (entity, day(asof), asof, day(known), known),
        )
    ]


def chain(db, doc):
    return [
        dict(r)
        for r in db.execute(
            """with recursive path(id) as (select ? union select prior from history join path using(id) where recorded_until is null and prior is not null)
 select * from history join path using(id) where recorded_until is null order by effective desc""",
            (doc,),
        )
    ]
