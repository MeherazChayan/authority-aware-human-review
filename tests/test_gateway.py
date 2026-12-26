import hashlib,json,unittest,concurrent.futures
from prototype.gate import Gateway
class TestGateway(unittest.TestCase):
 def test_protected_expiry_and_optional_execution(self):
  g=Gateway(0);p=g.submit('send_message','demo',ttl=2);q=g.submit('read_note','N1',ttl=2)
  g.advance(2)
  self.assertEqual(g.view(p['id'])['state'],'held')
  self.assertEqual(g.view(q['id'])['state'],'executed')
  self.assertEqual(len(g.snapshot()['actions']),1)
 def test_bound_approval_and_no_replay(self):
  g=Gateway();p=g.submit('delete_note','N1');a=g.assign(p['id'])
  with self.assertRaises(ValueError):g.decide(p['id'],'wrong',a['digest'],'approve')
  with self.assertRaises(ValueError):g.decide(p['id'],a['review_token'],'wrong','approve')
  g.decide(p['id'],a['review_token'],a['digest'],'approve')
  self.assertNotIn('N1',g.snapshot()['notes'])
  with self.assertRaises(ValueError):g.decide(p['id'],a['review_token'],a['digest'],'approve')
  self.assertEqual(len(g.snapshot()['actions']),1)
 def test_reject_defer_and_stale_token(self):
  g=Gateway(1);p=g.submit('send_message','demo');q=g.submit('read_note','N1')
  a=g.assign(p['id'])
  with self.assertRaises(ValueError):g.assign(q['id'])
  g.decide(p['id'],a['review_token'],a['digest'],'defer')
  a2=g.assign(p['id'])
  with self.assertRaises(ValueError):g.decide(p['id'],a['review_token'],a['digest'],'approve')
  g.decide(p['id'],a2['review_token'],a2['digest'],'reject')
  g.advance(4)
  self.assertEqual(g.view(p['id'])['state'],'vetoed')
  self.assertEqual(len(g.snapshot()['actions']),1)
 def test_no_response_fails_closed_even_if_optional(self):
  g=Gateway(1);x=g.submit('archive_note','N1',ttl=1);a=g.assign(x['id'])
  g.advance()
  self.assertEqual(g.view(x['id'])['state'],'held')
  with self.assertRaises(ValueError):g.decide(x['id'],a['review_token'],a['digest'],'approve')
  self.assertEqual(g.snapshot()['actions'],[])
 def test_immutable_binding(self):
  g=Gateway();p=g.submit('send_message','demo');a=g.assign(p['id'])
  g._entries[p['id']].command='{"tool":"send_message","target":"changed","content":""}'
  with self.assertRaises(ValueError):g.decide(p['id'],a['review_token'],a['digest'],'approve')
  self.assertEqual(g.snapshot()['actions'],[])
 def test_concurrent_capacity(self):
  g=Gateway(1);p=[g.submit('send_message','demo') for _ in range(8)]
  def claim(x):
   try:g.assign(x['id']);return True
   except ValueError:return False
  with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:result=list(ex.map(claim,p))
  self.assertEqual(sum(result),1)
 def test_policy_and_registry(self):
  g=Gateway(1);p=g.submit('send_message','demo',risk=.05)
  with self.assertRaises(ValueError):g.submit('risky_external_tool','demo')
  a=g.schedule('Rolling')
  self.assertEqual(a[0]['id'],p['id'])
  self.assertEqual(a[0]['consequence'],2)
 def test_audit_hash(self):
  g=Gateway();g.submit('read_note','N1',ttl=1);g.advance()
  prev='0'*64
  for r in g.snapshot()['audit']:
   d=dict(r);h=d.pop('hash');self.assertEqual(d['previous'],prev)
   self.assertEqual(hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':')).encode()).hexdigest(),h)
   prev=h
