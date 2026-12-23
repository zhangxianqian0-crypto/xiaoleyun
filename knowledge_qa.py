"""Resolve model-selected questions against local evidence. Never put OA or KB text in model messages."""
import re
TRAVEL='差旅费用标准与出差申请规定'
EXPENSE='费用报销管理办法'
LEAVE='请假与调休管理办法'
SEAL='合同用印管理办法'
QUOTE='报价与折扣审批规定'
COUPON='优惠券发放管理规定'
HOTEL=r'住宿|酒店|宾馆|房费|住店'
LOCAL=r'打车|出租车|网约车|市内交通|地铁|公交'
LIMIT=r'上限|限额|最多|最高|标准|多少钱|多少元|能报多少|可报多少|能报销多少|能住|报多少|几块|几元|超标|每晚|每夜|一晚|封顶'
PROOF=r'凭证|材料|水单|要什么票|需要.*发票'
TOPIC=HOTEL+'|'+LOCAL+'|合同|用印|公章|优惠券|发券|折扣|报价|请假|事假|年休假|年假|发票|病假|调休|高铁|飞机|交通|报销|VPN|密码|考勤|加班|服务台|出差'
def continuation(q):
 return len(q)<36 and not re.search(TOPIC,q,re.I) and bool(re.search('呢|换成|改成|那如果|如果是|那去|那要|怎么算|为什么|几晚|住.*晚|超了|超标',q))
def prior_question(payload):
 chain=[]
 for last in reversed((payload.get('history') or [])[-5:]):
  if '检索课程知识库' not in str(last.get('a','')):break
  text=str(last.get('q',''))[:300]
  chain.insert(0,text)
  if not continuation(text):return ' '.join(chain)
 return ''

# Resolve explicit policy subjects before ranking generic "如何申请" headings.
POLICY_SUBJECTS=[
 (LEAVE,r'请假|事假|病假|年休假|年假|调休'),
 (COUPON,r'优惠券|发券'),(QUOTE,r'报价|折扣'),
 (SEAL,r'合同|用印|盖章|公章'),(EXPENSE,r'报销|发票'),
 (TRAVEL,r'出差|差旅|住宿|酒店|机票|高铁')]
def policy_subjects(q):
 return [title for title,pattern in POLICY_SUBJECTS if re.search(pattern,q)]

def process_question(q):
 return bool(re.search('怎么(?:操作|办|申请|走|请|提|填|发)|如何(?:操作|办|申请|请|提|填|发)|申请流程|办理流程|什么流程|申请步骤|怎样申请|怎么办理',q))

def leave_steps(q,docs):
 body=docs.get(LEAVE,'')
 steps=section(body,'如何申请|申请流程')
 if not steps:return '未查到现行请假申请流程，请向人力资源部确认。'
 kinds=list(dict.fromkeys(re.findall('事假|病假|年休假|调休',q.replace('年假','年休假'))))
 notes=[steps]
 for kind in kinds:
  clause=section(body,kind+'$')
  if clause:notes.append(clause)
 return cited('\n'.join(notes),LEAVE)

def ask_policy(q,previous):
 if process_question(q) and policy_subjects(q) and not re.search('审批进度|审批记录|我的单据',q):return True
 if previous and continuation(q):return True
 if re.search('高铁|机票|飞机|一等座|二等座|VPN|密码|服务台',q,re.I) and re.search('能坐|能乘|开通|怎么办|怎么|多少|能否|能不能|什么|可以|吗',q):return True
 if re.search('审批进度|审批记录|我的单据|哪张.*报销|还有.*出差单',q):return False
 if re.search(HOTEL+'|'+LOCAL,q) and re.search(LIMIT+'|'+PROOF+'|能报吗|可以报吗',q):return True
 if re.search('出差|报销|年假|调休|请假|病假|事假|合同|用印|公章|折扣|报价|优惠券|发券|发票|高铁|飞机',q):
  return bool(re.search('上限|下限|最多|至少|最低|提前|多久|过期|跨年|留到|结转|谁批|谁审批|几折|怎么走|有效期多长|能否.*章|能.*盖|盖什么|需要哪些|怎么申请|几天内|可以.*吗|能不能.*[？?]',q))
 return False

