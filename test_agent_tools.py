import unittest
from agent_tools import make_tools,offline_report
from workflow import evaluate,quality_gate
class ToolTests(unittest.TestCase):
    def test_date(self):
        a,b,c=make_tools(as_of='2025-05-01',known_at='2025-02-01'); self.assertTrue(a()['evidence'][0]['document_id'].endswith('R1')); self.assertTrue(all(r['published']<='2025-02-01' for r in b()['history']))
    def test_cite(self):
        a,b,c=make_tools(); self.assertTrue(c(['DEMO-E1'])['valid']); self.assertFalse(c(['RBI-1'])['valid']); self.assertFalse(c([])['valid'])
    def test_withdrawn(self): self.assertEqual(make_tools(as_of='2026-09-01',known_at='2026-09-01')[0]() ['evidence'],[])
    def test_scope(self):
        with self.assertRaises(ValueError): make_tools(scope='RBI')
    def test_trace(self): self.assertEqual(len(offline_report()['trace']),3)
    def test_quality(self): self.assertEqual(quality_gate(evaluate())['cases'],80)
    def test_bad_quality(self):
        with self.assertRaises(RuntimeError): quality_gate({'cases':2,'passed':1})
