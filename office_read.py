"""Read-only server tools. Bundled with workspace_api.part."""
import re, datetime as dt
NUMBER=r'[A-Z]{2,8}-[0-9]{8}-[0-9]{3,}'
def own_detail(item):
 no=item['application_no']
 if getattr(g,'simulated',None):
  if getattr(g,'sim_detail',{}).get('application_no')!=no:raise ValueError('未找到该单据。')
  return g.sim_detail
 if not re.fullmatch(NUMBER,no) or no not in getattr(g,'owned_numbers',()):
  raise ValueError('未在本人 OA 列表中找到该单据。')
 base=os.environ['YUNFAN_OA_URL'].rstrip('/').removesuffix('/mcp').removesuffix('/api/v1')
 d=upstream(base+'/api/v1/applications/'+no,{'Authorization':'Bearer '+employee_key()})
 if not isinstance(d,dict) or not isinstance(d.get('data'),dict) or any(d.get(k)!=item.get(k) for k in ('application_no','form_code','status')):
  raise ValueError('单据详情与列表不一致，请稍后重查。')
 return d

def kb_get(path):
 if not os.getenv('YUNFAN_KB_KEY'):raise ValueError('知识库未配置，暂时无法核对制度。')
 rows=upstream(kb_root()+path,{'X-API-Key':os.environ['YUNFAN_KB_KEY']}).get('data')
 if not isinstance(rows,list):raise ValueError('暂时无法读取知识库。')
 return rows

import threading,time
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
_catalog_lock=threading.Lock()
_catalog=None

def load_catalog(select=None):
 global _catalog
 if not (staff_session() or (getattr(g,'trial',False) and kb_course())) or not (kb_course() or kb_root().startswith('https://')):
  raise ValueError('请先登录并配置知识库。')
 key=(kb_root(),hashlib.sha256(os.environ['YUNFAN_KB_KEY'].encode()).digest())
 def ident(row):
  value=row['id']
  if not re.fullmatch('[a-zA-Z0-9_-]{1,96}',value):raise ValueError('知识库编号无效')
  return value
 def pages(path):
  for page in range(1,101):
   rows=kb_get(path+f'?page={page}&page_size=100')
   yield from rows
   if len(rows)<100:return
  raise ValueError('知识库分页超出范围')
 def listing(b):
  return [(b['name'],d) for d in pages('/knowledge-bases/'+ident(b)+'/knowledge')]
 def fetch(pair):
  library,d=pair
  if d.get('parse_status')!='completed':raise ValueError('知识库尚有文档未解析完成。')
  chunks=list(pages('/chunks/'+ident(d)))
  if not chunks:raise ValueError('知识库文档内容为空。')
  return library,d['title'],'\n'.join(x['content'] for x in sorted(chunks,key=lambda x:x.get('chunk_index',0))),len(chunks)
 wait=max(0,getattr(g,'work_deadline',time.monotonic()+24)-time.monotonic())
 if not _catalog_lock.acquire(timeout=wait):raise ValueError('知识库加载超时，请稍后重试。')
 try:
  # Cache the manifest and lazily fetch only matching bodies, under one expiry.
  with ThreadPoolExecutor(max_workers=5) as pool:
   def collect(fn,rows):
    tasks=[pool.submit(copy_context().run,fn,row) for row in rows]
    return [t.result() for t in tasks]
   if not _catalog or _catalog[0]!=key or _catalog[1]<=time.monotonic():
    pairs=[pair for group in collect(listing,kb_get('/knowledge-bases')) for pair in group]
    if not pairs:raise ValueError('未取得知识库文档。')
    _catalog=key,time.monotonic()+300,pairs,{}
   _,_,pairs,bodies=_catalog
   selected=[i for i,(_,doc) in enumerate(pairs) if select is None or select(doc['title'])]
   missing=[i for i in selected if i not in bodies]
   bodies.update(zip(missing,collect(fetch,[pairs[i] for i in missing])))
   return [bodies[i] for i in selected]
 finally:_catalog_lock.release()

