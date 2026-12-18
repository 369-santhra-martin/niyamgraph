import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from retrieval import open_db,demo,ingest
from research_agent import graph,research
class ResearchTests(unittest.TestCase):
    def setUp(self):self.db=open_db(':memory:');demo(self.db)
    def tearDown(self):self.db.close()
    def test_edges_cutoff(self):
        self.assertEqual(graph(self.db,'bank-kyc-2025-11-28','2025-12-28'),[])
        self.assertEqual(graph(self.db,'bank-kyc-2025-11-28','2025-12-29')[0]['source'],'bank-kyc-2025-12-29')
    def test_future_root(self):self.assertEqual(graph(self.db,'bank-kyc-2025-11-28','2024-12-01'),[])
    def test_citations(self):
        r=research(self.db,'KYC','2025-06-12');self.assertTrue(r['evidence']);self.assertTrue(all(x['published']<='2025-06-12' for x in r['evidence']));self.assertEqual(r['evidence'][0]['citation_id'],'E1')
    @patch('research_agent.generate')
    def test_refuses_summary_generation(self,model):
        r=research(self.db,'CKYCR','2025-12-31',ai=True);self.assertEqual(r['ai']['status'],'primary_text_required');model.assert_not_called()
    @patch('research_agent.generate')
    def test_no_hit_no_model(self,model):
        r=research(self.db,'zzzzunknown','2025-12-31',ai=True);self.assertEqual(r['status'],'insufficient_evidence');model.assert_not_called()
    @patch('research_agent.generate',return_value={'status':'generated_unverified','text':'E1'})
    def test_primary_adapter(self,model):
        with TemporaryDirectory() as d:
            p=Path(d)/'doc.txt';p.write_text('Uniqueexample KYC reference');ingest(self.db,'bank-kyc-2025-12-29',p,'user_supplied_document')
            r=research(self.db,'Uniqueexample','2025-12-31',ai=True);self.assertEqual(r['ai']['status'],'generated_unverified');model.assert_called_once()
