import os
os.environ['YF_PUBLIC_ORIGIN']='https://workbench.example.invalid'
import sys, os, hashlib, json, unittest
from unittest.mock import patch
sys.path.insert(0,'vercel/api')
import index

class Staff(unittest.TestCase):
 def setUp(self):
  self.a,self.b='a'*24,'b'*24
  for ctx in (patch.dict(os.environ,YUNFAN_OA_KEY=self.a,YUNFAN_OA_URL='https://example.invalid',YF_STAFF_ACCOUNTS=json.dumps({'T2':dict(name='乙',key=self.b)}),YF_EMPLOYEE_BINDING=json.dumps(dict(number='T1',name='甲',digest=hashlib.sha256(self.a.encode()).hexdigest()))),patch.dict(index.app.config,SECRET_KEY=b'test'),patch.object(index,'secret',hashlib.sha256(b'local-pass').hexdigest())):
   ctx.start()
   self.addCleanup(ctx.stop)
  self.c=index.app.test_client()
 def call(self,op,**kw):
  return self.c.post('/api/work',headers={'X-Yunfan':'work'},json=dict(op=op,**kw))
 def test_remember_browser(self):
  import time
  for remembered,days in [(True,30),(False,4/24)]:
   r=self.call('employee_login',number='T1',password=self.a,remember=remembered)
   cookie=self.c.get_cookie('__Host-yunfan')
   self.assertAlmostEqual(cookie.expires.timestamp()-time.time(),days*86400,delta=3)
   self.assertTrue(cookie.secure and cookie.http_only)
   new=index.app.test_client()
   new.set_cookie(cookie.key,cookie.value)
   with patch('itsdangerous.timed.TimestampSigner.get_timestamp',return_value=int(time.time())):
    self.assertTrue(new.post('/api/work',headers={'X-Yunfan':'work'},json={'op':'status'}).json['login'])
   for hours in [5,721]:
    with patch('itsdangerous.timed.TimestampSigner.get_timestamp',return_value=int(time.time()-3600*hours)):
     self.call('employee_login',number='T1',password=self.a,remember=remembered)
    self.assertEqual(self.call('status').json['login'],remembered and hours<720)
   self.call('logout')
  self.call('employee_login',number='T2',password=self.b,remember=True)
  with patch.dict(os.environ,YF_STAFF_ACCOUNTS='{}'):
   self.assertFalse(self.call('status').json['login'])
  self.call('logout')
  self.assertFalse(self.call('status').json['login'])
 def test_staff_isolation(self):
  for number,password in [('T1',self.b),('T2',self.a),('T2','local-pass'),('T3',self.a)]:
   self.assertEqual(self.call('employee_login',number=number,password=password).status_code,401)
  scopes=[]
  for number,password in [('T1','local-pass'),('T1',self.a),('T2',self.b)]:
   r=self.call('employee_login',number=number,password=password)
   self.assertNotIn(password,r.text)
   self.assertEqual(r.json['configured']['number'],number)
   scopes.append(r.json['scope'])
   with self.c.session_transaction() as s:
    self.assertNotIn('owner',s)
    self.assertNotIn(password,str(s))
   self.assertEqual(self.call('status').json['scope'],scopes[-1])
   self.call('logout')
   self.assertFalse(self.call('status').json['login'])
  self.assertEqual(scopes[0],scopes[1])
  self.assertNotEqual(scopes[0],scopes[2])
 def test_identity_guard(self):
  self.assertIn(self.call('shared_oa').status_code,(401,403))
  self.call('employee_login',number='T2',password=self.b)
  with patch.object(index,'upstream',return_value={'姓名':'甲','工号':'T1'}) as up:
   self.assertEqual(self.call('oa').status_code,409)
   self.assertEqual(up.call_args.args[1]['Authorization'],'Bearer '+self.b)
   self.assertEqual(up.call_count,1)
  with patch.dict(os.environ,YF_STAFF_ACCOUNTS='{}'):
   self.assertFalse(self.call('status').json['login'])
 def test_desktop_entry(self):
  import time,hmac
  origin='http://127.0.0.1:3092'
  def enter(age=0,key=self.a,source=origin):
   issued=str(int(time.time())-age)
   nonce='1'*48
   payload='|'.join(['yunfan-work-entry-v1','https://workbench.example.invalid',origin,issued,nonce])
   mac=hmac.new(key.encode(),payload.encode(),'sha256').hexdigest()
   return self.c.post('/api/work-entry',headers={'Origin':source},data=dict(issued=issued,nonce=nonce,mac=mac))
  self.assertEqual(enter(age=61).status_code,403)
  self.assertEqual(enter(key=self.b).status_code,403)
  self.assertEqual(enter(source='https://example.invalid').status_code,403)
  self.assertFalse(self.call('status').json['login'])
  self.assertEqual(enter().status_code,200)
  self.assertAlmostEqual(self.c.get_cookie('__Host-yunfan').expires.timestamp()-time.time(),30*86400,delta=3)
  self.assertEqual(self.call('status').json['configured']['number'],'T1')
