import sys,os,unittest,datetime as dt
from unittest.mock import patch
sys.path.insert(0,'vercel/api')
import index as api

class Unified(unittest.TestCase):
 def test_all_six(self):
  rules=['差旅规定','出差结束后 30 日内','人事规定','合同专用章','销售规定','面额不得超过 100 元，有效期不得超过 30 天']
  docs=[('财务与差旅库',title,body,1) for title,body in zip(api.RULES,rules)]
  with api.app.test_request_context('/'),patch.object(api,'load_catalog',return_value=docs),patch.dict(os.environ,YUNFAN_KB_KEY='fake'),patch.object(api,'employee_read',return_value=api.jsonify(items=[])),patch.object(api,'upstream',side_effect=AssertionError('unnecessary model call')):
   for i,name in enumerate(api.FORM_FIELDS):
    with self.subTest(form=name):
     r=api.run_web_agent(dict(q='帮我办理'+name))
     self.assertIn('核对 OA 身份',r['trace'])
     self.assertNotIn('draft',r)
     if i==1:self.assertTrue(r['officeText'])
     else:self.assertEqual(i,r['pending']['i'])
     if i==3:
      self.assertEqual(r['pending']['ask'],['法务审核编号'])
      self.assertEqual(r['pending']['vals'][3],'合同专用章')
 def test_reuse(self):
  with patch.object(api,'own_detail',return_value=dict(data=dict(contract_name='测试',copies=2,legal_review_no='LGL-ABC'))):
   d=dict(i=3,vals=['']*6)
   source=dict(items=[dict(form_code='SEAL',application_no='SE-20261201-001')])
   api.history_values(d,'帮我办理合同用印',source,dict(trace=[]))
   self.assertFalse(any(d['vals']))
   api.history_values(d,'沿用上次',source,dict(trace=[]))
   self.assertEqual(d['vals'],['测试','','','','LGL-ABC','2'])
 def test_archive(self):
  today=dt.date(2026,12,20)
  catalog=[('历史文件库','员工手册','旧',1),('通用库','员工手册','新',1),('其他','将来','生效日期：2028-01-01',1)]
  with patch.object(api,'load_catalog',return_value=catalog):
   self.assertEqual(list(api.documents('',today,lambda title:True)),[('员工手册','新')])
