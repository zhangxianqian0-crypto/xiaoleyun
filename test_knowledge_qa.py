import sys,unittest,datetime
from unittest.mock import patch
sys.path.insert(0,'vercel/api')
import index as a

class Knowledge(unittest.TestCase):
 def query(self,q,level='P6',prev='',city=''):
  text="""## 第三条 城市级别
- 一线城市：北京、上海、广州、深圳。
- 二线城市：省会城市，包括南京、成都。
## 第四条 住宿标准
| 一线城市 | 500 | 600 | 800 |
| 二线城市 | 350 | 450 | 600 |
| 其他城市 | 280 | 350 | 450 |
"""
  with patch.object(a,'documents',return_value=[(a.TRAVEL,text),(a.EXPENSE,'## 第七条 市内交通\n每日上限 150 元。')]):
   return a.answer_policy(q,datetime.date.today(),{'city':city},prev,lambda op:dict(level=level),[])
 def test_levels(self):
  for level,cap in [('P5',500),('P6',600),('P7',600),('P8',800),('P9',800)]:
   result=self.query('上海酒店住宿费最多报多少',level)
   self.assertIn(f'每人每晚 {cap} 元',result)
   self.assertNotIn('150',result)
 def test_unknown(self):
  for level in [None,'P10','P99']:
   self.assertNotIn('600',self.query('上海住宿标准',level))
 def test_followup(self):
  r=self.query('那成都呢？',prev='上海住宿标准')
  self.assertIn('450 元',r)
  self.assertNotIn('600 元',r)
 def test_switch(self):
  r=self.query('打车最多报多少',prev='去上海出差住宿费一天多少钱')
  self.assertIn('150',r)
  self.assertNotIn('住宿',r)
 def test_city_ambiguous(self):
  r=self.query('住宿费多少钱？')
  self.assertIn('一线城市',r)
  self.assertIn('二线城市',r)
  self.assertNotIn('上海',r)
 def test_comparison(self):
  r=self.query('上海成都住宿标准对比')
  self.assertIn('450 元',r);self.assertIn('600 元',r)
 def test_nights(self):
  self.assertIn('1800 元',self.query('上海住宿三晚最多多少？'))
 def test_unsupported(self):
  self.assertIn('没有找到',self.query('可以带宠物进公司吗'))
 def test_explicit(self):
  self.assertIn('800 元',self.query('P8上海住宿费上限是多少'))
 def test_no_oa_leak(self):
  self.assertEqual(a.prior_question({'history':[dict(q='原始单据内容',a='核对 OA 身份')]}),'')
