import unittest
from backend.quantities import supported
from backend.research import ask


class QuantityTests(unittest.TestCase):
    def test_fixed(self):
        for q in ["12 h", "12hrs", "720 MIN", "43,200 seconds", "0.5 days", "12-hour"]:
            self.assertTrue(supported(q, "within 12 hours."), q)
        for q in [
            "12",
            "12 seconds",
            "12 min",
            "12 %",
            "12 pounds",
            "-12 h",
            "12.2 hours",
            "12h 5min",
            "12.0 kg",
            "12 business hours",
            "12/2 hours",
            "USD 12",
            "twelve minutes",
            "12 h per day",
        ]:
            self.assertFalse(supported(q, "within 12 hours."), q)

    def test_modifiers(self):
        for q in [
            "fewer than 12 hours",
            "12 hours and a half",
            "12 hours per annum",
            "− 12 hours",
            "dozen seconds",
            "at least 12 hours",
            "12 hours/transaction",
        ]:
            self.assertFalse(supported(q, "within 12 hours"), q)
        self.assertTrue(supported("maximum 720 minutes", "within 12 hours"))
        self.assertTrue(supported("identity 12 days", "within 12 days"))

    def test_calendar(self):
        self.assertTrue(supported("12 mos", "1 year"))
        self.assertFalse(supported("30 days", "1 month"))
        self.assertTrue(supported("7 days", "1 wk"))

    def test_ratio(self):
        for q in ["12%", "12 pct", "12 per cent", "1200 basis points"]:
            self.assertTrue(supported(q, "12 percent"), q)
        for q in ["12 bps", "0.12%", "12 percentage points", "12 hrs"]:
            self.assertFalse(supported(q, "12 percent"), q)

    def test_money(self):
        for q in ["Rs. 1,200.50", "1200.50 rupees", "INR1200.5"]:
            self.assertTrue(supported(q, "₹1200.50"), q)
        for q in [
            "$1200.50",
            "EUR 1200.5",
            "₹1200.50 lakh",
            "1200.50",
            "1200.5%",
            "₹1,20.05",
        ]:
            self.assertFalse(supported(q, "₹1200.50"), q)


class EngineTests(unittest.TestCase):
    def test_primary(self):
        from backend.store import connect
        from backend.provisions import bootstrap
        from unittest.mock import patch
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp, patch("backend.store.ROOT", Path(tmp)):
            db = connect()
            self.addCleanup(db.close)
            bootstrap(db)
            for unit, expected in [
                ("12 seconds", False),
                ("12 minutes", False),
                ("12 secs", False),
                ("12 hours", True),
                ("720 mins", True),
                ("12 hours and 12 seconds", False),
                ("12h and 3%", False),
                ("12 EUR", False),
            ]:
                self.assertEqual(
                    ask(
                        db,
                        "Instant transfers " + unit,
                        "2024-06-01",
                        "2024-06-01",
                        "Banks",
                    )["verified"],
                    expected,
                    unit,
                )
