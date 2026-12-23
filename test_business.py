import sys,unittest,datetime as dt
from unittest.mock import patch
sys.path.insert(0,'vercel/api')
import index as api

class Business(unittest.TestCase):
 def check(self,i,values,rule):
  result={'trace':[]}
  with patch.object(api,'documents',return_value=[(api.RULES[i],rule)]):
   api.business(dict(i=i,vals=values),'',dict(items=[],annual='1'),dt.date(2026,12,17),result)
  return result
 def test_contract(self):
  r=self.check(3,['合同','甲','','公章','','1'],'合同专用章')
  self.assertEqual(r['pending']['vals'][3],'合同专用章')
  self.assertIn('LGL-',r['officeText'])
  self.assertNotIn('draft',r)
 def test_coupon(self):
  for face,days in [('101','30'),('100','31')]:
   r=self.check(5,['活动','500',face,'满200',days,'新人','0'],'面额不得超过 100 元。有效期不得超过 30 天。发放总额超过 20,000 元')
   self.assertNotIn('draft',r)
 def test_discount(self):
  rule='不得低于 7.0 折。9.0 折及以上。8.0 折（含）至 9.0 折：直属主管 → 销售总监。'
  for rate in ('6.9','7.0','8.0','9.0'):
   r=self.check(4,['甲','产品','100',rate,'1','续约'],rule)
   if rate=='6.9':self.assertNotIn('draft',r)
   else:self.assertEqual(float(r['draft']['vals'][4]),float(rate)*10)
 def test_balance(self):
  r=self.check(2,['年假','2026-12-28','2026-12-29','搬家'],'年假')
  self.assertIn('超过当前余额',r['officeText'])
  self.assertNotIn('draft',r)
 def test_no_rule(self):
  with patch.object(api,'documents',return_value=[]):
   self.assertRaises(ValueError,api.business,dict(i=3,vals=['']*6),'',{},dt.date.today(),{'trace':[]})
 def test_catalog_auth(self):
  with api.app.test_request_context(),patch.object(api,'kb_get') as read:
   self.assertRaises(ValueError,api.load_catalog)
   read.assert_not_called()
