import unittest,sqlite3
from contextlib import closing
from embeddings import Cache,hybrid,vector
from synthetic_regulations import database
class EmbeddingTests(unittest.TestCase):
 def setUp(self):
  self.db=database();self.c=sqlite3.connect(':memory:');self.calls=[]
  def provider(t,k,m,key):
   self.calls.append((t,k,m));return [1,0] if 'identity' in t or 'identification' in t else [0,1]
  self.cache=Cache(self.c,'fake-model','fake-key',provider)
 def tearDown(self):self.db.close();self.c.close()
 def test_cache(self):
  self.cache.get('identity','RETRIEVAL_QUERY');self.cache.get('identity','RETRIEVAL_QUERY');self.assertEqual(len(self.calls),1)
  self.cache.get('identity','RETRIEVAL_DOCUMENT');self.assertEqual(len(self.calls),2)
 def test_historical(self):
  out=hybrid(self.db,self.cache,'identity verification','2025-03-15','2025-03-15','demo_banks');self.assertIn('identity-R1',out[0]['document_id']);self.assertTrue(all(x['document_id'].endswith('R1') for x in out))
 def test_withdrawn(self):self.assertEqual(hybrid(self.db,self.cache,'identity','2026-09-01','2026-09-01','demo_banks'),[]);self.assertFalse(self.calls)
 def test_invalid(self):
  for v in ([],[0,0],[float('nan')],['x']):
   with self.assertRaises(ValueError):vector(v)
