import unittest
from synthetic_regulations import database,resolve,research,benchmark
class FictionalTests(unittest.TestCase):
    def setUp(self): self.db=database()
    def tearDown(self): self.db.close()
    def test_count(self): self.assertEqual(self.db.execute('SELECT COUNT(*) FROM clauses').fetchone()[0],48)
    def test_effective(self): self.assertTrue(all(x['revision']==1 for x in resolve(self.db,'2025-03-20','2025-03-20','demo_banks')))
    def test_knowledge(self): self.assertTrue(all(x['revision']==1 for x in resolve(self.db,'2025-05-01','2025-02-01','demo_banks')))
    def test_updated(self): self.assertTrue(all(x['revision']==2 for x in resolve(self.db,'2025-05-01','2025-05-01','demo_banks')))
    def test_withdrawn(self): self.assertEqual(resolve(self.db,'2026-09-01','2026-09-01','demo_banks'),[])
    def test_scope(self): self.assertTrue(all(x['scope']=='demo_lenders' for x in resolve(self.db,'2025-05-01','2025-05-01','demo_lenders')))
    def test_retrieval(self): self.assertEqual(research(self.db,'record retention','2025-05-01','2025-05-01','demo_banks')['evidence'][0]['document_id'],'DFA-demo_banks-retention-R2')
    def test_abstention(self): self.assertEqual(research(self.db,'astronomy','2025-05-01','2025-05-01','demo_banks')['status'],'insufficient_evidence')
    def test_provenance(self): self.assertTrue(all(x['provenance']=='synthetic' for x in resolve(self.db,'2025-05-01','2025-05-01','demo_banks')))
    def test_benchmark(self): self.assertEqual(benchmark(self.db)['passed'],80)
