import json, unittest
from pathlib import Path
from niyam import create_catalog,timeline,amendments
class Tests(unittest.TestCase):
    def setUp(self): self.db=create_catalog(json.loads(Path(__file__).with_name('catalog.json').read_text()))
    def tearDown(self): self.db.close()
    def test_no_future_docs(self): self.assertEqual(len(timeline(self.db,'2025-06-12')),2)
    def test_scope(self): self.assertEqual(len(timeline(self.db,'2025-12-31','commercial banks')),2)
    def test_amendment_cutoff(self):
        self.assertEqual(amendments(self.db,'bank-kyc-2025-11-28','2025-12-28'),[])
        self.assertEqual(amendments(self.db,'bank-kyc-2025-11-28','2025-12-29')[0]['id'],'bank-kyc-2025-12-29')
    def test_invalid_date(self):
        with self.assertRaises(ValueError): timeline(self.db,'2025-02-30')
if __name__=='__main__': unittest.main()
