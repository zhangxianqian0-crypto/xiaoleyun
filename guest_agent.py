"""Public course trial. Simulation values are untrusted and never grant privileges."""
from collections import deque
import secrets
_trial_hits=deque()
_trial_lock=threading.Lock()

def trial_enabled():
 return bool(secret and kb_course() and os.getenv('AIHUBMIX_API_KEY'))

def trial_status():
 if not session.get('trial_id'):session['trial_id']=secrets.token_hex(8)
 return dict(login=False,trial=True,sharedOA=False,ai=True,kb=True,kbCourse=True,trialNumber='SIM-'+session['trial_id'][:8].upper())

def simulated_employee(raw):
 raw=raw if isinstance(raw,dict) else {}
 def field(key,default):
  v=raw.get(key)
  return v.strip()[:32] if isinstance(v,str) and v.strip() else default
 def days(key,default):
  value=field(key,default)
  return value if re.fullmatch(r'\d{1,3}(?:\.\d{1,2})?',value) and float(value)<=366 else default
 level=field('level','P6').upper()
 return dict(number=trial_status()['trialNumber'],name=field('name','小云'),level=level if re.fullmatch('P[1-9]',level) else 'P6',
             department=field('department','销售部'),position=field('position','客户经理'),city=field('city','北京'),
             annual=days('annual','5'),comp=days('comp','1.5'))

def simulated_read(op):
 person=g.simulated
 if op=='identity':return jsonify(person)
 today=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
 end=today-dt.timedelta(days=3)
 start=end-dt.timedelta(days=2)
 no='TR-'+start.strftime('%Y%m%d')+'-'+str(int(session['trial_id'][:8],16)%900000+100000)
 record=dict(application_no=no,title='上海出差（样例）',status='已通过',form_code='TRIP',
             destination='上海',dates=f'{start} 至 {end}',submitted_at=str(start),reimbursed=False)
 g.sim_detail=dict(**record,data=dict(start_date=str(start),end_date=str(end),destination='上海',purpose='业务交流',nights=2),approval_flow=[])
 return jsonify(**person,items=[record])

def trial_limit():
 now=time.monotonic()
 client=request.headers.get('X-Vercel-Forwarded-For') or request.remote_addr
 with _trial_lock:
  while _trial_hits and now-_trial_hits[0][0]>60:_trial_hits.popleft()
  if len(_trial_hits)>=60 or sum(k==client for _,k in _trial_hits)>=12:return False
  _trial_hits.append((now,client))
  return True

def trial_chat(a):
 if not isinstance(a.get('q'),str) or not a['q'].strip() or len(a['q'])>1500 or (request.content_length or 0)>40000:
  return jsonify(error='内容过长，请精简后重试。'),400
 if not trial_limit():return jsonify(error='当前请求较多，请稍后再试。'),429
 history=a.get('history')
 if not isinstance(history,list):history=[]
 payload=dict(q=a['q'],history=[dict(q=str(t.get('q',''))[:400],a=str(t.get('a',''))[:120]) for t in history[-4:] if isinstance(t,dict)],
              draft=a.get('draft'),recent=a.get('recent'),expense=a.get('expense'))
 g.simulated=simulated_employee(a.get('profile'))
 result=run_web_agent(payload)
 result['trace']=[s.replace('核对 OA 身份','核对模拟员工身份') for s in result['trace']]
 if 'officeText' in result:
  result['officeText']=result['officeText'].replace('你的 OA 职级','你的访客职级').replace('本人 OA','访客账户')
 result['simulated']=True
 return jsonify(result)

def sharing_enabled():
 return False

def shared_oa(a):
 if not sharing_enabled():abort(403)
 no=a.get('number')
 if no is not None and (not isinstance(no,str) or not re.fullmatch(NUMBER,no)):abort(400)
 g.shared_course=True
 response=employee_read('oa')
 if isinstance(response,tuple):return response
 data=response.get_json()
 if no is not None:
  if no not in g.owned_numbers:abort(404)
  return jsonify(detail=describe(no,data['items']))
 fields=('application_no','title','status','submitted_at','amount')
 return jsonify(annual=data['annual'],comp=data['comp'],items=[{k:x.get(k) for k in fields} for x in data['items']])
