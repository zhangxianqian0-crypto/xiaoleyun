// OA data stays in memory; only explicitly simulated profiles persist.
let employee=null,identityIssue='',identitySeq=0
const privateAnswers=new Map()
function demoEmployee(){
 const x=read('demoEmployee')
 const profile=x&&typeof x.name==='string'&&x.name?x:null
 if(session.trial&&!session.login)return {name:'小云',department:'销售部',position:'客户经理',city:'北京',level:'P6',annual:'5',comp:'1.5',...profile,number:session.trialNumber}
 return profile
}
function showAccount(){
 const user=session.login?(employee||session.configured):demoEmployee()
 $('#userState').textContent=user?.name||(session.login?'员工':'员工工作台')
 const line=user?[user.department,user.level].filter(Boolean).join(' · '):''
 $('#identitySource').textContent=session.login?(line||((user?.number||'本人')+(employee?' · 已核验':identityIssue?' · OA 未连接':' · 待核验'))):(user?[user.department,user.level].filter(Boolean).join(' · '):'员工工作台')
 if($('#nameGreeting'))$('#nameGreeting').textContent=user?'，'+user.name:''
}
function clearEmployee(){
 workSessions.clear();libraryItems=[];remote=[];activeChat=''
 ++identitySeq;employee=null;identityIssue='';privateAnswers.clear()
 document.querySelectorAll('[data-private-answer]').forEach(x=>x.textContent='身份已切换，请重新查询。')
 if($('#oaIdentity'))dlg.close()
 showAccount()
}
async function refreshEmployee(){
 const seq=++identitySeq
 employee=null;identityIssue=''
 if(!session.login){showAccount();return}
 if(!session.oa)identityIssue='管理员尚未配置 OA，暂时无法读取员工身份。'
 else if(!session.oaSecure&&!session.oaCourse)identityIssue='OA 地址尚未启用 HTTPS，暂时无法安全读取身份和假期余额。'
 else{
  showAccount()
  try{
   const data=await service('identity')
   if(seq!==identitySeq||!session.login)return
   employee=data
  }catch(e){
   if(seq!==identitySeq)return
   identityIssue=/不一致|OA/.test(e.message)?e.message:'暂时无法核实 OA 身份，请检查连接器后重试。'
  }
 }
 showAccount()
}
function identityBox(){
 if(session.login){
  const x=employee
  const rows=x?[['姓名',x.name],['工号',x.number],['部门',x.department],['岗位',x.position],['职级',x.level],['常驻城市',x.city],['年假余额',days(x.annual)],['调休余额',days(x.comp)]].map(([k,v])=>'<p>'+k+'　<b>'+esc(v||'未提供')+'</b></p>').join(''):(session.configured?'<p>已配置　<b>'+esc(session.configured.name)+' · '+esc(session.configured.number)+'</b>　待 OA 核验</p>':'')+'<p>'+esc(identityIssue||'正在核对身份…')+'</p>'
  popup('OA 员工身份','<div id="oaIdentity"><small>'+(session.oaCourse?'OA 只读 · HTTP 明文传输':'OA 账号 · 只读')+'</small>'+rows+'<button id="syncIdentity">重新读取</button></div>')
  $('#syncIdentity').onclick=async()=>{await refreshEmployee();if($('#oaIdentity')&&dlg.open&&session.login)identityBox()}
  return
 }
 const x={level:'P6',...demoEmployee()}
 const fields=[['name','姓名','小云'],['department','部门','销售部'],['position','岗位','客户经理'],['city','常驻城市','北京'],['annual','年假余额（天）','5'],['comp','调休余额（天）','1.5'],['level','职级（P1 至 P9）','P6']]
 popup('员工资料','<p class="muted">访客资料仅保存在本机。请勿填写真实个人信息，保存申请不会扣减假期余额。</p><form id="demoIdentity"><div class="draftFields">'+fields.map(([k,title,hint],j)=>'<label>'+title+'<input name="'+k+'" value="'+esc(x[k]??'')+'" placeholder="如 '+hint+'" '+(j===6?'pattern="[Pp][1-9]" maxlength="2" required':j>=4?'type="number" min="0" max="366" step="0.01"':'maxlength="32"')+(j===0?' required':'')+'></label>').join('')+'</div><div class="draftActions">'+(x.name?'<button type="button" id="clearIdentity">清除身份</button>':'')+'<button class="primary">保存访客资料</button></div></form>')
 const done=()=>{liveHistory=[];showAccount();dlg.close();if(online&&sectionId===0)chat();toast('员工资料已更新')}
 $('#demoIdentity').onsubmit=e=>{
  e.preventDefault();if(session.login)return
  const data=Object.fromEntries([...new FormData(e.target)].map(([k,v])=>[k,v.trim()]))
  if(!data.name)return toast('请填写姓名')
  put('demoEmployee',data);done()
 }
 if($('#clearIdentity'))$('#clearIdentity').onclick=()=>{localStorage.removeItem('yf3-demoEmployee');done()}
}
function days(v){return v==null||v===''?'未提供':v+' 天'}
function identityIntent(q,previous){
 if(previous?.balance&&/^(那)?(年假|调休)(呢|怎么样)?[？?]?$/.test(q))return q.includes("年假")?"annual":"comp"
 if(/我是谁|我的?(员工)?身份|我的?工号|工号是什么|我叫什么|我的?(部门|岗位|职级|常驻城市)|我在哪个部门/.test(q))return 'self'
 if(/年假|调休|假期|休假/.test(q)&&/还[有剩能可]|剩余|余额|余量|剩下|剩几|剩多少|可用|能休几|可休几|有几天|有多少天|还有多少|年假多少天|年假几天|几天的年假|够不够|查一下年假|查询年假|查年假/.test(q))
  return /年假/.test(q)&&!/调休/.test(q)?'annual':/调休/.test(q)&&!/年假/.test(q)?'comp':'both'
 return ''
}
async function identityAnswer(kind,q){
 await sessionReady
 const real=session.login
 if(real)await refreshEmployee()
 if(real&&!session.login)return {a:'登录已失效，请重新登录后核实身份。'}
 if(!real&&/真实|OA/i.test(q))return {a:'请先登录并连接 OA，才能核实真实身份与余额。'}
 const x=real?employee:demoEmployee()
 if(real&&!x&&kind==='self'&&session.configured){
  const key=crypto.randomUUID()
  privateAnswers.set(key,'工作台已配置 '+session.configured.name+'（'+session.configured.number+'），待 OA 核验。\n'+identityIssue)
  return {a:'请登录后重新核对身份。',privateKey:key}
 }
 if(!x)return real?{a:identityIssue||'无法核实 OA 身份，请重试。'}:{a:'当前为访客，尚未填写个人资料。可以在这里填写姓名和假期余额，再重新查询。',setup:true}
 const prefix=real?(session.oaCourse?'OA':'OA 账号'):'访客资料'
 let a=prefix+' · '+x.name+(x.number?'（'+x.number+'）':'')+'\n'
 if(kind==='self')a+=[x.department,x.position,x.level,x.city].filter(Boolean).join(' · ')||'未提供其他员工资料。'
 else{
  if(kind!=='comp')a+='年假余额　'+days(x.annual)
  if(kind==='both')a+='\n'
  if(kind!=='annual')a+='调休余额　'+days(x.comp)
  if(!real)a+='\n以上为手动设置的余额。'
 }
 if(!real)return {a,setup:true}
 const key=crypto.randomUUID()
 privateAnswers.set(key,a)
 return {a:'OA 身份信息仅在登录期间显示，请重新查询。',privateKey:key}
}