def section(text,pattern):
 for part in re.split(r'(?m)^#{2,4}\s+',text):
  heading,_,body=part.partition('\n')
  if re.search(pattern,heading):return body.strip()
 return ''

def cited(answer,title,part=''):
 return answer+'\n依据《'+title+'》'+part+'。'

def tiers(body):
 return {tier:re.findall('[一-龥]{2,}',line.split('：',1)[1].split('包括')[-1])
         for tier in ('一线城市','二线城市') for line in body.splitlines() if line.startswith('- '+tier+'：')}

def hotel_answer(q,previous,city,docs,oa,trace):
 body=docs.get(TRAVEL,'')
 cities=tiers(body)
 table=section(body,'住宿标准')
 explicit=re.search(r'P\d{1,2}',q.upper())
 level=explicit[0] if explicit else oa('identity').get('level')
 if not re.fullmatch('P[1-9]',level or ''):
  return '当前住宿标准表仅覆盖 P1 至 P9，无法确认适用额度。' if level else 'OA 未返回职级，暂时无法核实你的住宿标准。'
 col=2+(int(level[1:])>=6)+(int(level[1:])>=8)
 limits={}
 for line in table.splitlines():
  cells=[x.strip() for x in line.split('|')]
  if len(cells)>col and cells[1] in ('一线城市','二线城市','其他城市') and cells[col].isdigit():limits[cells[1]]=int(cells[col])
 if len(limits)!=3 or len(cities)!=2:return '未能核实现行住宿标准表，暂不提供估算金额。'
 trace.append('核对城市分级和职级标准')
 def places(text):
  return sorted([(c,t) for t,cs in cities.items() for c in cs if c in text],key=lambda x:text.index(x[0]))
 targets=places(q)
 if not targets and city and city in q and not re.search('一线|二线|其他|城市|哪里|全国',city):
  return cited(f'未能从分级表确认{city}所属类别。{level} 每人每晚的标准为'+'、'.join(f'{t} {v} 元' for t,v in limits.items())+'。',TRAVEL,'第三、四条')
 if not targets and previous and continuation(q):targets=places(previous)[-1:]
 if not targets:
  targets=[('',t) for t in limits if t in q] or [('',t) for t in limits]
 lead='按'+('指定职级' if explicit else '你的 OA 职级')+' '+level+'，'
 answer=lead+'；'.join(f'{c}（{t}）每人每晚 {limits[t]} 元' if c else f'{t}每人每晚 {limits[t]} 元' for c,t in targets)+'。'
 if len(targets)!=1 and re.search('超标|超过|超出|超了',q) and '超标审批' in docs.get(EXPENSE,''):
  return cited('超标须在出差前获批，否则超出部分不予报销。',EXPENSE,'第六条')
 if len(targets)==1:
  cap=limits[targets[0][1]]
  nights=re.search(r'([一二两三四五六七八九十]|\d{1,3})\s*晚',q)
  if nights:
   n=int(nights[1]) if nights[1].isdigit() else '零一二三四五六七八九十'.index(nights[1].replace('两','二'))
   if n>1:answer+=f'住 {n} 晚，单人标准合计 {n*cap} 元。'
  if re.search(r'超标|超过|超出|超了|\d+\s*元',q) and '超标审批' in docs.get(EXPENSE,''):
   answer+='超标须在出差前获批，否则超出部分不予报销。\n依据《费用报销管理办法》第六条。'
 return cited(answer,TRAVEL,'第三、四条')

