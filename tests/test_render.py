import base64
import os
import secrets
import tempfile
import threading
import unittest
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from backend import server, store


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.host = "niyam-test.onrender.com"
        self.password = secrets.token_urlsafe(32)
        self.enterContext(patch.dict(os.environ, {
            "RENDER": "true", "RENDER_EXTERNAL_HOSTNAME": self.host,
            "NIYAM_DEMO_PASSWORD": self.password, "NIYAM_LIVE": "0", "NIYAM_ADK": "0"
        }))

    def test_fail_closed(self):
        for key, value in [
            ("NIYAM_DEMO_PASSWORD", ""), ("NIYAM_DEMO_PASSWORD", "short"),
            ("RENDER_EXTERNAL_HOSTNAME", "*.onrender.com"),
            ("RENDER_EXTERNAL_HOSTNAME", "niyam.onrender.com.example"),
            ("NIYAM_LIVE", "1"), ("NIYAM_ADK", "1")
        ]:
            with self.subTest(key=key), patch.dict(os.environ, {key: value}):
                with self.assertRaises(RuntimeError):
                    server.hosted_access()
        del os.environ["RENDER_EXTERNAL_HOSTNAME"]
        with self.assertRaises(RuntimeError):
            server.hosted_access()

    def test_hosted_console(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(store, "ROOT", root))
        class Hosted(server.Handler):
            access = server.hosted_access()

        api = server.ThreadingHTTPServer(("127.0.0.1", 0), Hosted)
        self.addCleanup(api.server_close)
        threading.Thread(target=api.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(api.shutdown)

        def request(path, method="GET", host=self.host, token=""):
            with closing(HTTPConnection(*api.server_address, timeout=5)) as client:
                client.request(method, path, headers={"Host": host, "Authorization": token})
                response = client.getresponse()
                response.read()
                return response.status

        self.assertEqual(request("/healthz"), 503)
        with closing(store.connect()) as db:
            server.bootstrap(db)
        self.assertEqual(request("/healthz"), 200)
        self.assertEqual(request("/healthz", "HEAD"), 200)
        self.assertEqual(request("/healthz", host="localhost"), 403)
        for path in ["/", "/index.js", "/api/catalog", "/api/file", "/api/source",
                     "/api/evaluate", "/api/preview"]:
            self.assertEqual(request(path), 401)
        for path in ["/healthz", "/api/seed", "/api/ask"]:
            self.assertEqual(request(path, "POST"), 401)
        self.assertEqual(request("/api/catalog", token="Basic bad"), 401)
        token = "Basic " + base64.b64encode(f"demo:{self.password}".encode()).decode()
        self.assertEqual(request("/api/catalog", token=token), 200)