function wantsRecords(q){
 if(/模拟|演示|本地|本浏览器/.test(q))return false
 return /审批记录|审批历史|审批进度|审批情况|审批状态|审批中|审批通过|待审批|已通过|已驳回|已撤回|我的单据|我的申请|查.*(单据|申请记录|进度|状态|审批)|单据.*(进度|记录|状态)|真实.*(审批|单据)|[a-z]{2}-\d{8}-\d{3,}/i.test(q)
}
async function recordAnswer(q,kind){
 await sessionReady
 if(!session.login&&kind)return identityAnswer(kind,q)
 if(!session.login)return /真实|OA/i.test(q)?{a:'请先登录工作台，再查询本人 OA 审批记录。'}:queryForms(q,inferType(q),false)
 if(!(session.oaSecure||session.oaCourse)||!session.oa)return {a:'目前无法安全连接 OA，未取得本人审批记录。请在连接器中核对 HTTPS 地址。'}
 const account=session
 try{
  const {items,annual,comp}=await service('oa')
  if(session!==account||!session.login)return {a:'登录状态已变化，请重新查询。'}
  const parts=[]
  if(kind==='annual'||kind==='both')parts.push('年假余额　'+days(annual))
  if(kind==='comp'||kind==='both')parts.push('调休余额　'+days(comp))
  parts.push(formatRecords(kind?q.replace(/年假|调休/g,''):q,items))
  const result=parts.join('\n')
  const key=crypto.randomUUID()
  privateAnswers.set(key,result)
  return {privateKey:key,a:'审批信息仅在本次登录期间显示，请重新查询。'}
 }catch(e){return {a:'未取得本人审批记录。'+e.message}}
}
function formatRecords(q,items){
 const id=q.match(/[a-z]{2}-\d{8}-\d{3,}/i)?.[0].toUpperCase()
 const status=/审批中|待审批/.test(q)?'审批中':/审批通过|已通过/.test(q)?'已通过':q.match(/已驳回|已撤回/)?.[0]
 const type=inferType(q)
 const matches=[/出差|TRIP/,/报销|EXPENSE/,/请假|年假|调休|LEAVE/,/用印|盖章|SEAL/,/折扣|报价|DISCOUNT/,/优惠券|COUPON/]
 let rows=items.filter(m=>(!id||m.application_no===id)&&(!status||m.status===status)&&(id||type<0||matches[type].test((m.title||'')+' '+(m.form_code||''))))
 const month=new Date().toLocaleDateString('sv-SE',{timeZone:'Asia/Shanghai'}).slice(0,7)
 if(/本月|这个月/.test(q)){
  if(rows.some(m=>!/^\d{4}-\d\d/.test(m.submitted_at)))return 'OA 缺少提交日期，暂时无法按月核对。'
  rows=rows.filter(m=>m.submitted_at.startsWith(month))
 }else if(/上月|上个月|季度|去年|今年|昨天|今天|\d+月/.test(q))return '当前支持查询本月或全部审批记录，也可以用单号查询。'
 return (session.oaCourse?'OA · ':'')+'本人审批记录 · 共 '+rows.length+' 张'+rows.map(m=>'\n\n'+(m.title||m.form_code||'申请')+' · '+m.status+'\n'+m.application_no+(m.submitted_at?'　'+m.submitted_at:'')+(m.current_approver?'\n当前审批人　'+m.current_approver:'')).join('')
}