def evidence_answer(q,docs,library,keywords):
 # Keep clauses together, prefer the specific policy to examples or general guides.
 terms=set(re.findall(r'(?=([一-龥]{2}))',q))-set('请问 帮我 查询 查看 制度 知识 识库 什么 我的 公司 一下 多少 需要 如何 怎么 可以 是否 哪些'.split())
 terms.update(re.findall(r'[A-Za-z]{2,}',q.upper()))
 extra=[x for x in keywords if isinstance(x,str) and 2<=len(x)<=12][:4] if isinstance(keywords,list) else []
 subjects=policy_subjects(q)
 if not subjects and process_question(q) and not re.search(TOPIC,q,re.I):
  return '请说明要办理哪类业务，例如请假、差旅报销或合同用印。'
 if subjects:
  docs={title:body for title,body in docs.items() if title in subjects}
  terms.update(re.findall('事假|病假|调休|年休假',q.replace('年假','年休假')))
 hits=[]
 for title,content in docs.items():
  for part in re.split(r'(?m)^#{2,4}\s+',content):
   head,_,body=part.partition('\n')
   if head.startswith('#') or not body.strip():head,body='',part
   lines=[l.strip(' -\t') for l in body.splitlines() if l.strip() and not l.startswith(('#','>','示例','|---'))]
   for line in lines:
    score=sum(5*(t in head)+3*(t in line)+2*(t in title) for t in terms)
    if not any(t in line+head for t in terms):continue
    if any(t in line for t in terms if t.isascii()):score+=4
    score+=sum(3 for t in extra if t in head+line)
    if title in RULES:score+=3
    if process_question(q) and '如何申请' in head:score+=8
    if re.search('谁批|审批',q) and '审批' in head:score+=10
    if score>=5:hits.append((score,title,head,line,lines))
 if not hits:return '现行知识库中没有找到足以回答这个问题的条款。'
 _,title,head,line,lines=max(hits,key=lambda x:x[0])
 if '审批' in head and len(lines)<=5 and re.search('谁|审批',q):line='\n'.join(lines)
 return cited(line.lstrip('答：'),title,head.split('　')[0] if head.startswith('第') else '')

