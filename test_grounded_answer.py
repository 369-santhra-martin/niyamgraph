import unittest,json
from contextlib import closing
from synthetic_regulations import database,research
from grounded_answer import answer,validate,offline_candidate
class GroundedTests(unittest.TestCase):
 def setUp(self):
  self.args=('identity verification','2025-05-01','2025-05-01','demo_banks')
  with closing(database()) as db:self.bundle=research(db,*self.args)
 def test_offline(self):self.assertEqual(answer(*self.args)['status'],'verified_excerpts')
 def test_wrong_value(self):
  c=offline_candidate(self.bundle);c['claims'][0]['quote']='example threshold 9999 fictional units.';self.assertEqual(validate(c,self.bundle)['status'],'rejected')
 def test_unknown_id(self):
  c=offline_candidate(self.bundle);c['claims'][0]['citation_id']='DEMO-E99';self.assertEqual(validate(c,self.bundle)['status'],'rejected')
 def test_extra_text(self):
  c=offline_candidate(self.bundle);c['advice']='invented advice';self.assertEqual(validate(c,self.bundle)['status'],'rejected')
 def test_substring(self):
  c=offline_candidate(self.bundle);c['claims'][0]['quote']='20 fictional units.';self.assertEqual(validate(c,self.bundle)['status'],'rejected')
 def test_mock_model(self):
  result=answer(*self.args,live=True,model=lambda *a:{'status':'generated_unverified','text':json.dumps(offline_candidate(self.bundle))});self.assertEqual(result['status'],'verified_excerpts')
 def test_bad_json(self):self.assertEqual(answer(*self.args,live=True,model=lambda *a:{'status':'generated_unverified','text':'not JSON'})['status'],'rejected')
 def test_missing_model(self):self.assertEqual(answer(*self.args,live=True,model=lambda *a:{'status':'not_configured'})['status'],'model_unavailable')
 def test_withdrawn(self):self.assertEqual(answer('identity verification','2026-09-01','2026-09-01','demo_banks')['status'],'insufficient_evidence')
 def test_scope(self):self.assertEqual(answer('What is RBI KYC rule?',*self.args[1:])['status'],'outside_demo_scope')
 def test_old_version(self):
  r=answer('identity verification','2025-03-15','2025-03-15','demo_banks');self.assertTrue(all(x['document_id'].endswith('R1') for x in r['claims']))