def doc_state(name,title,body,today):
 if re.search('废止|历史',name+title) or re.search('状态[：:] *(废止|已废止|失效|已失效|草案)',body):return '归档'
 date=re.search(r'生效日期[：:]\s*(\d{4}-\d{2}-\d{2})',body)
 if date and date[1]>today.isoformat():return '尚未生效'
 end=re.search(r'(?:有效期至|失效日期)[：:]\s*(\d{4}-\d{2}-\d{2})',body)
 if end and end[1]<today.isoformat():return '归档'
 return '资料'

def documents(library,today,select):
 for name,title,body,_ in load_catalog(select):
  if library in name and select(title) and doc_state(name,title,body,today)=='资料':
   yield title,body

def match_items(q,items):
 numbers=re.findall(NUMBER,q.upper())
 if numbers:return [x for x in items if x['application_no'] in numbers]
 cities=[x for x in items if x.get('destination') and x['destination'] in q]
 if cities:return cities
 for word,code in [('出差','TRIP'),('报销','TRAVEL_EXPENSE'),('请假','LEAVE')]:
  if word in q:return [x for x in items if x['form_code']==code]
 return items

def describe(q,items,city=''):
 if city:items=[x for x in items if x.get("destination")==city]
 choices=match_items(q,items)
 if not choices:return '未在本人 OA 中找到匹配单据。'
 if '最新' in q or '最近一' in q:choices=sorted(choices,key=lambda x:x.get('submitted_at') or '',reverse=True)[:1]
 if len(choices)>1:return '找到多张单据，请选择一张。\n'+'\n'.join(x['application_no']+' '+str(x.get('title')) for x in choices)
 d=own_detail(choices[0])
 lines=[d['application_no']+' · '+str(d.get('title'))+' · '+d['status']]
 for k,label in [('destination','地点'),('start_date','开始'),('end_date','结束'),('purpose','事由'),('nights','住宿晚数'),('trip_no','关联出差单'),('leave_type','假别'),('reason','原因'),('visit_target','拜访对象'),('transport_mode','交通方式'),('contract_name','合同名称'),('counterparty','合同相对方'),('copies','份数'),('legal_review_no','法务审核编号'),('customer_name','客户名称'),('product','产品'),('activity_name','活动名称')]:
  if d['data'].get(k)!=None:lines.append(label+'　'+str(d['data'][k])[:120])
 if d.get('amount')!=None:lines.append(('预算' if d['form_code']=='TRIP' else '金额')+'　'+str(d['amount'])+' 元')
 if d.get('reimbursed') is None:d['reimbursed']=choices[0].get('reimbursed')
 if type(d.get('reimbursed'))==bool:lines.append('已报销' if d['reimbursed'] else '未报销')
 for node in d.get('approval_flow') or []:
  lines.append(' · '.join(str(node[k])[:100] for k in ('节点','审批人','状态','意见') if node.get(k)))
 return '\n'.join(lines)

