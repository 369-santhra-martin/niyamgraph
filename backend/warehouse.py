"""Atomic local staging of fictional rows for BigQuery JSON loads."""

import json, os, tempfile
from backend.store import ROOT, connect, seed


def export(db, folder=ROOT):
    count = 0
    with tempfile.NamedTemporaryFile("w", dir=folder, delete=False) as out:
        for row in db.execute(
            """select id, family, title, entity, published, effective, known,
  action, prior, hash as digest, para, body from docs join chunks using(id,known)
  where source='fictional' order by id,known,para"""
        ):
            print(json.dumps(dict(row)), file=out)
            count += 1
    os.replace(out.name, folder / "versions.ndjson")
    return count


def publish(db, folder=ROOT):
    """Block publication on corrupt archives, broken joins or missing projections."""
    from hashlib import sha256
    from backend.provisions import records

    if db.execute("select count(*) from ledger").fetchone()[0] != sum(
        len(m["parts"]) for m in records()
    ):
        raise ValueError("Incomplete projection")
    for row in db.execute(
        """SELECT hash,original FROM docs LEFT JOIN archive USING(hash)
            WHERE source='fictional'"""
    ):
        if not row[1] or sha256(row[1]).hexdigest() != row[0]:
            raise ValueError("Archive integrity failure")
    if db.execute(
        """SELECT 1 FROM docs LEFT JOIN chunks USING(id,known)
        WHERE source='fictional' AND (body IS NULL OR trim(body)='' OR known<published)"""
    ).fetchone():
        raise ValueError("Invalid chunk")
    with tempfile.NamedTemporaryFile("w", dir=folder, delete=False) as out:
        for row in db.execute(
            """SELECT id,known,para,provision,recorded,seq,dependency,reference AS cross_ref, conflict FROM events ORDER BY recorded,para"""
        ):
            print(json.dumps(dict(row)), file=out)
    count = export(db, folder)
    os.replace(out.name, folder / "events.ndjson")
    return count


if __name__ == "__main__":
    from backend.provisions import bootstrap

    db = connect()
    bootstrap(db)
    print(publish(db))
