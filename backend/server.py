from backend.adversarial import CASES as ADVERSARIAL
from backend.provisions import bootstrap
from backend.heldout import benchmark

"""Single-user loopback API. No network import or model selection via HTTP."""

import base64, hmac, sqlite3
import pymupdf as fitz
from backend import store
import json, logging, os, re, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from pathlib import Path
from contextlib import closing
from backend.store import connect, seed, catalog, chain, ENTITIES, day
from backend.research import configured
from backend.evaluation import evaluate


def page_count(row):
    if row["format"] != "pdf":
        return 0
    with fitz.open(stream=row["original"], filetype="pdf") as pdf:
        return len(pdf)


def hosted_access():
    host = os.getenv("RENDER_EXTERNAL_HOSTNAME")
    if "RENDER" not in os.environ and host is None:
        return None
    if not host or not re.fullmatch(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.onrender\.com", host):
        raise RuntimeError("Expected the assigned Render hostname")
    password = os.getenv("NIYAM_DEMO_PASSWORD", "")
    if not re.fullmatch(r"[!-~]{24,}", password):
        raise RuntimeError("Generate NIYAM_DEMO_PASSWORD with at least 24 printable ASCII characters")
    if any(os.getenv(key, "0") != "0" for key in ("NIYAM_LIVE", "NIYAM_ADK")):
        raise RuntimeError("Render demo requires offline mode")
    return host.lower(), base64.b64encode(("demo:" + password).encode("ascii"))


class Handler(BaseHTTPRequestHandler):
    timeout = 20
    access = hosted_access()

    def log_message(self, *args):
        pass

    def reply(self, data, status=200, mime="application/json", attachment=None):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'",
        )
        self.send_header("Cache-Control", "no-store")
        if status == 401:
            self.send_header("WWW-Authenticate", 'Basic realm="NiyamGraph"')
        if attachment:
            self.send_header(
                "Content-Disposition", 'attachment; filename="' + attachment + '"'
            )
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)
        logging.info(
            json.dumps(dict(route=self.path.split("?")[0][:80], status=status))
        )

    def handle_api(self):
        u = urlsplit(self.path)
        path = u.path
        hosts = (self.access[0],) if self.access else ("127.0.0.1", "localhost")
        if self.headers.get("Host", "").split(":")[0].lower() not in hosts:
            return self.reply({}, 403)
        if self.command in ("GET", "HEAD") and path == "/healthz":
            # Keep probes read-only, without rebuilding indexes or running inference.
            uri = (store.ROOT / "index.db").resolve().as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
                if not db.execute("SELECT 1 FROM ledger LIMIT 1").fetchone():
                    return self.reply({"status": "unavailable"}, 503)
            return self.reply({"status": "ok"})
        if self.access:
            scheme, _, token = self.headers.get("Authorization", "").partition(" ")
            if scheme.lower() != "basic" or not hmac.compare_digest(
                token.encode("latin-1"), self.access[1]
            ):
                return self.reply({"error": "Sign in to NiyamGraph"}, 401)
        if self.command == "HEAD":
            return self.reply({}, 405)
        with closing(connect()) as db:
            if self.command == "POST":
                n = int(self.headers.get("Content-Length", 0))
                if (
                    n < 1
                    or n > 8192
                    or self.headers.get("Content-Type") != "application/json"
                    or self.headers.get("Sec-Fetch-Site", "same-origin")
                    != "same-origin"
                ):
                    raise ValueError()
                data = json.loads(self.rfile.read(n))
                if path == "/api/seed":
                    return self.reply(dict(added=bootstrap(db)))
                if (
                    path != "/api/ask"
                    or not isinstance(data, dict)
                    or set(data)
                    - set("q asof known entity previous compare clock".split())
                ):
                    raise ValueError()
                return self.reply(configured(db, **data))
            if path == "/api/catalog":
                return self.reply(
                    dict(
                        docs=catalog(db),
                        parts=[
                            dict(r)
                            for r in db.execute(
                                "select id,para,known,body from chunks join history using(id,known) where source='fictional' and recorded_until is null"
                            )
                        ],
                        events=(
                            [
                                dict(r)
                                for r in db.execute(
                                    "select * from ledger order by recorded desc"
                                )
                            ]
                            if db.execute(
                                "select 1 from sqlite_master where name='ledger'"
                            ).fetchone()
                            else []
                        ),
                        text={
                            row[0]: row[1]
                            for row in db.execute(
                                "select id, group_concat(body,' ') from chunks join history using(id,known) where recorded_until is null group by id"
                            )
                        },
                        entities=ENTITIES,
                        live=os.getenv("NIYAM_LIVE") == "1",
                        chunks=db.execute("select count(*) from chunks").fetchone()[0],
                    )
                )
            if path == "/api/evaluate":
                return self.reply(
                    dict(
                        **evaluate(db),
                        challenge=benchmark(db),
                        adversarial=benchmark(db, ADVERSARIAL)
                    )
                )
            if path in ["/api/source", "/api/file", "/api/preview"]:
                params = parse_qs(u.query)
                key = params["id"][0]
                known = day(params["known"][0])
                row = db.execute(
                    "select * from docs join archive using(hash) where id=? and known=?",
                    (key, known),
                ).fetchone()
                if not row:
                    return self.reply({}, 404)
                if path.endswith("preview"):
                    if row["format"] == "pdf":
                        with fitz.open(stream=row["original"], filetype="pdf") as pdf:
                            page = pdf[int(params.get("page", ["0"])[0])]
                            scale = min(
                                2, 1400 / max(page.rect.width, page.rect.height)
                            )
                            return self.reply(
                                page.get_pixmap(
                                    matrix=fitz.Matrix(scale, scale)
                                ).tobytes("png"),
                                200,
                                "image/png",
                            )
                    return self.reply(
                        dict(raw=row["original"].decode("utf8", "replace"))
                    )
                if path.endswith("file"):
                    return self.reply(
                        row["original"],
                        200,
                        "application/octet-stream",
                        key + "." + row["format"],
                    )
                return self.reply(
                    dict(
                        pages=page_count(row),
                        parts=[
                            dict(c)
                            for c in db.execute(
                                "select * from chunks where id=? and known=? order by rowid",
                                (key, known),
                            )
                        ],
                        chain=chain(db, key),
                    )
                )
        name = "index.html" if path == "/" else path[1:]
        file = Path("frontend/dist") / name
        if (
            not re.fullmatch("[a-zA-Z0-9_-]+[.](js|css|html|woff2)", name)
            or not file.is_file()
        ):
            return self.reply({}, 404)
        self.reply(file.read_bytes(), 200, mimetypes.guess_type(name)[0])

    def do_GET(self):
        try:
            self.handle_api()
        except (TypeError, KeyError, ValueError):
            self.reply(dict(error="Check question, entity and date fields."), 400)
        except Exception as err:
            logging.error(json.dumps(dict(error=type(err).__name__)))
            self.reply(
                dict(error="Service unavailable. Check server configuration."), 503
            )

    do_POST = do_GET
    do_HEAD = do_GET


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    with closing(connect()) as db:
        bootstrap(db)
    ThreadingHTTPServer(
        (os.getenv("HOST", "127.0.0.1"), int(os.getenv("PORT", "8002"))), Handler
    ).serve_forever()