def expense(q,state,oa,today,result,prepare=True,requested_city=''):
 result['expenseHandled']=True
 trace=result['trace']
 trace.append('查询本人出差及报销记录')
 items=oa['items']
 trips=[x for x in items if x['form_code']=='TRIP']
 linked={x.get('trip_no') for x in items if x['form_code']=='TRAVEL_EXPENSE' and x['status'] in ('已通过','审批中','待审批')}
 rule='费用报销管理办法'
 standard='差旅费用标准与出差申请规定'
 def relevant(t):
  return t in (rule,standard) or ('报销截止' in t and f'{today.year}年{today.month}月' in t.replace(' ',''))
 docs=dict(documents('财务',today,relevant))
 trace.append('检索财务与差旅库')
 limit=re.search(r'出差结束后\s*(\d+)\s*日内',docs.get(rule,''))
 if not limit:return '未能核实报销时限，已暂停匹配，未生成草稿。'
 days=int(limit[1])
 no=re.search(NUMBER,q.upper())
 city=requested_city or next((x['destination'] for x in trips if x.get('destination') and x['destination'] in q),None)
 wanted=no[0] if no else (None if city else state.get('no'))
 eligible=[]; reasons=[]
 for x in trips:
  n=x['application_no']
  if wanted and n!=wanted or city and city!=x.get('destination'):continue
  label=str(x.get('destination') or n)
  if x['status']!='已通过':reasons.append(label+'未通过审批');continue
  if x.get('reimbursed') is True or n in linked:reasons.append(label+'已有报销记录');continue
  d=own_detail(x)
  if '读取出差单详情' not in trace:trace.append('读取出差单详情')
  data=d['data']
  if x.get('reimbursed') is not False or d.get('reimbursed') not in (None,False) or not data.get('destination') or data['destination']!=x.get('destination'):
   return '出差详情或报销状态不完整，无法自动选单。'
  end=dt.date.fromisoformat(data['end_date'])
  deadline=end+dt.timedelta(days=days)
  if today>deadline:reasons.append(label+'已超期（截止 '+str(deadline)+'）')
  elif today<end:reasons.append(label+'行程尚未结束')
  else:eligible.append((n,data,deadline))
 if not eligible:return '没有匹配的可报销出差单。'+'；'.join(reasons)+'\n依据《'+rule+'》第二条、第三条。'
 kind=next((v for v in ('住宿','市内交通','城市间交通','机票','火车票','交通') if v in q),state.get('kind',''))
 amount=state.get('amount','')
 values=re.findall(r'(?<![\d.-])(\d{1,8}(?:\.\d{1,2})?)\s*(?:元|块|$)',q)
 if values:amount=values[0] if len(values)==1 and not re.search('预算|每晚|标准|上限',q) else ''
 if not re.fullmatch(r'\d{1,8}(?:\.\d{1,2})?',amount) or float(amount)<=0:amount=''
 if prepare:result['expense']={'amount':amount,'kind':kind}
 ordinal=re.search('第([一二三四五六七八九1-9])(?:张|个|次|单)',q)
 if ordinal and len(eligible)>1:
  i=int(ordinal[1]) if ordinal[1].isdigit() else '零一二三四五六七八九'.index(ordinal[1])
  if i<=len(eligible) and state.get('options')==','.join(x[0] for x in eligible):eligible=[eligible[i-1]]
 if len(eligible)>1:
  if prepare:result['expense']['options']=','.join(x[0] for x in eligible)[:100]
  return ('请选择本次报销的行程。' if prepare else '符合初筛的行程如下。')+'\n'+'\n'.join(f"{a} {b['destination']} {b['start_date']} 至 {b['end_date']}" for a,b,c in eligible)
 n,data,deadline=eligible[0]
 dest=data['destination']
 lines=[f"已匹配 {dest}（{data['start_date']} 至 {data['end_date']}） · {n}。",f"按《{rule}》第二条，出差结束后 {days} 日内提交，截止 {deadline}。"]
 for t,body in docs.items():
  if '报销截止' in t:
   line=next((v for v in body.splitlines() if '顺延' in v and '提交' in v and '日' in v and '前' in v),'')
   if line:lines.append('《'+t+'》'+line.split('。请')[-1])
 if kind=='住宿':
  evidence=next((l for l in docs[rule].splitlines() if l.startswith('| 住宿 |')),'')
  if evidence:lines.append('凭证请准备'+evidence.split('|')[2].strip()+'。')
  level=oa.get('level')
  if level in ('P6','P7'):
   text=docs.get(standard,'')
   tier=next((k for k in ('一线城市','二线城市') if any(k+'：' in l and dest in l for l in text.splitlines())),None)
   row=next((l for l in text.splitlines() if 'P6–P7：' in l),'')
   cap=tier and re.search(tier+r'每晚\s*(\d+)\s*元',row)
   if cap:lines.append(f'《{standard}》{level} 在{dest}每晚标准为 {cap[1]} 元。')
 if not prepare:return '\n'.join(lines+reasons)
 result['expense']['no']=n
 missing=[k for k,v in [('费用类型',kind),('发票实际总金额（元）',amount)] if not v]
 if missing:
  result['expense']['ask']='、'.join(missing)
  question='这次报销哪类费用，发票实际总金额是多少元？' if len(missing)==2 else ('请补充发票实际总金额（元）。' if kind else '这次报销哪类费用？')
  return lines[0]+'\n'+question
 else:
  result['draft']=dict(i=1,vals=[n,dest,amount,kind])
  trace.append('准备差旅报销模拟草稿')
 return '\n'.join(lines)
