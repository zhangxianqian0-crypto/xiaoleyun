import unittest,datetime as dt,sys,os,json
from unittest.mock import patch
sys.path.insert(0,'vercel/api')
import index as app
class AgentTest(unittest.TestCase):
 def setUp(self):
  self.enterContext(patch.dict(os.environ,AIHUBMIX_API_KEY='fake'))
  self.enterContext(app.app.app_context())
 def test_no_invented_leave(self):
  d=app.draft_patch({'form':'请假调休','fields':{'假别':'帮我明天请一天假','事由':'外出','开始日期':'2000-01-01'}},None,'帮我明天请一天假',dt.date(2026,12,31))
  self.assertEqual(d['vals'],['','2027-01-01','2027-01-01',''])
 def test_dates(self):
  today=dt.date(2026,12,17)
  self.assertEqual(str(app.calendar_day('下周五',today)),'2026-12-25')
  self.assertRaises(ValueError,app.calendar_day,'2026-02-29',today)
  self.assertEqual(str(app.calendar_day('后天',today)),'2026-12-19')
 def call(self,name,args):
  return {'choices':[{'message':{'role':'assistant','tool_calls':[{'id':'tool','type':'function','function':dict(name=name,arguments=json.dumps(args))}]}}]}
 def test_no_write(self):
  with patch.object(app,'upstream',return_value=self.call('submit_application',{})),patch.object(app,'employee_read') as oa:
   self.assertRaises(ValueError,app.run_web_agent,{'q':'帮我直接提交'})
   oa.assert_not_called()
 def test_guide_only(self):
  with patch.object(app,'upstream',return_value=self.call('prepare_draft',{'form':'差旅报销','fields':{}})),patch.object(app,'employee_read') as oa:
   self.assertRaises(ValueError,app.run_web_agent,{'q':'报销需要什么材料？'})
   oa.assert_not_called()
 def test_replan(self):
  def read(op):
   return app.jsonify({'name':'PRIVATE','annual':'5','comp':'1'} if op=='identity' else {'items':[]})
  calls=[]
  def model(url,h,body):
   calls.append(json.dumps(body))
   return self.call('whoami',{'scope':'年假'}) if len(calls)==1 else self.call('list_my_applications',{})
  with patch.object(app,'upstream',side_effect=model),patch.object(app,'employee_read',side_effect=read):
   result=app.run_web_agent({'q':'年假余额和审批记录'})
   self.assertEqual(result['person']['annual'],'5')
   self.assertEqual(result['records'],[])
   self.assertEqual(len(calls),2)
   self.assertNotIn('PRIVATE',calls[1])
 def test_guest_denied(self):
  with patch.object(app,'upstream') as model:
   r=app.app.test_client().post('/api/work',json={'op':'chat','q':'我要请假'},headers={'X-Yunfan':'work'})
   self.assertEqual(r.status_code,401)
   model.assert_not_called()
if __name__=='__main__':unittest.main()