def answer_policy(q,today,args,previous,oa,trace):
 subject=previous+' '+q if previous and continuation(q) else q
 subjects=policy_subjects(subject)
 titles=None
 if len(subjects)==1 and process_question(subject):
  titles=set(subjects)
 elif re.search(HOTEL,subject) and re.search(LIMIT,subject) and set(subjects)<={TRAVEL,EXPENSE}:
  titles={TRAVEL}
  if re.search(PROOF+'|'+LOCAL,subject):titles.add(EXPENSE)
 docs=dict(documents('',today,lambda title:titles is None or title in titles))
 trace.append('检索课程知识库')
 if not docs:return '未查到现行制度，无法确认。'
 if policy_subjects(subject)==[LEAVE] and process_question(subject):
  return leave_steps(subject,docs)
 answers=[]
 if re.search(PROOF,subject) and re.search('报销|'+HOTEL+'|'+LOCAL,subject):
  proof=section(docs.get(EXPENSE,''),'费用明细与凭证')
  rows=[]
  for line in proof.splitlines():
   cells=[x.strip() for x in line.split('|')]
   if len(cells)<5 or cells[1] not in ('住宿','城市间交通','市内交通'):continue
   if re.search(HOTEL,subject) and cells[1]!='住宿':continue
   if re.search(LOCAL,subject) and cells[1]!='市内交通':continue
   rows.append(cells[1]+'需提供'+cells[2].replace(' + ','和')+'。')
  if rows:answers.append(cited(''.join(rows),EXPENSE,'第四条'))
 if re.search(HOTEL,subject) and (re.search(LIMIT,subject) or args.get('intent')=='住宿限额' or re.search('多少|能报吗',subject)) and (not answers or re.search('最多|上限|限额|标准',q)):
  city=args.get('city','')
  answers.append(hotel_answer(q,previous,city if isinstance(city,str) else '',docs,oa,trace))
 if re.search(LOCAL,subject) and not re.search(PROOF,subject):
  part=section(docs.get(EXPENSE,''),'市内交通')
  if part:answers.append(cited(part.splitlines()[0],EXPENSE,'第七条'))
 if re.search('年假|年休假|调休',subject) and re.search('余额|还剩|还有|能休|能请|够不够',subject):
  kind='调休' if '调休' in subject else '年假'
  balance=oa('identity').get('comp' if kind=='调休' else 'annual')
  answers.append('你的'+kind+('余额为 '+str(balance)+' 天。' if balance is not None else '余额暂时未能从 OA 核实。'))
 if re.search('年假|年休假',subject) and re.search('跨年|结转|留到|次年|明年',subject):
  clause=next((l for t,b in docs.items() if '员工手册' in t for l in b.splitlines() if '年休假' in l and '次年' in l),'')
  if clause:answers.append(cited(clause.split('。')[0]+'。','员工手册（2025版）','第 2.2 条'))
 if re.search('年假|年休假|事假',subject) and '提前' in subject:
  line=next((l for l in section(docs.get(LEAVE,''),'事假' if '事假' in subject else '年休假').splitlines() if '提前' in l),'')
  if line:answers.append(cited(re.sub(r'^\d+\.\s*','',line),LEAVE))
 if re.search('合同|协议',subject) and re.search('盖|公章|什么章|印章类型',subject):
  line=next((l for l in section(docs.get(SEAL,''),'印章类型').splitlines() if '合同专用章' in l),'')
  if line:answers.append(cited(line.strip('- '),SEAL,'第三条'))
 if re.search('折扣|报价|几折',subject) and re.search('最低|下限|几折|低于|能.*折',subject):
  part=section(docs.get(QUOTE,''),'折扣底线')
  if part:answers.append(cited(part.split('。')[0]+'。',QUOTE,'第二条'))
 if re.search('优惠券|发券',subject) and re.search('面额|有效期|最多|上限',subject):
  rows=[re.sub(r'^\d+\.\s*','',l) for l in section(docs.get(COUPON,''),'发放规则').splitlines() if '不得超过' in l and ('有效期' not in subject or '有效期' in l or '面额' in subject)]
  if rows:answers.append(cited(''.join(rows),COUPON,'第二条'))
 if re.search('高铁|火车|动车|一等座|二等座|飞机|经济舱',subject) and not answers:
  clause=section(docs.get(TRAVEL,''),'交通工具标准').split('。')[0]
  level=oa('identity').get('level') or ''
  if clause and re.fullmatch('P[1-9]',level):
   if re.search('飞机|经济舱',q) and '经济舱' in clause:answers.append(cited('按你的职级 '+level+'，乘飞机适用经济舱。',TRAVEL,'第五条'))
   elif 'P8–P9 可乘一等座' in clause and '二等座' in clause:
    answers.append(cited('按你的职级 '+level+('，可以乘坐高铁一等座。' if level in ('P8','P9') else '，高铁适用二等座，不适用一等座。'),TRAVEL,'第五条'))
 if not answers and re.search('审批|谁批|谁审',subject):
  rate=re.search(r'(\d+(?:\.\d+)?)\s*折',subject)
  if rate and re.search('报价|折扣',subject):
   for line in section(docs.get(QUOTE,''),'分档审批').splitlines():
    numbers=re.findall(r'([\d.]+)\s*折',line)
    if numbers and float(numbers[0])<=float(rate[1])<=10 and '：' in line:
     answers.append(cited(rate[1]+' 折的审批路径为'+line.split('：')[-1],QUOTE,'第三条'))
     break
 if not answers:answers.append(evidence_answer(subject,docs,args.get('library'),args.get('keywords')))
 return '\n'.join(answers)
