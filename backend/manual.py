"""Import an operator-authorized local file. Provenance remains unverified."""

import argparse, hashlib
from datetime import date
from pathlib import Path
from backend.store import connect, ingest


def manual(db, path, title, published, effective):
    file = Path(path)
    fmt = file.suffix[1:].lower()
    if (
        fmt not in ("pdf", "html")
        or file.stat().st_size > 10000000
        or not title.strip()
    ):
        raise ValueError("Expected reviewed HTML or PDF, at most 10 MB")
    raw = file.read_bytes()
    key = "LOCAL-" + hashlib.sha256(raw).hexdigest()[:20]
    with db:
        return ingest(
            db,
            raw,
            fmt,
            "manual",
            dict(
                id=key,
                family=key,
                title=title,
                entity="Manual archive",
                published=published,
                effective=effective,
                known=date.today().isoformat(),
                action="Unverified",
                prior=None,
            ),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("path", "title", "published", "effective"):
        parser.add_argument(name)
    print(manual(connect(), **vars(parser.parse_args())))
