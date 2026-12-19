import json, tempfile, threading, unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch
from backend import store, server


class ApiTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(patch.object(store, "ROOT", Path(folder.name)))
        self.enterContext(patch.dict("os.environ", NIYAM_LIVE="0", NIYAM_ADK="0"))
        db = store.connect()
        store.seed(db)
        db.close()
        api = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.addCleanup(api.server_close)
        threading.Thread(
            target=api.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
        ).start()
        self.addCleanup(api.shutdown)
        self.conn = HTTPConnection(*api.server_address)
        self.addCleanup(self.conn.close)

    def post(self, **kwargs):
        data = dict(
            q="record retention", entity="Banks", asof="2025-06-01", known="2025-06-01"
        )
        self.conn.request(
            "POST",
            "/api/ask",
            json.dumps(data | kwargs),
            {"Content-Type": "application/json"},
        )
        return self.conn.getresponse()

    def test_invalid(self):
        for args in [
            dict(model="bad"),
            dict(entity="RBI"),
            dict(asof=""),
            dict(q="x" * 501),
        ]:
            response = self.post(**args)
            self.assertEqual(response.status, 400)
            response.read()

    def test_evidence(self):
        hit = json.load(self.post())["hits"][0]
        url = "?id=" + hit["id"] + "&known=" + hit["known"]
        self.conn.request("GET", "/api/source" + url)
        self.assertEqual(
            json.load(self.conn.getresponse())["parts"][0]["body"], hit["body"]
        )
        self.conn.request("GET", "/api/file" + url)
        self.assertTrue(self.conn.getresponse().read().startswith(b"%PDF"))

    def test_cross_origin(self):
        self.conn.request(
            "POST",
            "/api/seed",
            "{}",
            {"Content-Type": "application/json", "Sec-Fetch-Site": "cross-site"},
        )
        self.assertEqual(self.conn.getresponse().status, 400)

    def test_no_traversal(self):
        self.conn.request("GET", "/../.env")
        self.assertEqual(self.conn.getresponse().status, 404)
