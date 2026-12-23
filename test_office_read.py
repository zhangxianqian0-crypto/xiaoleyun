import sys, unittest, datetime as dt
from unittest.mock import patch
sys.path.insert(0,'vercel/api')
import index as app

class Office(unittest.TestCase):
 def setUp(self):
  self.items=[dict(application_no=f'TR-20261201-00{i}',form_code='TRIP',status='已通过',reimbursed=False,destination=city) for i,city in enumerate(['上海','杭州'])]
  self.docs=[('费用报销管理办法','出差结束后 30 日内提交')]
  self.end='2026-12-10'
 def ask(self,q,state=None):
  result={'trace':[]}
  def detail(x):
   return dict(data=dict(destination=x['destination'],start_date='2026-12-08',end_date=self.end,lodging_per_night=550),reimbursed=None)
  with patch.object(app,'documents',return_value=self.docs),patch.object(app,'own_detail',side_effect=detail):
   result['text']=app.expense(q,state or {},{'items':self.items},dt.date(2026,12,17),result)
  return result
 def test_select_before_fetch(self):
  from flask import jsonify
  with app.app.test_request_context(),patch.object(app,'employee_read',side_effect=lambda op:jsonify(items=self.items)),patch.object(app,'load_catalog',return_value=[]),patch.object(app,'own_detail') as detail,patch.object(app,'upstream') as model:
   r=app.run_web_agent({'q':'帮我办理差旅报销'})
   self.assertIn('candidates',r['expense'])
   detail.assert_not_called()
   model.assert_not_called()
   with patch.object(app,'expense',return_value='核验中') as match:
    app.run_web_agent({'q':'第二张','expense':r['expense']})
    self.assertEqual(match.call_args.args[1]['no'],self.items[1]['application_no'])
    self.assertNotIn('2',match.call_args.args[0])
    model.assert_not_called()
 def test_choice(self):
  r=self.ask('帮我报销住宿900元')
  self.assertNotIn('draft',r)
  self.assertEqual(self.ask('第二张',r['expense'])['draft']['vals'][1:],['杭州','900','住宿'])
 def test_uncertain(self):
  self.docs=[]
  self.assertNotIn('draft',self.ask('帮我报销上海住宿900元'))
 def test_budget(self):
  r=self.ask('帮我报销上海住宿预算900元')
  self.assertNotIn('draft',r)
  self.assertEqual(r['expense']['amount'],'')
 def test_deadline(self):
  self.end='2026-11-17'
  self.assertIn('draft',self.ask('上海住宿900元'))
  self.end='2026-11-16'
  self.assertNotIn('draft',self.ask('上海住宿900元'))
 def test_revalidate(self):
  r=self.ask('报销上海住宿')
  self.items[0]['reimbursed']=True
  self.assertNotIn('draft',self.ask('900元',r['expense']))
 def test_foreign(self):
  with app.app.test_request_context(),patch.object(app,'upstream') as http:
   app.g.owned_numbers=set()
   self.assertRaises(ValueError,app.own_detail,self.items[0])
   http.assert_not_called()
