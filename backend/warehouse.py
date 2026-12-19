"""Validate source projections, then switch one immutable release pointer."""

import hashlib, json, os, tempfile, uuid
from pathlib import Path
from contextlib import contextmanager
from backend.store import ROOT, connect, fixtures, parse
from backend.provisions import records, bootstrap


def digest(data):
    return hashlib.sha256(data).hexdigest()


@contextmanager
def snapshot(db):
    db.execute("SAVEPOINT publication")
    try:
        yield
    except BaseException:
        db.execute("ROLLBACK TO publication")
        raise
    finally:
        db.execute("RELEASE publication")


def manifest(db, with_events=True):
    """Reparse the immutable inputs, independently of processed paragraphs."""
    required = {(m["id"], m["known"]) for m, _, _ in fixtures()}
    instruments = {(m["id"], m["known"]): m for m in records()}
    if with_events:
        required.update(instruments)
    paragraphs = {}
    events = {}
    for doc in db.execute("""SELECT * FROM docs LEFT JOIN archive USING(hash)
            WHERE source='fictional'"""):
        key = doc["id"], doc["known"]
        required.discard(key)
        raw = doc["original"]
        if not raw or digest(raw) != doc["hash"]:
            raise ValueError(f"Archive integrity failure {key}")
        if key in instruments:
            meta = json.loads(raw)
            if meta != json.loads(json.dumps(instruments[key])):
                raise ValueError(f"Invalid instrument {key}")
            parts = []
            for name, para, body, *links in meta["parts"]:
                parts.append((para, body))
                events[key + (para,)] = (
                    name,
                    meta["recorded"],
                    meta["seq"],
                    *links,
                    *([None] * (3 - len(links))),
                )
        else:
            meta, bodies = parse(raw, doc["format"])
            parts = [(f"4.{i}", text) for i, text in enumerate(bodies, 1)]
        if not parts or any(
            doc[k] != meta[k]
            for k in (
                "id",
                "known",
                "entity",
                "family",
                "prior",
                "published",
                "effective",
                "action",
                "title",
            )
        ):
            raise ValueError(f"Invalid document metadata {key}")
        for para, body in parts:
            pk = key + (para,)
            if pk in paragraphs or not body.strip():
                raise ValueError(f"Duplicate or empty paragraph {pk}")
            paragraphs[pk] = body
    if required:
        raise ValueError(f"Missing source {min(required)}")
    return paragraphs, events


def validate(rows, expected, columns):
    remaining = expected.copy()
    for row in rows:
        key = row["id"], row["known"], row["para"]
        if key not in remaining:
            raise ValueError(f"Duplicate or unexpected projection {key}")
        actual = tuple(row[c] for c in columns) if columns else row["body"]
        if remaining.pop(key) != actual:
            raise ValueError(f"Modified projection {key}")
    if remaining:
        raise ValueError(f"Incomplete projection {min(remaining)}")


def repair(db):
    """Explicitly rebuild fictional projections from intact archived documents."""
    with snapshot(db):
        parts, events = manifest(db)
        db.execute("""DELETE FROM chunks WHERE EXISTS (SELECT 1 FROM docs d WHERE
        d.id=chunks.id AND d.known=chunks.known AND d.source='fictional')""")
        db.executemany(
            "INSERT INTO chunks VALUES(?,?,?,?)", [(*k, v) for k, v in parts.items()]
        )
        db.execute("DELETE FROM events")
        db.executemany(
            "INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)",
            [(*k, *v) for k, v in events.items()],
        )
    return len(parts)


def write(path, rows):
    data = "".join(json.dumps(dict(r)) + "\n" for r in rows).encode()
    with path.open("xb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    return digest(data)


def switch(folder, target, name):
    link = folder / (".next-" + uuid.uuid4().hex)
    link.symlink_to(target)
    try:
        os.replace(link, folder / name)
    finally:
        link.unlink(missing_ok=True)


def publish(db, folder=ROOT, *, with_events=True):
    folder = Path(folder)
    with snapshot(db):
        expected, links = manifest(db, with_events)
        versions = list(
            db.execute("""SELECT id,family,title,entity,published,effective,known,
          action,prior,hash AS digest,para,body FROM docs JOIN chunks USING(id,known)
          WHERE source='fictional' ORDER BY id,known,para""")
        )
        validate(versions, expected, None)
        if db.execute(
            "SELECT 1 FROM chunks LEFT JOIN docs USING(id,known) WHERE docs.id IS NULL"
        ).fetchone():
            raise ValueError("Orphan paragraph")
        events = (
            list(
                db.execute(
                    """SELECT id,known,para,provision,recorded,seq,dependency,reference AS cross_ref, conflict
           FROM events ORDER BY recorded,para"""
                )
            )
            if with_events
            else []
        )
        validate(
            events,
            links,
            ("provision", "recorded", "seq", "dependency", "cross_ref", "conflict"),
        )
    releases = folder / "releases"
    releases.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=releases) as temp:
        stage = Path(temp) / "data"
        stage.mkdir()
        files = {
            name: write(stage / name, rows)
            for name, rows in [("versions.ndjson", versions), ("events.ndjson", events)]
        }
        write(
            stage / "manifest.ndjson",
            [
                dict(id=k[0], known=k[1], para=k[2], sha256=digest(body.encode()))
                for k, body in sorted(expected.items())
            ],
        )
        files["manifest.ndjson"] = digest((stage / "manifest.ndjson").read_bytes())
        for name, checksum in files.items():
            if digest((stage / name).read_bytes()) != checksum:
                raise ValueError("Staged data mismatch")
        generation = releases / uuid.uuid4().hex
        stage.rename(generation)
        # Older paths are compatibility aliases. Readers pin current once for a multi-file read.
        for name in files:
            target = folder / name
            if target.is_file() and not target.is_symlink():
                backup = releases / "legacy"
                backup.mkdir(exist_ok=True)
                if not (backup / name).exists():
                    os.link(target, backup / name)
        if (releases / "legacy").exists() and not (folder / "current").exists():
            switch(folder, "releases/legacy", "current")
        for name in files:
            if not (folder / name).is_symlink():
                switch(folder, "current/" + name, name)
        switch(folder, generation.relative_to(folder), "current")
    return len(versions)


def export(db, folder=ROOT):
    # Legacy fixtures omit the event schema entirely.
    return publish(
        db,
        folder,
        with_events=bool(
            db.execute("SELECT 1 FROM sqlite_master WHERE name='events'").fetchone()
        ),
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--repair", action="store_true")
    args = parser.parse_args()
    db = connect()
    bootstrap(db)
    if args.repair:
        repair(db)
    print(publish(db))
