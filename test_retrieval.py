import tempfile,unittest
from pathlib import Path
from retrieval import open_db,ingest,answer,demo,extract
class RetrievalTests(unittest.TestCase):
    def setUp(self): self.db=open_db(':memory:'); demo(self.db)
    def tearDown(self): self.db.close()
    def test_cutoff(self): self.assertEqual(answer(self.db,'CKYCR','2025-12-28')['evidence'],[])
    def test_evidence(self):
        e=answer(self.db,'CKYCR','2025-12-31','commercial banks')['evidence'][0]; self.assertEqual(e['mode'],'source_summary'); self.assertIn('13242',e['url'])
    def test_scope(self): self.assertEqual(answer(self.db,'CKYCR','2025-12-31','regulated entities')['evidence'],[])
    def test_idempotency(self):
        n=self.db.execute('select count(*) from chunks').fetchone()[0]; demo(self.db); self.assertEqual(n,self.db.execute('select count(*) from chunks').fetchone()[0])
    def test_unknown(self): self.assertEqual(answer(self.db,'unicorn','2025-12-31')['status'],'insufficient_evidence')
    def test_html(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.html'; p.write_text('<p>Sample</p><script>hidden</script>'); self.assertNotIn('hidden',extract(p)); self.assertIn('Sample',extract(p))
