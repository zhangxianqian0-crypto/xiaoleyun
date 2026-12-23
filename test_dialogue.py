import sys,datetime,unittest
from unittest.mock import patch
sys.path.insert(0,'vercel/api')
import index as a
class Dialogue(unittest.TestCase):
 def test_next(self):
  for i,order in enumerate(a.ORDER):
   if i==1:continue
   fields=list(a.FORM_FIELDS.values())[i]
   vals=['']*len(fields)
   for n in range(len(order)):
    r={}
    errors=['请提供 LGL- 编号'] if i==3 and not vals[4] else []
    a.next_question(dict(i=i,vals=vals),fields,errors,[],'',r)
    ask=r['pending']['ask']
    self.assertLessEqual(len(ask),2)
    for k in ask:self.assertFalse(vals[fields.index(k)])
    vals[order[n]]='已知'
 def test_explicit(self):
  d=dict(i=0,vals=['']*10)
  x=dict(application_no='TR-20261001-001',form_code='TRIP',destination='上海')
  source=dict(destination='上海',visit_target='甲',transport_mode='高铁',purpose='演示',start_date='2026-10-02',end_date='2026-10-03')
  with patch.object(a,'own_detail',return_value=dict(data=source)) as read:
   a.history_values(d,'出差申请',dict(items=[x]),dict(trace=[]))
   read.assert_called_once()
   self.assertEqual(d['vals'],['']*10)
   a.history_values(d,'沿用上次',dict(items=[x]),dict(trace=[]))
   self.assertEqual(d['vals'][:6],['上海','','','演示','甲','高铁'])
 def test_local(self):
  for i,first,history,j,expected in [
   (3,'合同A',{'合同名称':'合同A','合同相对方':'甲方','法务审核编号':'LGL-0123'},4,'LGL-0123'),
   (4,'客户A',{'客户名称':'客户A','产品':'云盘','标准价':'2000'},1,'云盘'),
   (5,'活动A',{'活动名称':'活动A','发放对象':'会员'},5,'会员')]:
   v=['']*len(list(a.FORM_FIELDS.values())[i]);v[0]=first
   d=dict(i=i,vals=v,recent=[dict(i=i,values=history)])
   a.history_values(d,first,dict(items=[]),dict(trace=[]))
   self.assertEqual(v[j],expected)
   self.assertNotIn('2000',v)
 def test_ambiguous(self):
  d=dict(i=4,vals=['甲','','','','',''],recent=[dict(i=4,values={'客户名称':'甲','产品':k}) for k in ['A','B']])
  a.history_values(d,'甲',dict(items=[]),dict(trace=[]))
  self.assertEqual(d['vals'][1],'')
 def test_duration(self):
  d=a.draft_patch(dict(form='出差申请',fields={'出差事由':'待三天','出差地点':'上海'}),None,'下周一去上海，待三天',datetime.date(2026,12,17))
  self.assertEqual(d['vals'][:4],['上海','2026-12-21','2026-12-23',''])
 def test_calendar_followup(self):
  old=dict(i=2,vals=['年假','2026-12-21','',''],ask=['结束日期','事由'])
  d=a.draft_patch(dict(form='请假调休',fields={}),old,'下周三结束',datetime.date(2026,12,17))
  self.assertEqual(d['vals'][1:3],['2026-12-21','2026-12-23'])
