import sqlite3, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from backend import warehouse
from backend.store import SCHEMA
from backend.provisions import bootstrap


class Publication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = sqlite3.connect(":memory:")
        cls.base.executescript(SCHEMA)
        bootstrap(cls.base)

    @classmethod
    def tearDownClass(cls):
        cls.base.close()

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.base.backup(self.db)
        self.addCleanup(self.db.close)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.assertEqual(warehouse.publish(self.db, self.root), 386)
        self.pointer = self.root / "current"
        self.prior = self.pointer.resolve()
        self.saved = {p.name: p.read_bytes() for p in self.prior.iterdir()}

    def unchanged(self):
        self.assertEqual(self.pointer.resolve(), self.prior)
        for name, data in self.saved.items():
            self.assertEqual((self.root / name).read_bytes(), data)

    def test_original_missing_paragraph(self):
        self.db.execute("delete from chunks where id='DFA-101-V1' and para='4.2'")
        with self.assertRaisesRegex(ValueError, "Incomplete projection"):
            warehouse.publish(self.db, self.root)
        self.unchanged()
        self.db.commit()
        self.assertEqual(warehouse.repair(self.db), 386)
        for _ in range(2):
            self.assertEqual(warehouse.publish(self.db, self.root), 386)
            for name, data in self.saved.items():
                self.assertEqual((self.root / name).read_bytes(), data)
        self.assertTrue(self.prior.exists())

    def test_mutations(self):
        for sql in [
            "update chunks set body='changed' where id='DFA-101-V1' and para='4.2'",
            "update events set dependency=null where id='DFA-PAY-7'",
            "insert into chunks select id,known,'4.3',body from chunks where id='DFA-101-V1' and para='4.2'",
            "update archive set original=x'00'",
            "delete from docs where id='DFA-101-V1'",
        ]:
            with self.subTest(sql=sql), self.assertRaises(ValueError):
                self.db.execute(sql)
                warehouse.publish(self.db, self.root)
            self.db.rollback()
            self.unchanged()

    def test_duplicate_even_if_unique_constraint_missing(self):
        self.db.execute("create table broken as select * from chunks")
        self.db.execute("insert into broken select * from chunks where id='DFA-101-V1'")
        self.db.execute("drop view ledger")
        self.db.execute("drop table chunks")
        self.db.execute("alter table broken rename to chunks")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            warehouse.publish(self.db, self.root)
        self.unchanged()

    def test_second_file_io_error(self):
        with patch.object(
            warehouse, "write", side_effect=["ok", OSError("disk full")]
        ), self.assertRaises(OSError):
            warehouse.publish(self.db, self.root)
        self.unchanged()

    def test_pointer_failure(self):
        with patch.object(
            warehouse.os, "replace", side_effect=OSError("interrupted")
        ), self.assertRaises(OSError):
            warehouse.publish(self.db, self.root)
        self.unchanged()
