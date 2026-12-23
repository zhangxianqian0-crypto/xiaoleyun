import sys,unittest
from unittest.mock import patch
sys.path.insert(0,'vercel/api')
import index as a
class Trial(unittest.TestCase):
 def setUp(self):
  self.enterContext(patch.dict(a.app.config,SECRET_KEY='test-only'))
  self.enterContext(patch.object(a,'trial_enabled',return_value=True))
  self.c=a.app.test_client()
  self.h={'X-Yunfan':'work'}
  self.status=self.call('status').json
 def call(self,op,**params):
  return self.c.post('/api/work',json=dict(op=op,**params),headers=self.h)
 def test_visitor(self):
  self.assertFalse(self.status['login'])
  self.assertNotIn('configured',self.status)
  self.assertEqual(self.status['trialNumber'],self.call('status').json['trialNumber'])
 def test_admin(self):
  for op in ('identity','oa','chat','preload'):
   self.assertEqual(self.call(op,owner=True).status_code,401)
 def test_profile(self):
  with patch.object(a,'run_web_agent',side_effect=lambda _:dict(person=a.employee_read('identity').json,trace=[])),patch.object(a,'upstream') as http:
   p=self.call('trial_chat',q='我是谁',profile=dict(number='TEST001',level='P7',annual='-5',owner=True)).json['person']
   self.assertEqual(p['number'],self.status['trialNumber'])
   self.assertEqual(p['level'],'P7')
   self.assertEqual(p['annual'],'5')
   http.assert_not_called()
 def test_visitor_details(self):
  with a.app.test_request_context():
   a.g.simulated=a.simulated_employee({})
   trip=a.employee_read('oa').json['items'][0]
   self.assertEqual(a.own_detail(trip)['data']['destination'],'上海')
   self.assertRaises(ValueError,a.own_detail,dict(application_no='TR-20250101-999'))
 def test_logout(self):
  with self.c.session_transaction() as s:s.clear();s['owner']=True
  self.assertFalse(self.call('logout').json['login'])
  self.assertTrue(self.call('status').json['trial'])
  self.assertEqual(self.call('identity').status_code,401)
 def test_limits(self):
  self.assertEqual(self.call('trial_chat',q='x'*1501).status_code,400)
  with patch.object(a,'trial_limit',return_value=False):self.assertEqual(self.call('trial_chat',q='hi').status_code,429)
