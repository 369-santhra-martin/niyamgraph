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


if __name__ == "__main__":
    db = connect()
    seed(db)
    print(export(db))
