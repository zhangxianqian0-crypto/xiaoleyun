"""Server-side context, history matching and progressive questions for course applications."""
PROMPTS={
 '出差地点':'这次去哪里','出发日期':'哪天出发','返回日期':'计划出差几天','出差事由':'这次出差主要做什么','拜访对象':'要拜访哪位客户或哪个单位','交通方式':'打算怎么去','往返交通费':'这条路线没有可用参考价，往返交通费预计多少元',
 '假别':'想请哪种假','开始日期':'从哪天开始','结束日期':'计划请几天','事由':'请假事由怎么写',
 '合同名称':'合同叫什么名字','合同相对方':'和哪家公司签约','合同金额':'合同金额是多少元','份数':'需要盖几份',
 '客户名称':'这次给哪位客户报价','产品':'报价的产品是什么','标准价':'标准价是多少元','申请折扣':'希望申请几折','申请理由':'这次申请折扣的理由是什么',
 '活动名称':'这次活动叫什么','发放对象':'发给哪些用户','单张面额':'每张券面额多少元','发放数量':'计划发多少张','使用门槛':'使用门槛怎么设','有效期天数':'有效期是多少天'}
ORDER=[[0,1,2,3,4,5,6],[],[0,1,2,3],[4,0,1,2,5],[0,1,2,3,5],[0,5,2,1,3,4]]
ALIASES={'出差地点':'destination','拜访对象':'visit_target','出差事由':'purpose','交通方式':'transport_mode','假别':'leave_type','合同名称':'contract_name','合同相对方':'counterparty','合同金额':'contract_amount','法务审核编号':'legal_review_no','客户名称':'customer_name','产品':'product','活动名称':'activity_name','发放对象':'target_users','使用门槛':'threshold'}
CODES=[('TRIP',),(),('LEAVE',),('SEAL','CONTRACT_SEAL','CONTRACT_STAMP'),('DISCOUNT','QUOTE_DISCOUNT','PRICE_DISCOUNT'),('COUPON','COUPON_ISSUE')]
def history_values(d,q,oa,result):
 i=d['i'];v=d['vals'];fields=list(FORM_FIELDS.values())[i]
 matching=[x for x in oa['items'] if x.get('form_code') in CODES[i] or list(FORM_FIELDS)[i] in (x.get('title') or '')]
 matching.sort(key=lambda x:x.get('submitted_at') or '',reverse=True)
 records=[]
 for x in (d.get('recent') or [])[:10]:
  if isinstance(x,dict) and x.get('i')==i and isinstance(x.get('values'),dict):
   records.append(('本机模拟单据',x['values']))
 numbered=re.findall(NUMBER,q.upper())
 if numbered:
  matching=[x for x in matching if x['application_no'] in numbered]
  records=[]
  if not matching:raise ValueError('未找到这张本人同类单据，请核对单号。')
 explicit=bool(numbered or re.search('沿用|照上次|按上次|跟上次一样|和上次一样|同上次',q))
 if i==0 and v[0]:
  matching=[x for x in matching if not x.get('destination') or x['destination'].rstrip('市')==v[0].rstrip('市')]
 if matching:
  for x in matching[:1 if explicit or i in (0,2) else 5]:
   data=own_detail(x)['data']
   facts={key:data.get(alias,data.get(key)) for key,alias in ALIASES.items()}
   if i==3 and not facts['合同金额']:facts['合同金额']=data.get('amount')
   if i==3:facts['份数']=data.get('copies') or data.get('份数')
   records.append((x['application_no'],facts))
  result['trace'].append('读取同类单据详情')
 if records and records[0][0]=='本机模拟单据':result['trace'].append('核对本机模拟历史')
 keys={0:['出差地点','拜访对象','交通方式','出差事由'],2:['假别'],3:['合同名称','合同相对方','合同金额','法务审核编号'],4:['客户名称','产品'],5:['活动名称','发放对象','使用门槛']}[i]
 def compatible(f):
  return all(not v[fields.index(k)] or not f.get(k) or str(f[k]).strip()==v[fields.index(k)] for k in keys if k in ('出差地点','客户名称','合同名称','法务审核编号','活动名称'))
 records=[(ref,f) for ref,f in records if compatible(f)]
 if not explicit and records and not v[0] and not d.get('continuing') and i in (0,2,4,5):
  last=records[0][1].get(fields[0])
  if isinstance(last,str) and last and len(last)<=40:
   return f'上次的{fields[0]}是{last}，可以回复“沿用上次”。'
 if not explicit:
  # A previous trip, absence, price or customer choice is not automatically a new request.
  if i==0:
   if not v[0] or not v[4]:return ''
   records=[(ref,f) for ref,f in records if f.get('拜访对象')==v[4]]
   keys=['交通方式']
  elif i==2:return ''
  elif i==3:
   records=[(ref,f) for ref,f in records if (v[4] and f.get('法务审核编号')==v[4]) or (v[0] and f.get('合同名称')==v[0])]
  elif i in (4,5):
   if not v[0]:return ''
   records=[(ref,f) for ref,f in records if f.get(fields[0])==v[0]]
 if not records:return '没有找到可沿用的同类单据。' if explicit else ''
 if explicit:
  records=records[:1]
  if i==3:keys.append('份数')
 copied=[]
 for k in keys:
  j=fields.index(k)
  if v[j]:continue
  options={str(f[k]).strip() for _,f in records if isinstance(f.get(k),(str,int,float)) and f[k]}
  if len(options)!=1:continue
  value=options.pop()
  if len(value)>100 or not value:continue
  if k=='合同金额' and not re.fullmatch(r'\d{1,8}(?:\.\d{1,2})?',value):continue
  if k=='份数' and not re.fullmatch('[1-9][0-9]{0,7}',value):continue
  if k=='假别' and value not in LEAVE_TYPES:continue
  v[j]=value;copied.append(k+'为'+value)
 if copied:return '参考历史单据，已预填'+'、'.join(copied)+'。有变化可以直接修改。'
 return ''

def next_question(d,fields,errors,notes,reference,result):
 i=d['i'];v=d['vals']
 open_fields=[fields[j] for j in ORDER[i] if not v[j]]
 if i==0 and not all((v[0],v[5],v[1],v[2])):open_fields=[x for x in open_fields if x!='往返交通费']
 if i in (0,2) and not v[1]:open_fields=[x for x in open_fields if x!=fields[2]]
 ask=open_fields[:2]
 if errors:
  reply=errors[0]
  ask=['法务审核编号'] if i==3 and not v[4] else []
 elif ask:
  reply='，'.join(PROMPTS[k] for k in ask)+'？'
 else:reply='现有资料不足以核实预算，暂不生成草稿。'
 summary=[]
 if reference:summary.append(reference)
 if i==3 and not d.get('continuing'):summary.append('已选用合同专用章。')
 if i==0 and v[0] and v[1] and v[2] and not errors and not reference and not d.get('had_dates'):
  summary.append(f'已记下去{v[0]}的行程，{v[1]} 至 {v[2]}。')
 if i==2 and not errors and not d.get('had_leave'):summary.extend(n for n in notes if '余额' in n)
 result['pending']=dict(i=i,vals=v,ask=ask)
 result['officeText']='\n'.join(summary+[reply])
