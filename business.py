"""Course workflows. Only user facts, verified own records and current rules are eligible."""
from decimal import Decimal, ROUND_HALF_UP
DERIVED={'折后金额','发放总额','预算金额','住宿费预算','市内交通费预算'}
NUMERIC=DERIVED|{'合同金额','份数','标准价','申请折扣','发放数量','单张面额','有效期天数','往返交通费'}
RULES=['差旅费用标准与出差申请规定','费用报销管理办法','请假与调休管理办法','合同用印管理办法','报价与折扣审批规定','优惠券发放管理规定']
def money(n):return str(Decimal(n).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))

def business(d,q,oa,today,result):
 i=d['i'];v=d['vals'];fields=list(FORM_FIELDS.values())[i]
 rule=RULES[i]
 body=dict(documents('',today,lambda t:t==rule)).get(rule)
 if not body:raise ValueError('未取得现行《'+rule+'》，已暂停办理。')
 trace=result['trace']
 trace.extend(['查询本人单据','查阅《'+rule+'》'])
 notes=[];errors=[]
 def threshold(pattern):
  m=re.search(pattern,body.replace(',',''))
  if not m:raise ValueError('《'+rule+'》条款已变化，请先核对最新制度。')
  return Decimal(m[1])
 def assign(k,value):v[fields.index(k)]=str(value)
 for k,value in zip(fields,v):
  if k in DERIVED:assign(k,'')
  elif value and k in NUMERIC:
   if not re.fullmatch(r'\d{1,8}(?:\.\d{1,2})?',value) or Decimal(value)<=0 or (k in ('份数','有效期天数','发放数量') and not value.isdigit()):
    assign(k,'')
 related=[x for x in oa['items'] if x.get('form_code') in CODES[i]]
 reference=history_values(d,q,oa,result)
 if reference:notes.insert(0,reference)
 if i==0 and d.get('reprice'):v[6]=''
 if i==3:
  if '合同专用章' not in body:raise ValueError('未能确认印章类型。')
  v[3]='合同专用章'
  notes.append('合同须使用合同专用章，已自动填写。')
  number=re.search(r'\bLGL-[A-Z0-9-]+',q.upper(),re.ASCII)
  if number:v[4]=number[0]
  if not re.fullmatch(r'LGL-[A-Z0-9]+(?:-[A-Z0-9]+)*',v[4]):v[4]=''
  if not v[4]:
   if not related:notes.append('本人 OA 申请中未找到合同用印记录。')
   errors.append('请先提供这份合同的法务审核编号（LGL- 开头）。尚未通过法务审核的合同不能用印。')
  if v[2]:notes.append('审批经过部门负责人、法务部负责人'+('、分管副总裁。' if Decimal(v[2])>=threshold(r'合同金额\s*(\d+)\s*元及以上') else '。'))
 elif i==4:
  discount=re.search(r'(\d+(?:\.\d+)?)\s*([折%％])',q)
  if discount:v[3]=str(Decimal(discount[1])/(1 if discount[2]=='折' else 10))
  if v[3]:
   rate=Decimal(v[3])
   floor=threshold(r'不得低于\s*([\d.]+)\s*折')
   manager=threshold(r'([\d.]+)\s*折及以上')
   director=threshold(r'([\d.]+)\s*折（含）至[^\n]*销售总监。')
   if not floor<=rate<=10:errors.append(f'折扣须在 {floor} 至 10 折之间，请调整报价。')
   else:
    if v[2]:v[4]=money(Decimal(v[2])*rate/10)
    notes.append('审批路径为直属主管'+(' → 销售总监' if rate<manager else '')+(' → 分管副总裁' if rate<director else '')+'。')
 elif i==5:
  if oa.get('department') not in ('运营部','市场部'):notes.append('制度适用于运营部和市场部，当前部门不在列。测算结果仅供参考，请联系相关部门核实。')
  cap=threshold(r'面额不得超过\s*(\d+)')
  duration=threshold(r'有效期不得超过\s*(\d+)')
  if v[2] and Decimal(v[2])>cap:errors.append(f'单张面额不能超过 {cap} 元。')
  if v[4] and int(v[4])>duration:errors.append(f'有效期不能超过 {duration} 天。')
  if v[1] and v[2]:
   v[6]=money(int(v[1])*Decimal(v[2]))
   notes.append('发放总额 '+v[6]+' 元，直属主管审批'+('后还需运营总监审批。' if Decimal(v[6])>threshold(r'发放总额超过\s*(\d+)') else '。'))
 elif i in (0,2):
  if v[1] and v[2]:
   start,end=map(dt.date.fromisoformat,v[1:3])
   days=(end-start).days+1
   if days<1:raise ValueError('请核对起止日期。')
   notes.append(f'{start} 至 {end}，共 {days} 个自然日。')
   trace.append('核算日期')
   if any(x.get('status') in ('已通过','审批中') and x.get('dates')==f'{start} 至 {end}' and (i==2 or v[0]==x.get('destination')) for x in related):
    errors.append('本人 OA 已有同一行程或请假记录，请先核对，避免重复申请。')
   if i==2:
    if start<today:errors.append('开始日期已过，请调整。')
    balance={'年假':oa.get('annual'),'调休':oa.get('comp')}.get(v[0])
    if v[0] in ('年假','调休'):
     if balance is None:errors.append('OA 未返回可核实的余额。')
     elif days>Decimal(balance):errors.append('按自然日计算超过当前余额，请核对日期。')
    if v[0]=='病假' and days>=2:notes.append('须提供二级及以上医院的病假证明。')
   else:
    if start<=today:errors.append('出差须至少提前一天申请。')
    dest=v[0].removesuffix('市')
    origin=(oa.get('city') or '').removesuffix('市')
    tier=next((k for k in ('一线城市','二线城市') if dest and any(k+'：' in l and dest in l for l in body.splitlines())),'其他城市')
    level=oa.get('level') or ''
    if re.fullmatch('P[1-9]',level) and dest:
     row=next((l for l in body.splitlines() if l.startswith('| '+tier+' |')),'')
     if row:
      cap=int(row.split('|')[2+(level>'P5')+(level>'P7')])
      v[7]=str(cap*(days-1))
    v[8]=str(days*threshold(r'市内交通费每人每日上限\s*(\d+)'))
    if origin and dest and v[5] and not v[6]:
     route=next((l for l in body.splitlines() if l.startswith((f'| {origin}-{dest} |',f'| {dest}-{origin} |'))),'')
     if route and re.search('飞机|航班|高铁|动车',v[5]):
      v[6]=str(2*int(route.split('|')[3 if re.search('飞机|航班',v[5]) else 2]))
      notes.append(f'按常驻地{origin}往返{dest}参考价估算交通费。')
    if all(v[6:9]):
     v[9]=money(sum(Decimal(x) for x in v[6:9]))
     notes.append(f'按 {days-1} 晚估算，总预算 {v[9]} 元。')
  if i==2:
   if v[0] in ('年假','调休'):
    bal=oa.get('annual' if v[0]=='年假' else 'comp')
    if bal is not None:notes.append('本人'+v[0]+'余额 '+str(bal)+' 天。')
   if v[0]=='年假':notes.append('年假应至少提前 3 个工作日申请。')
   elif v[0]=='事假':notes.append('事假应至少提前 1 个工作日申请。')
 if errors or not all(v):
  return next_question(d,fields,errors,notes,reference,result)
 result['draft']=dict(i=i,vals=v,labels=fields)
 trace.append('准备'+list(FORM_FIELDS)[i]+'模拟草稿')
 result['officeText']='\n'.join(notes)
