"""Operator-only archive import. Never infer legal applicability from HTML."""

import argparse, hashlib
from datetime import date
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler
from backend.store import connect, ingest


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def archive(db, url, title, published, effective):
    u = urlsplit(url)
    if (
        u.scheme != "https"
        or u.netloc not in ("rbi.org.in", "www.rbi.org.in", "rbidocs.rbi.org.in")
        or "\\" in url
    ):
        raise ValueError("Direct RBI HTTPS URLs only")
    with build_opener(NoRedirect).open(url, timeout=15) as response:
        raw = response.read(10000001)
        if len(raw) > 10000000 or response.status != 200:
            raise ValueError("Invalid download")
    if raw.startswith(b"%PDF"):
        fmt = "pdf"
    elif b"reserve bank of india" in raw.lower() and b"captcha" not in raw.lower():
        fmt = "html"
    else:
        raise ValueError("Review source manually")
    key = "RBI-" + hashlib.sha256(url.encode()).hexdigest()[:16]
    with db:
        return ingest(
            db,
            raw,
            fmt,
            url,
            dict(
                id=key,
                family=key,
                title=title,
                entity="RBI archive",
                published=published,
                effective=effective,
                known=date.today().isoformat(),
                action="Imported",
                prior=None,
            ),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("url", "title", "published", "effective"):
        p.add_argument(name)
    print(archive(connect(), **vars(p.parse_args())))
