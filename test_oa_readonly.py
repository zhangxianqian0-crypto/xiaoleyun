import sys, os, hashlib, json, unittest
from unittest.mock import patch
sys.path.insert(0,'vercel/api')
import index

class CourseLimits(unittest.TestCase):
 def test_scope(self):
  with patch.dict(os.environ,YUNFAN_OA_KEY='mock',YUNFAN_OA_URL=index.COURSE_BASE+'/mcp',YF_COURSE_READONLY_ID='T1',YF_EMPLOYEE_BINDING=json.dumps(dict(name='员工甲',number='T1',digest=hashlib.sha256(b'mock').hexdigest()))),patch.dict(index.app.config,SECRET_KEY='mock'),index.app.test_request_context('/'),patch('urllib.request.build_opener') as factory:
   auth={'Authorization':'Bearer mock'}
   url=index.COURSE_READS[0]
   with self.assertRaises(ValueError):index.upstream(url,auth)
   index.session['owner']=True
   for addr in (url+'?x',index.COURSE_BASE+'/mcp','http://example.invalid/api/v1/whoami'):
    with self.assertRaises(ValueError):index.upstream(addr,auth)
   with self.assertRaises(ValueError):index.upstream(url,auth,{})
   os.environ['YF_COURSE_READONLY_ID']='T2'
   with self.assertRaises(ValueError):index.upstream(url,auth)
   factory.assert_not_called()
   os.environ['YF_COURSE_READONLY_ID']='T1'
   from unittest.mock import MagicMock
   response=MagicMock()
   response.__enter__.return_value.read.return_value=b'{}'
   factory.return_value.open.side_effect=[TimeoutError(),response]
   self.assertEqual(index.upstream(url,auth),{})
   self.assertEqual(factory.return_value.open.call_count,2)
   self.assertEqual(factory.return_value.open.call_args.args[0].get_method(),'GET')

 def test_read_retry(self):
  import urllib.error
  from unittest.mock import MagicMock
  url='https://example.invalid/api/v1/applications'
  response=MagicMock()
  response.__enter__.return_value.read.return_value=b'{}'
  with patch.object(index.urllib.request,'build_opener') as factory:
   fetch=factory.return_value.open
   fetch.side_effect=[urllib.error.HTTPError(url,503,'',{},None),response]
   self.assertEqual(index.upstream(url,{}),{})
   self.assertEqual(fetch.call_count,2)
   fetch.side_effect=[urllib.error.HTTPError(url,403,'',{},None)]
   with self.assertRaisesRegex(ValueError,'OA 工作台.*403'):index.upstream(url,{})
   self.assertEqual(fetch.call_count,3)

class ReadOnlyOA(unittest.TestCase):
 def setUp(self):
  self.client=index.app.test_client()
  self.enterContext(patch.dict(index.app.config,SECRET_KEY='local-test-only'))
  self.enterContext(patch.dict(os.environ, YUNFAN_OA_KEY='mock',YUNFAN_OA_URL='https://oa.invalid/api/v1/',YF_EMPLOYEE_BINDING=json.dumps(dict(name='员工甲',number='T1',digest=hashlib.sha256(b'mock').hexdigest()))))
  self.who={'姓名':'员工甲','工号':'T1','假期余额':{'年假':0,'调休':1.5}}
  self.items={'applications':[{'application_no':'TR-20261215-001','status':'审批中','title':'出差','secret':'private'}]}
  self.calls=[]
  self.enterContext(patch.object(index,'upstream',self.mock))
 def mock(self,url,headers,body=None):
  self.assertIsNone(body)
  self.assertEqual(headers,{'Authorization':'Bearer mock'})
  self.calls.append(url)
  return {'https://oa.invalid/api/v1/whoami':self.who,'https://oa.invalid/api/v1/applications':self.items}[url]
 def query(self,op):
  return self.client.post('/api/work',headers={'X-Yunfan':'work'},json={'op':op})
 def login(self):
  with self.client.session_transaction() as s:s['owner']=True
 def test_guest(self):
  for op in ('oa','identity'):self.assertEqual(self.query(op).status_code,401)
  self.assertFalse(self.calls)
 def test_unsafe(self):
  self.login()
  os.environ['YUNFAN_OA_URL']='http://oa.invalid'
  for op in ('oa','identity'):self.assertEqual(self.query(op).status_code,409)
  self.assertFalse(self.calls)
 def test_mismatch(self):
  self.login()
  self.who['工号']='T2'
  self.assertEqual(self.query('oa').status_code,409)
  self.assertEqual(len(self.calls),1)
 def test_ok(self):
  self.login()
  self.assertEqual(self.query('identity').json['annual'],'0')
  self.assertEqual(self.query('identity').json['comp'],'1.5')
  self.assertEqual(self.query('oa').json['items'][0]['status'],'审批中')
  self.assertNotIn('secret',self.query('oa').json['items'][0])
 def test_missing(self):
  self.login()
  self.items={}
  self.assertEqual(self.query('oa').status_code,502)
  self.who['假期余额']={}
  self.assertIsNone(self.query('identity').json['annual'])
if __name__=='__main__':unittest.main()
