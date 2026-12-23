import os,sys,unittest
from unittest.mock import patch
sys.path.insert(0,'vercel/api')
import index as a

class Flow(unittest.TestCase):
 def setUp(self):
  self.docs=[(a.COUPON,'## 第四条　如何申请\n在 OA 提交优惠券发放申请。'),
             (a.LEAVE,'## 第二条　如何申请\n在 OA 提交请假调休申请。\n## 第四条　病假\n当日提交。\n## 第五条　事假\n事假应提前 1 个工作日申请。')]
  self.enterContext(a.app.test_request_context('/'))
  self.enterContext(patch.dict(os.environ,YUNFAN_KB_KEY='test'))
  self.enterContext(patch.object(a,'load_catalog',return_value=[]))
  self.enterContext(patch.object(a,'documents',return_value=self.docs))
  self.upstream=a.upstream
  self.enterContext(patch.object(a,'upstream',side_effect=AssertionError('unexpected remote request')))
 def query(self,q,history=None):
  r=a.run_web_agent(dict(q=q,history=history or []))
  self.assertNotIn('draft',r)
  return r['officeText']
 def test_personal_leave(self):
  for q in ('我想申请事假，怎么操作？','事假怎么请','如何办理事假'):
   text=self.query(q)
   self.assertIn('请假调休',text)
   self.assertIn('1 个工作日',text)
   self.assertNotIn('优惠券',text)
 def test_sick_leave(self):
  self.assertIn('当日提交',self.query('病假怎么申请？'))
 def test_coupon(self):
  self.assertIn('优惠券发放',self.query('优惠券怎么申请？'))
 def test_switch(self):
  self.assertNotIn('优惠券',self.query('事假怎么申请？',[dict(q='优惠券怎么申请',a='检索课程知识库')]))
 def test_missing_policy(self):
  self.docs.pop()
  self.assertIn('未查到',self.query('事假如何申请？'))
 def test_ambiguous(self):
  self.assertIn('请说明',a.evidence_answer('怎么申请？',dict(self.docs),None,['优惠券']))
 def test_deadline(self):
  a.g.work_deadline=a.time.monotonic()-1
  with patch.object(a.urllib.request,'build_opener') as build:
   with self.assertRaisesRegex(ValueError,'超时'):self.upstream('https://example.invalid',{})
   build.return_value.open.assert_not_called()

class LazyCatalog(unittest.TestCase):
 def test_partial_then_full(self):
  with a.app.test_request_context('/'),patch.dict(os.environ,YUNFAN_KB_KEY='demo'),patch.object(a,'staff_session',return_value=True),patch.object(a,'kb_course',return_value=True),patch.object(a,'_catalog',None),patch.object(a,'kb_get') as get:
   get.side_effect=[[dict(name='模拟',id='lib')],[dict(id=str(i),parse_status='completed',title=t) for i,t in enumerate([a.COUPON,a.LEAVE])],[dict(content='请假')],[dict(content='优惠券')]]
   for _ in range(2):
    self.assertEqual(a.load_catalog(lambda t:t==a.LEAVE)[0][2],'请假')
   self.assertEqual(get.call_count,3)
   self.assertIn('/chunks/1?',get.call_args.args[0])
   self.assertEqual([d[2] for d in a.load_catalog()],['优惠券','请假'])
   self.assertEqual(get.call_count,4)
