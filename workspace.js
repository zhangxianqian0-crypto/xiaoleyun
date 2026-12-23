const routes=['chat','apps','forms','kb','skills','connections']
const labels=['对话','智能应用','我的单据','资料库','技能','连接器']
const railIcons=['chat','grid','doc','book','spark','plug']
const solidIcon=(key,n=18)=>`<svg class="navSolid" width="${n}" height="${n}" viewBox="0 0 24 24" fill="currentColor" stroke="none" aria-hidden="true">${railPaths[key].map(d=>'<path fill-rule="evenodd" d="'+d+'"/>').join('')}</svg>`
const art=(key,n=18,rail=false)=>rail?solidIcon(key,n):`<svg width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">${I[key].map(d=>'<path d="'+d+'"/>').join('')}</svg>`
const read=(k)=>JSON.parse(localStorage.getItem('yf3-'+(session.scope?session.scope+'-':'')+k)||'[]')
const put=(k,x)=>localStorage.setItem('yf3-'+(session.scope?session.scope+'-':'')+k,JSON.stringify(x))
const timestr=()=>new Date().toLocaleString('zh-CN',{hour12:false})
let sectionId=0,session={login:false},activeChat='',question=0,routeSeq=0,online=false,remote=[],liveDocs=[],busy=false
const menu=$('aside')
menu.innerHTML=`<div class="brand">__WORKSPACE_LOGO__小乐云</div>
<label class="taskSearch"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="7.5"/><path d="M16 16l5 5"/></svg><input id="taskSearch" aria-label="搜索最近的任务" placeholder="搜索最近的任务"><kbd>⌘ K</kbd></label>
`+labels.map((x,i)=>`<button class="route" aria-label="${x}" onclick="visit(${i})">${solidIcon(railIcons[i],18)}${x}</button>`).join('')+`
<button class="timer" onclick="reminder()">${solidIcon('clock',18)}定时提醒</button>
<div class="recent">最近任务</div><div id="threads"></div>
<button class="account" onclick="settingsBox()" aria-label="工作台设置"><span class="avatar">${solidIcon('profile',17)}</span><span><b id="userState">访客模式</b><small id="identitySource">员工资料</small></span><svg class="settingsGear" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="${railPaths.gear[0]}"/></svg></button>`
function refreshRail(){
 showAccount()
 $('#threads').innerHTML=historyList($('#taskSearch').value)
}
$('#taskSearch').oninput=refreshRail
document.addEventListener('keydown',e=>{
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'&&!dlg.open){
  e.preventDefault()
  if(matchMedia('(max-width:760px)').matches)return popup('最近的任务',historyList())
  document.body.classList.remove('compact')
  $('#taskSearch').focus()
 }
})
const workSessions=new Map()
function keepSession(){
 if(online&&liveHistory.length){
  if(!activeChat)activeChat=crypto.randomUUID()
  workSessions.delete(activeChat)
  workSessions.set(activeChat,liveHistory)
  if(workSessions.size>50)workSessions.delete(workSessions.keys().next().value)
 }
}
function freshTask(){
 keepSession();activeChat='';liveHistory=[];online=!!session.ai
}
function openThread(id){
 if(busy)return
 dlg.close()
 if(workSessions.has(id)){
  keepSession();liveHistory=workSessions.get(id);activeChat=id;online=true;visit(0);return
 }
 const old=read('threads').find(t=>t.id===id)
 if(!old)return

 const d=old.items.at(-1)?.draft
 popup('历史对话',old.items.map(t=>'<p><b>'+esc(t.q)+'</b></p><p>'+esc(t.a)+'</p>').join('')+'<button class="primary" id="resumeLocal">填入对话</button>')
 $('#resumeLocal').onclick=()=>{
  const text=d?['帮我办理'+apps[d.i][0],...apps[d.i][3].map((k,j)=>d.vals[j]?k+'：'+d.vals[j]:'').filter(Boolean)].join('，'):old.items.at(-1).q
  dlg.close();freshTask();goChat();$('#prompt').value=text;$('#prompt').focus()
 }
}
function goChat(){
 if(location.hash!=='#chat')history.pushState(null,'','#chat')
 render()
}
const apps=[
 ['出差申请','plane','规划行程，测算出差预算',['出差地点','出发日期','返回日期','预算金额（元）','出差事由']],
 ['差旅报销','receipt','关联原单，逐笔核对票据',['出差申请编号','出差地点','报销金额（元）','费用说明']],
 ['请假调休','cal','填写假期与申请时间',['假别','开始日期','结束日期','事由']],
 ['合同用印','seal','核对合同与用印所需材料',['合同名称','用印类型','份数','用途']],
 ['报价折扣','tag','计算折后金额',['客户简称','原价（元）','折扣率（%）']],
 ['优惠券申请','ticket','核算发券数量与总金额',['活动名称','发放数量','单张面额（元）']],
 ['费用分析','doc','按月汇总报销金额'],
 ['智能 PPT','spark','生成一页差旅费简报'],
 ['智能报告撰写','doc','录入检测数据，生成报告初稿']
]
const docs=[
 ['差旅报销指引','办事指南','报销前准备出差申请编号、行程和票据。按交通、住宿及其他费用分类，核对金额和时间。实际报销限额请查已生效的正式制度。'],
 ['请假调休流程','办事指南','先核对假别、起止日期和剩余额度，安排好工作交接，再提交申请。'],
 ['合同用印材料','办事指南','请准备定稿合同、审批记录、用印类型、用印份数及经办信息。'],
 ['报价与优惠券','办事指南','报价金额等于原价乘以折扣率。优惠券总额等于数量乘以单张面额。申请前需确认预算与审批权限。']
]
const skills=[['费用分析','doc','汇总各月差旅费用',6],['申请填报','cal','选择表单并准备申请',-1],['制度查询','book','检索制度与校核依据',-2],['汇报模板','spark','生成可编辑的简报',7],['差旅规划','plane','填写行程与预算',0]]
const questions=['去上海出差，住宿费每天最多能报销多少？','帮我汇总本季度的差旅费用，按月列出明细。','客户合同需要盖章，应该提前准备哪些材料？','我有几张单据正在审批？']
function visit(i){if(location.hash==='#'+routes[i])render();else location.hash=routes[i]}
function navigate(i){activeChat='';visit(i)}
function popup(title,html){
 dlg.innerHTML=`<div class="row"><h2>${esc(title)}</h2><button class="right plain" onclick="dlg.close()" aria-label="关闭">✕</button></div>${html}`
 if(!dlg.open)dlg.showModal()
}
const identityChannel=typeof BroadcastChannel==='function'?new BroadcastChannel('yf-employee-session'):null
if(identityChannel)identityChannel.onmessage=()=>location.reload()
async function service(op,params={}){
 const controller=new AbortController()
 const timeout=setTimeout(()=>controller.abort(),30000)
 try{
  const r=await fetch('/api/work',{signal:controller.signal,method:'POST',headers:{'Content-Type':'application/json','X-Yunfan':'work'},body:JSON.stringify({op,...params})})
  if(!r.ok){if(r.status===401&&op!=='employee_login'){session={login:false};online=false;liveHistory=[];clearEmployee();if(sectionId===0){const original=$('#prompt')?.value;chat();if(original)$('#prompt').value=original}}throw Error((await r.json().catch(()=>({}))).error||'服务暂不可用')}
  return await (op==='ppt'?r.blob():r.json())
 }catch(err){
  if(controller.signal.aborted)throw Error('服务响应超时，请稍后重试。')
  if(err instanceof TypeError)throw Error('无法连接工作台，请检查网络后重试。')
  throw err
 }finally{clearTimeout(timeout)}
}
// Independent wave fronts keep the glass rim and reflections stationary.
let water
const motion=matchMedia('(prefers-reduced-motion: no-preference)')
const waves=[[41,14,1.09,.043,0,true],[53,11,-1.36,.052,2],[67,12,.91,.047,3],[82,8,-1.14,.064,1]]
let frame
function ripple(ms){
  const t=ms/1000
  waves.forEach(([level,amp,speed,k,phase,top],i)=>{
    const edge=top?-20:120
    let d='M-20 '+edge
    for(let x=-20;x<=120;x+=4){
      const y=level+amp*Math.sin(k*x+speed*t+phase)+6*Math.sin(.076*x-speed*.57*t+phase)+4*Math.sin(.7*t+phase)
      d+=' L'+x+' '+y.toFixed(2)
    }
    water.children[i+1].setAttribute('d',d+' L120 '+edge+' Z')
  })
  frame=requestAnimationFrame(ripple)
}
function syncWater(){
  cancelAnimationFrame(frame)
  water=document.querySelector(".water")
  if(water && motion.matches && !document.hidden && water.getClientRects().length)frame=requestAnimationFrame(ripple)
}
motion.addEventListener('change',syncWater)
document.addEventListener('visibilitychange',syncWater)
function render(){
 cancelAnimationFrame(frame)
 if(dlg.open)dlg.close()
 if(location.hash==='#lab-demo')return openLab()
 sectionId=routes.indexOf(location.hash.slice(1))
 if(sectionId<0){sectionId=0;history.replaceState(null,'','#chat')}
 refreshRail()
 routeSeq++
 document.title=labels[sectionId]+' · 小乐云'
 menu.querySelectorAll('.route').forEach((b,i)=>b.classList.toggle('active',i===sectionId))
 $('#shell').scrollTop=0
 main.className=''

 ;[chat,gallery,forms,libraryPage,skillPage,connections][sectionId]()
}
window.addEventListener('hashchange',render)
function settingsBox(){popup('工作台设置',`<p>小乐云工作台</p><p>本地申请保存在当前浏览器中，清除网站数据后无法恢复。</p>${session.login?'<button onclick="logout()">退出登录</button>':'<button class="primary" onclick="loginBox()">员工登录</button>'}<button class="gap" id="profileButton" onclick="identityBox()">${session.login?"查看 OA 身份":"员工资料"}</button> <button onclick="dlg.close();visit(5)">${art('plug')} 登录与连接器</button><button class="gap" onclick="reminder()">定时提醒</button><hr><button onclick="if(confirm('确认清空当前员工的本机对话和本页在线对话？')){put('threads',[]);workSessions.clear();liveHistory=[];activeChat='';dlg.close();visit(0)}">清空对话</button>`)}
function cap(title,subtitle,actions=''){main.innerHTML=`<div class="row wrap"><div><h1>${title}</h1><small>${subtitle}</small></div><div class="row right wrap">${actions}</div></div><div class="gap" id="work"></div>`}
const wave=`<svg class="wave" viewBox="0 0 300 48" preserveAspectRatio="none"><path d="M0 19 Q50 5 127 29 T300 12V48H0Z" fill="currentColor" opacity=".09"/><path d="M0 43 C75 52 110 1 184 22 S260 39 300 20V48H0Z" fill="currentColor" opacity=".12"/></svg>`
const coin=(k,c)=>`<span class="coin" style="--t:${c}">${art(k,17)}</span>`
const hues=['#8975ee','#0aa9ef','#0bb883','#ff883a']
function welcome(){
 const h=new Date().getHours(),pending=read('forms').filter(x=>x.state==='审批中')
 return `<div class="space"><div class="greet"><div class="orb" aria-hidden="true"><svg class="water" viewBox="0 0 100 100" stroke="none" style="stroke:none">
<defs><linearGradient id="tide" x2="0" y2="1"><stop stop-color="#71faff"/><stop offset="1" stop-color="#58baff" stop-opacity=".1"/></linearGradient></defs>
<path fill="#945dff" opacity=".57"/><path fill="#508aff" opacity=".62"/><path fill="url(#tide)" opacity=".85"/><path fill="#dbffff" opacity=".42"/>
</svg></div><div>${h<6||h>=18?'晚上好':h<11?'早上好':h<14?'中午好':'下午好'}<span id="nameGreeting">${(session.configured||demoEmployee())?.name?'，'+esc((session.configured||demoEmployee()).name):''}</span><br> 今天想让我<span>帮您做什么？</span></div></div>
 <div class="triptych"><div class="tile" style="--t:#8975ee;--wash:#e7e2ff"><h3>${coin('clock',hues[0])}${session.login?'审批进度':'本地申请'}<button class="right" aria-label="查看我的单据" onclick="visit(2)">${art('arrow',16)}</button></h3>
 <div style="margin:auto 0"><span style="font-size:44px;font-weight:600" id="pendingN">${session.login?'–':pending.length}</span>　<small>${session.login?'张单据审批中':'张已保存'}</small><p class="muted" id="pendingCaption">${session.login?'正在核对本人单据…':esc(pending[0]?.title||'暂无本地申请')}</p></div>${wave}</div>
 <div class="tile" style="--t:#0aa9ef;--wash:#d4f6ff"><h3>${coin('bag',hues[1])}常用申请</h3>${[0,2,3].map((i,j)=>`<button class="item" onclick="chatShortcut(${i})">${coin(apps[i][1],hues[[1,3,2][j]])}${apps[i][0]}<span class="right">›</span></button>`).join('')}${wave}</div>
 <div class="tile" style="--t:#0aa77b;--wash:#d6fbe9"><h3>${coin('spark',hues[2])}试试这样问<button class="right" aria-label="换一个问题" onclick="question=(question+1)%questions.length;$('#ask').textContent=questions[question]">${art('refresh',16)}</button></h3>
 <p id="ask">${questions[question]}</p><button style="margin-top:auto" onclick="$('#prompt').value=questions[question];$('#prompt').focus()">填入对话 ${art('arrow',14)}</button>${wave}</div></div>
 <div class="shortcuts">${[['查制度','book',-2],['差旅报销','receipt',1],['费用分析','doc',6],['汇报 PPT','spark',7]].map(([n,k,i],j)=>`<button onclick="chatShortcut(${i})">${coin(k,hues[[1,2,0,2][j]])}${n}</button>`).join('')}</div></div>`
}
let liveHistory=[]
function historyList(q=''){
 const rows=[...workSessions].reverse().map(([id,items])=>({id,items}))
 return rows.concat(read('threads')).filter(t=>t.items[0].q.includes(q)).map(t=>`<button onclick="openThread(this.dataset.thread)" data-thread="${esc(t.id)}">${esc(t.items[0].q)}</button>`).join('')||(q?'<small>暂无匹配任务</small>':'<small>暂无最近任务</small>')
}
function chatShortcut(i){
 dlg.close()
 if(i<0)return tool(i)
 if(busy)return toast('请等待当前任务完成')
 if(i>=6)return tool(i)
 if(!session.ai)return reconnectBox()
 freshTask();goChat()
 if($('#chatDraft'))return toast('请先处理当前草稿，或新建任务。')
 $('#prompt').value='帮我办理'+apps[i][0]
 sendChat()
}
function commonApplications(){
 popup("常用申请",[0,1,2,3,4,5].map(i=>`<button class="gap" onclick="chatShortcut(${i})">${apps[i][0]}</button>`).join(""))
}
function chat(){
 main.className='desk'
 const items=liveHistory
 const add=`<button class="primary" onclick="if(busy)return;freshTask();chat()">＋ 新建任务</button>`
 refreshRail()
 main.innerHTML=`<div class="room"><div class="row"><button class="collapse" aria-label="切换侧栏" onclick="document.body.classList.toggle('compact')"><svg viewBox="0 0 24 24">  <rect width="18" height="18" x="3" y="3" rx="2" />  <path d="M9 3v18" /></svg></button><button class="version" onclick="toggleModel()">${art('spark',16)} 小乐云 ⌄</button><button class="narrow" onclick="popup('最近的任务',historyList())">历史</button><button class="right" onclick="visit(2)">我的单据</button>${add}</div>
 ${items.length?'<div class="chatlog">'+items.map(x=>`<div class="bubble">${esc(x.q)}</div><div class="answer"><span ${x.privateKey?'data-private-answer':''}>${esc(privateAnswers.get(x.privateKey)??x.a)}</span>${x.lab&&x===items.at(-1)?'<iframe title="检测报告录入" sandbox="allow-scripts allow-modals allow-forms" id="labFrame" style="display:block;width:100%;height:860px;border:0;border-radius:14px;margin-top:8px"></iframe>':''}${x.setup&&!session.login?'<button class="identityEdit" onclick="identityBox()">员工资料</button>':''}${x.slides?'<button class="gap blue" onclick="ppt(this)">下载费用简报</button>':''}${x===items.at(-1)&&x.draft&&!x.offTopic?draftCard(x.draft):''}</div>`).join('')+'</div>':welcome()}
 <div class="inputarea"><div class="composer"><div class="entry">${art('spark',18)}<textarea maxlength="3000" id="prompt" placeholder="描述你的任务，输入 / 调用技能" onkeydown="if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();sendChat()}"></textarea></div><div class="row"><button onclick="visit(4)">${art('spark',16)} 技能</button><button onclick="commonApplications()">${art('bag',16)} 常用申请</button><button class="right" onclick="toggleModel()">${online?'智能助手':'重新连接'} ⌄</button><button class="primary" id="send" aria-label="发送" onclick="sendChat()" ${busy?'disabled':''}>${busy?'…':'↑'}</button></div></div>
 <small>${items[0]?.lab?'刷新后记录将清空，请及时保存报告。':online&&session.trial?'消息和草稿将发送至在线模型，请勿输入个人隐私或机密信息。':online?'消息和草稿将发送至在线模型。OA 仅供查询，申请保存在本地。':'连接已断开，请重新连接。'}</small></div></div>`
 if(session.login&&!items.length)loadMine()
 mountLab();bindDraft(items)
 syncWater()
 if($('.chatlog'))$('.chatlog').scrollTop=$('.chatlog').scrollHeight
 if($('#labFrame'))$('.chatlog').scrollTop=$('#labFrame').parentElement.offsetTop-$('.chatlog').offsetTop-5
 if(items.at(-1)?.draft&&!items.at(-1)?.offTopic) $('.chatlog').lastElementChild.scrollIntoView({block:'start'})
}
function reconnectBox(){
 popup('连接已断开','<p>申请和查询已暂停。恢复连接后请核对身份，再发送消息。</p><button class="primary" id="retryService">重新连接</button> <button onclick="loginBox()">员工登录</button>')
 $('#retryService').onclick=async e=>{
  const button=e.currentTarget;button.disabled=true
  const text=$('#prompt')?.value
  try{
   const next=await service('status')
   if(!next.ai)throw Error('在线服务暂不可用，请检查连接器。')
   if(session.login&&next.scope!==session.scope)throw Error('员工会话已失效，请重新进入工作台。')
   if(next.scope!==session.scope||next.trialNumber!==session.trialNumber){clearEmployee();liveHistory=[]}
   session=next;online=true;render()
   if(text&&$('#prompt'))$('#prompt').value=text
   if(session.login)refreshEmployee()
  }catch(err){button.disabled=false;toast(err.message)}
 }
}
function toggleModel(){
 if(busy)return
 if(!online)return reconnectBox()
 popup('工作台服务','<p>已连接，可查询制度或准备申请。</p><button onclick="dlg.close();visit(5)">查看连接器</button>')
}
async function sendChat(){
 await sessionReady
 if(sectionId!==0||!$('#prompt'))return
 const q=$('#prompt').value.trim();if(!q||busy)return
 if(q==='/')return visit(4)
 const decision=boundaryDecision(q)
 if(!decision&&labRequest(q)&&!liveHistory[0]?.lab)return openLab(q)
 if(liveHistory[0]?.lab){
  if(decision){$('#prompt').value='';return toast(decision.reply)}
  return labChat(q)
 }
 if(!decision&&!online)return reconnectBox()
 const safeQuestion=decision&&decision.kind!=='scope'?'敏感信息请求（已隐藏）':q
 busy=true;$('#send').disabled=true;$('#send').textContent='…'
 const prompt=$('#prompt')
 prompt.readOnly=true
 const pending=document.createElement('small')
 pending.className='agentPending'
 pending.textContent='正在处理…'
 let log=$('.chatlog')
 if(!log){log=document.createElement('div');log.className='chatlog';$('.room .space').replaceWith(log)}
 const bubble=document.createElement('div');bubble.className='bubble';bubble.textContent=safeQuestion
 prompt.value='';log.append(bubble,pending);log.scrollTop=log.scrollHeight
 const slowNotice=setTimeout(()=>{pending.textContent='仍在等待服务响应，请勿重复提交。'},8000)
 const locked=[...document.querySelectorAll('#chatDraft input,#chatDraft button')]
 locked.forEach(x=>x.disabled=true)
 const items=liveHistory
 try{
  const result=scopeTurn(decision,items.at(-1))||await agentReply(q,items)
  if(items!==liveHistory)return
  if(items.at(-1)?.draft)delete items.at(-1).draft
  items.push({q:result.blocked?'敏感信息请求（已隐藏）':safeQuestion,...result})
  keepSession()
  busy=false
  if(sectionId===0)chat()
 }catch(e){
  toast(e.message)
  if(items!==liveHistory&&sectionId===0&&$('#prompt')&&!$('#prompt').value)$('#prompt').value=safeQuestion
  if(items===liveHistory){
   const draft=items.at(-1)?.draft
   items.push({q:safeQuestion,a:''+e.message+' 没有提交申请。',pending:items.at(-1)?.pending,expense:items.at(-1)?.expense,draft})
   keepSession();if(sectionId===0){chat();if($('#prompt'))$('#prompt').value=safeQuestion}
  }
 }
 finally{clearTimeout(slowNotice);pending.remove();prompt.readOnly=false;locked.forEach(x=>x.disabled=false);busy=false;if($('#send')){$('#send').disabled=false;$('#send').textContent='↑'}}
}
function reminder(){popup('定时提醒',`<p class="muted">仅在本页保持打开时提醒。</p><form onsubmit="event.preventDefault();schedule(this)"><label>任务<input required name="task" maxlength="100"></label><label>提醒时间<input type="datetime-local" name="at" required></label><button class="primary">创建提醒</button></form>`+read('reminders').map(x=>`<p>${esc(x.task)}　${esc(x.at)}</p>`).join(''))}
function schedule(f){if(new Date(f.at.value)<=new Date())return toast('请选择晚于当前的时间');put('reminders',[...read('reminders'),{task:f.task.value,at:f.at.value}]);dlg.close();toast('提醒已保存')}
setInterval(()=>{const a=read('reminders'),now=new Date(),due=a.filter(x=>new Date(x.at)<=now);if(due.length&&!dlg.open){put('reminders',a.filter(x=>!due.includes(x)));popup('任务提醒',due.map(x=>'<p>'+esc(x.task)+'</p>').join(''))}},10000)
function gallery(){
 cap('智能应用','准备申请、分析费用或撰写检测报告。')
 $('#work').innerHTML='<div class="yp-grid">'+apps.map(([name,k,d],i)=>`<button style="--c:${hues[i%3]}" onclick="tool(${i})"><span class="yp-art a${i}"><span class="yp-back"></span><span class="yp-sheet">${'<i></i>'.repeat(i===2?21:4)}</span><span class="yp-stamp">${art(k,28)}</span><span class="yp-float">${i===4?'%':i===5?'¥':i===7?'P':art(i===2?'clock':'doc')}</span></span><strong>${art(k)}${name}</strong><small>${d}</small></button>`).join('')+'</div>'
}
function tool(i){
 if(apps[i]?.[0]==='智能报告撰写'){return openLab()}
 if(i<0)return visit([0,1,3,2][-i])
 if(i<6)return chatShortcut(i)
 if(i>5)return popup(apps[i][0],`<p class="muted">按月汇总本地报销申请，不含已撤回的记录。</p><p style="white-space:pre-line">${esc(totals())}</p><button class="primary" onclick="${i===7?'ppt(this)':'dlg.close();tool(1)'}">${i===7?'下载 PPTX':'新建报销'}</button>`)
}
function makeApplication(i,vals,labels){
 const fields=(labels||apps[i][3]).map((k,j)=>[k,vals[j]])
 if(!labels&&i>=4)fields.push([i===4?'折后金额':'发券总金额',(vals[1]*vals[2]/(i===4?100:1)).toFixed(2)+' 元'])
 return {id:crypto.randomUUID(),title:apps[i][0],fields,state:'审批中',time:timestr(),month:new Date().toLocaleDateString('sv-SE').slice(0,7),i}
}
function details(m){return '<p><b>'+esc(m.title)+'</b>　本地单据</p>'+m.fields.map(([k,v])=>`<p><small>${esc(k)}　</small>${esc(v)}</p>`).join('')}
function totals(records=read('forms')){
 const sums={}
 records.filter(m=>m.i===1&&m.state==='审批中').forEach(m=>sums[m.month]=(sums[m.month]||0)+Number(m.fields[2][1]))
 return '申请金额合计　¥ '+Object.values(sums).reduce((a,b)=>a+b,0).toFixed(2)+'\n'+(Object.entries(sums).map(([k,v])=>k+'　¥ '+v.toFixed(2)).join('\n')||'暂无可统计的报销单据')
}
async function ppt(btn){
 btn.disabled=true
 try{const b=await service('ppt',{lines:totals().split('\n').slice(0,9)}),a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='差旅费用简报.pptx';a.click();dlg.close();setTimeout(()=>URL.revokeObjectURL(a.href),30000)}finally{btn.disabled=false}
}
async function loadMine(){
 const n=routeSeq,account=session
 try{
  const r=await service('oa')
  if(n!==routeSeq||account!==session)return
  const waiting=r.items.filter(m=>m.status==='审批中')
  if($('#pendingN')){$('#pendingN').textContent=waiting.length;$('#pendingCaption').textContent=waiting[0]?.title||'暂无审批中的单据'}
  if($('#mine')){remote=r.items;$('#mine').innerHTML=r.items.map((m,j)=>`<div class="row wrap pad"><b>${esc(m.title)}</b><small>${esc(m.application_no)}</small><span class="right tag">${esc(m.status)}</span><small>${esc(m.current_approver||'')}</small><button class="sm blue" onclick="ownRecord(${j})">查看详情</button></div>`).join('')||'<p class="pad">暂无本人单据</p>'}
 }catch(e){if(n===routeSeq)for(const id of ['#pendingCaption','#mine'])if($(id))$(id).textContent='暂时无法读取本人单据，请检查 OA 连接'}
}
function forms(){
 cap('我的单据',session.login?'OA 单据仅供查看。本地申请不会提交至 OA。':'申请仅保存在当前浏览器，不会提交至 OA。',`${session.login?'<button onclick="loadMine()">刷新单据</button>':''}<button class="primary" onclick="visit(1)">＋ 新建申请</button>`)
 $('#work').innerHTML='<section><div class="row pad"><b>本地申请</b><select class="right" id="filterForms" onchange="filterForms()"><option value="">全部状态</option><option value="审批中">已保存</option><option>已撤回</option></select></div><div id="rows" class="table"></div></section>'
 if(session.login){$('#work').insertAdjacentHTML('afterbegin','<section style="margin-bottom:18px"><h2 class="pad">本人 OA 单据</h2><div id="mine">正在读取…</div></section>');loadMine()}
 filterForms()
}
function filterForms(){
 const f=$('#filterForms').value,rows=read('forms').map((m,i)=>!f||f===m.state?`<tr><td>${esc(m.title)} · ${esc(m.id.slice(0,6))}</td><td>${esc(m.time)}</td><td><span class="tag">${esc(m.state==="审批中"?"已保存":m.state)}</span></td><td><button class="sm blue" onclick="formDetail(${i})">查看详情</button></td></tr>`:'').join('')
 $('#rows').innerHTML=rows?'<table><tr><th>单据</th><th>申请时间</th><th>状态</th><th>操作</th></tr>'+rows+'</table>':'<div class="empty">暂无匹配的申请<button onclick="visit(1)">前往智能应用</button></div>'
}
function formDetail(i){const m=read('forms')[i];popup('单据详情',details(m)+(m.state==='审批中'?'<button id="withdraw">撤回本地申请</button>':'已撤回'));if($('#withdraw'))$('#withdraw').onclick=()=>{if(confirm('确认撤回这张本地单据？')){put('forms',read('forms').map(x=>x.id===m.id?{...x,state:'已撤回'}:x));dlg.close();forms()}}}
async function ownRecord(j){
 const record=remote[j],account=session
 if(!record||!session.login)return
 popup('本人单据','<p id="documentBody">正在核对本人单据…</p>')
 const node=$('#documentBody')
 try{
  const r=await service('detail',{number:record.application_no})
  if(node.isConnected&&account===session){node.style.whiteSpace='pre-wrap';node.textContent=r.text}
 }catch(e){node.textContent=e.message}
}
let libraryItems=[]
async function libraryPage(){
 cap('资料库','按标题、制度库或正文搜索。归档资料仅供查阅，不用于办理。','<input id="docSearch" type="search" placeholder="搜索全部资料" oninput="lookup(this.value)">')
 const seq=routeSeq,account=session
 libraryItems=[]
 if(!session.login||!session.kb)return lookup('')
 $('#work').textContent='正在同步知识库…'
 try{
  const r=await service('catalog')
  if(seq!==routeSeq||account!==session)return
  libraryItems=r.items.sort((a,b)=>Number(a.state!=='资料')-Number(b.state!=='资料'))
  lookup($('#docSearch').value)
 }catch(e){
  if(seq===routeSeq)$('#work').innerHTML='<p>'+esc(e.message)+'</p><button onclick="libraryPage()">重新同步</button>'
 }
}
function lookup(q){
 const list=libraryItems.length?libraryItems:docs.map(([title,library,text])=>({title,library,text,state:'资料'}))
 const rows=list.map((m,i)=>({...m,i})).filter(m=>[m.title,m.library,m.text].join(' ').toLowerCase().includes(q.trim().toLowerCase()))
 $('#work').innerHTML='<p class="muted">匹配 '+rows.length+' / '+list.length+' 篇 · '+new Set(list.map(x=>x.library)).size+' 个资料库</p><div class="cards">'+(rows.map(m=>`<section><span class="tag">${esc(m.library)}</span>${m.state==='资料'?'':' <b>'+esc(m.state)+'</b>'}<h2 class="gap">${esc(m.title)}</h2><p>${esc(m.text.slice(0,90))}…</p><button class="blue" onclick="openDocument(${m.i})">查看全文 →</button></section>`).join('')||'没有匹配的资料')+'</div>'
}
function openDocument(i){
 const m=libraryItems[i]||{title:docs[i][0],text:docs[i][2],state:'资料'}
 popup(m.title,(m.state==='资料'?'':'<p>'+esc(m.state)+' · 仅供参考</p>')+'<div style="white-space:pre-wrap;overflow-wrap:anywhere">'+esc(m.text)+'</div>')
}
function skillPage(){
 cap('技能','选择一项技能开始使用。')
 $('#work').innerHTML='<div class="cards">'+skills.map(([n,k,d,i],j)=>`<section><h2 class="row">${coin(k,hues[j%3])} ${n}</h2><p>${d}</p><button class="blue" onclick="tool(${i})">使用技能 →</button></section>`).join('')+'</div>'
}
function loginBox(){
 if(busy)return toast('请等待当前任务完成')
 popup('员工登录',`<p class="muted">登录后可查看本人的 OA 单据和审批进度。</p><form id="login">
 <label>员工工号<input name="number" required autocomplete="username" maxlength="40" placeholder="请输入工号"></label>
 <label>员工凭据<input name="password" type="password" required autocomplete="current-password" maxlength="256" placeholder="请输入工作台口令或 OA 密钥"></label>
 <label style="display:flex;align-items:center;gap:8px;margin:14px 0 6px"><input style="width:16px;height:16px;margin:0;accent-color:#574de1" type="checkbox" name="remember" checked>在此浏览器记住我 30 天</label>
 <small>共用设备请取消勾选，登录将在 4 小时后失效。请勿使用内网密码。</small>
 <p id="err" role="alert" style="color:#b94236"></p><button class="primary">登录</button></form>`)
 $('#login').onsubmit=async e=>{
  e.preventDefault()
  const f=e.currentTarget,btn=f.querySelector('button')
  btn.disabled=true
  try{
   const next=await service('employee_login',{...Object.fromEntries(new FormData(f)),remember:f.elements.remember.checked})
   identityChannel?.postMessage('login');f.reset();session=next;activeChat='';online=!!session.ai;liveHistory=[];remote=[];liveDocs=[];clearEmployee()
   dlg.close();render();warmKnowledge();await refreshEmployee()
  }catch(err){if(f.isConnected)$('#err').textContent=err.message}
  finally{btn.disabled=false}
 }
}
async function logout(){if(busy)return toast('请等待当前任务完成');await service('logout');identityChannel?.postMessage('logout');activeChat='';session={login:false};online=false;clearEmployee();liveHistory=[];remote=[];liveDocs=[];render();session=await service('status');online=!!session.ai;showAccount();render()}
function connections(){
 cap('连接器','管理账号与服务连接。',`<button onclick="identityBox()">${session.login?'查看 OA 身份':'员工资料'}</button><span class="tag">${session.login?'员工已登录':'访客模式'}</span><button class="primary" onclick="${session.login?'logout()':'loginBox()'}">${session.login?'退出登录':'员工登录'}</button>`)
 $('#work').innerHTML='<div class="cards">'+[['ai','在线模型','处理对话与申请草稿。'],['oa','OA 工作台','查看本人的申请和审批状态。'],['kb','知识库','查看可访问的知识库、文档和正文。']].map(([k,n,d])=>`<section><h2>${n}</h2><p>${d}</p><span class="tag ${session[k]?'green':''}">${session.sharedOA&&k==='oa'?'共享账号 · 只读':!session.login&&!session[k]?'登录后可用':session[k]?(session[k+'Course']?'只读 · HTTP 明文传输':k!=='ai'&&!session[k+'Secure']?'需配置 HTTPS':'已配置'):'待配置'}</span><button class="gap" onclick="loadLive('${k}')" ${session.login&&!session[k]?'disabled':''}>${k==='ai'?'开启对话':'连接并查看'}</button></section>`).join('')+'</div>'
}
async function sharedPanel(number){
 const title='OA 单据 · 只读'
 popup(title,'<p id="loadingShare">正在核对共享单据…</p>')
 const loading=$('#loadingShare')
 try{
  const x=await service('shared_oa',{number})
  if(!dlg.open||!loading.isConnected||!session.sharedOA)return
  if(number){
   popup(title,'<p style="white-space:pre-wrap;overflow-wrap:anywhere">'+esc(x.detail)+'</p><button onclick="sharedPanel()">返回列表</button>')
   return
  }
  popup(title,'<p>年假余额 '+esc(days(x.annual))+'　调休余额 '+esc(days(x.comp))+'</p><small>以下单据来自共享账号。</small>'+x.items.map((m,i)=>'<div class="pad"><b>'+esc(m.title)+'</b><p>'+esc(m.application_no)+' · '+esc(m.status)+'</p><button class="shareDetail" data-i="'+i+'">查看详情</button></div>').join(''))
  dlg.querySelectorAll('.shareDetail').forEach(el=>el.onclick=()=>sharedPanel(x.items[el.dataset.i].application_no))
 }catch(e){if(loading.isConnected)loading.textContent=e.message}
}
async function loadLive(k){
 if(k==='oa'&&session.sharedOA)return sharedPanel()
 if(!session.login&&!(session.trial&&session[k]))return loginBox()
 if(!session[k])return toast('服务尚未配置')
 if(k==='ai'){online=true;return visit(0)}
 if(!session[k+'Secure']&&!(session[k+'Course']))return toast('连接未加密，已暂停访问。请联系管理员。')
 const n=routeSeq;toast('正在连接…')
 let r
 try{r=await service(k)}catch(e){toast(e.message);return}
 if(n!==routeSeq||(!session.login&&!session.trial))return
 toast('已加载')
 if(k==='oa'){remote=r.items;popup('OA 单据 · 只读',remote.map(m=>`<div class="pad"><b>${esc(m.title)}</b><p>${esc(m.application_no)} · ${esc(m.status)}</p><small>${esc(m.current_approver)}</small></div>`).join('')||'暂无记录')}
 else{liveDocs=r.items;popup('知识库 · 只读',liveDocs.map((m,i)=>`<button class="gap" onclick="liveText(${i})">${esc(m.name)}</button>`).join('')||'暂无资料')}
}
async function liveText(i){
 const m=liveDocs[i],r=await service(m.doc?'chunks':'docs',{id:m.id})
 if(!session.kb||!dlg.open)return
 if(m.doc)popup(m.name,'<p style="white-space:pre-wrap;overflow-wrap:anywhere">'+esc(r.text)+'</p>')
 else{liveDocs=r.items;popup(m.name,liveDocs.map((x,j)=>`<button class="gap" onclick="liveText(${j})">${esc(x.name)}</button>`).join('')||'暂无文档')}
}
function warmKnowledge(){
 if(session.login&&session.kb&&session.ai)service('preload').catch(()=>{/* The next business request retries and reports any failure. */})
}
const sessionReady=service('status').then(r=>{session=r;online=!!r.ai;render();warmKnowledge();if(session.login)refreshEmployee()}).catch(()=>{render();toast('暂时无法读取登录状态，请刷新重试')})
