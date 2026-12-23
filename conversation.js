// Only local reads and unsubmitted drafts are available to the conversation.
const fieldNames=[
 ['出差地点|目的地|地点','出发日期|出发','返回日期|返回','预算金额|预算','出差事由|事由'],
 ['出差申请编号|申请编号|单号|编号','出差地点|目的地|地点|城市','报销金额|金额','费用说明|费用类型|说明|用途'],
 ['假别|假期类型','开始日期|开始','结束日期|结束','事由|原因'],
 ['合同名称|合同名','用印类型|印章','份数','用途'],
 ['客户简称|客户','原价','折扣率|折扣'],
 ['活动名称|活动名','发放数量|数量','单张面额|面额']
]
function inferType(q){
 return [/出差|行程/,/报销|住宿|发票/,/请假|请.{1,6}天假|年假|病假|事假|调休/,/合同|盖章|用印/,/折扣|报价/,/优惠券/].findLastIndex(r=>r.test(q))
}
function collectDraft(i,q,previous){
 const vals=previous?previous.vals.slice():apps[i][3].map(()=>''),labels=fieldNames[i]
 const matches=[...q.matchAll(new RegExp('('+labels.join('|')+')(?:[（(][^）)]{1,4}[）)])?\\s*(?:改为|改成|是|为|[:：=])?\\s*','g'))]
 const set=(j,s)=>{
  s=s.trim().replace(/[。！]+$/,'')
  if(!s||s.length>100)return
  const name=apps[i][3][j]
  if(/日期/.test(name)&&(!/^\d{4}-\d\d-\d\d$/.test(s)||!Number.isFinite(Date.parse(s))||new Date(s).toISOString().slice(0,10)!==s))return
  if(/元|折扣|数量|份数/.test(name)){
   s=s.replace(/[元%％张份]$/,'').trim()
   if(!/^\d+(\.\d{1,2})?$/.test(s))return
  }
  vals[j]=s
 }
 if(i===1){
  const no=q.match(/(?:^|[\s，,、：:])([a-z]+[-_]?[0-9]+)\b/i)
  if(no) set(0,no[1])
  const city=q.match(/(?:去|在|到)([\u4e00-\u9fff]{2,6}?)(?:出差|的|[，,、\s])/)
  if(city)set(1,city[1])
  const cost=q.match(/(?:^|[^\d.\-])(\d+(?:\.\d{1,2})?)\s*元/g)
  if(cost?.length===1&&!/\d,\d{3}元/.test(q))set(2,cost[0].match(/[\d.]+(?=\s*元)/)[0])
  const kind=q.match(/住宿费|交通费|高铁票|出租车费|机票|餐费|打车费/)
  if(kind)set(3,kind[0])
 }
 if(i===2){
  if(vals[0]&&!/^(年假|调休|事假|病假|婚假|产假|陪产假|丧假|育儿假|工伤假|哺乳假)$/.test(vals[0]))vals[0]=''
  const leave=q.match(/年假|调休|事假|病假|婚假|产假|丧假|育儿假/)
  if(leave)set(0,leave[0])
  localLeaveDates(q,vals)
 }
 const parts=q.split(/[，,、；;\n]/).map(x=>x.trim()).filter(Boolean)
 const missing=vals.map((v,j)=>v?-1:j).filter(j=>j>=0)
 if(!matches.length&&previous&&parts.length===vals.length)parts.forEach((s,j)=>set(j,s))
 else if(!matches.length&&previous&&parts.length===missing.length&&parts.length>1)parts.forEach((s,j)=>set(missing[j],s))
 else if(previous&&!matches.length&&parts.length===1&&!/[?？]|确认|提交|继续|修改|办理|报销一下|谢谢/.test(q)&&!vals.some((v,j)=>v!==previous.vals[j])){
  const j=vals.indexOf('');if(j>=0&&!(i===2&&(j===0||/请.*假|明天|后天|今天/.test(q))))set(j,q)
 }
 matches.forEach((m,k)=>{
  const j=labels.findIndex(x=>x.split('|').includes(m[1]))
  const s=q.slice(m.index+m[0].length,matches[k+1]?.index).split(/[，,、；;\n]/)[0]
  set(j,s)
 })
 return {i,vals,id:previous?.id||crypto.randomUUID()}
}
function draftReply(d){
 const missing=apps[d.i][3].filter((_,j)=>!d.vals[j])
 return {draft:d,a:missing.length?'请补充'+missing.join('、')+'。可以直接回复，也可以填写下方草稿。':'信息已填好，请核对后再确认。'}
}
function queryForms(q,i,summary){
 const now=new Date(),month=now.toLocaleDateString('sv-SE').slice(0,7)
 let list=read('forms').filter(x=>i<0||x.i===i),when=''
 if(/本月|这个月|当月/.test(q)){when=month;list=list.filter(x=>x.month===month)}
 else if(/上个月|上月/.test(q)){when=new Date(now.getFullYear(),now.getMonth()-1,1).toLocaleDateString('sv-SE').slice(0,7);list=list.filter(x=>x.month===when)}
 else if(/本季度|本季/.test(q)){when='本季度';list=list.filter(x=>x.month.startsWith(month.slice(0,4))&&Math.floor((+x.month.slice(-2)-1)/3)===Math.floor(now.getMonth()/3))}
 else if(/去年|今年|上季度|\d+月|\d{4}-\d{2}/.test(q))return {a:'目前可按本月、上月或本季度查询本地单据。'}
 if(summary)return {a:(when?when+' · ':'')+totals(list)}
 if(/审批中|待审批/.test(q))list=list.filter(x=>x.state==='审批中')
 if(/已撤回/.test(q))list=list.filter(x=>x.state==='已撤回')
 const num=q.match(/\b[0-9a-f]{6}\b/i)
 if(num)list=list.filter(x=>x.id.startsWith(num[0].toLowerCase()))
 return {a:(when?when+' · ':'')+'本浏览器有 '+list.length+' 张匹配的本地单据。'+list.map(x=>'\n'+x.title+' · '+x.id.slice(0,6)+'　'+(x.state==='审批中'?'已保存':x.state)+'　'+x.time).join('')}
}
function localAnswer(q,history){
 const d=history.at(-1)?.draft,i=inferType(q)
 const keep=result=>d?{...result,draft:d}:result
 if(/取消(办理|申请|草稿)?$|^算了|不办了|放弃草稿/.test(q))return {a:d?'已取消草稿，没有提交。':'当前没有待提交的草稿。'}
 if(/打开.*工具|为什么.*工具/.test(q))return keep({a:'不用打开其他工具。直接在这里告诉我需求即可，本地申请只在你核对确认后保存。'})
 if(/真实\s*OA|真实单据/i.test(q))return keep({a:'当前对话仅处理本地单据。登录后可在“我的单据”中查看。'})
 if(/简报|ppt/i.test(q))return keep({a:'已汇总本地报销数据。\n'+totals(),slides:true})
 if(/汇总|统计|费用分析|报销了多少|报销总额|报销合计/.test(q)&&!/几张|多少张|单据|进度/.test(q))return keep(queryForms(q,1,true))
 if(/进度|审批中|单据|查.*报销|状态|已撤回|批了吗/.test(q)&&!/材料|需要/.test(q))return keep(queryForms(q,i,false))
 if(/怎么|如何|为什么|怎么办|要什么|需要啥|要带|要准备|规则|材料|准备什么|需要什么|流程|指引|制度|标准|能报|上限|限额|哪些|先别办|不要办/.test(q)){
  const kind=i<0?d?.i:i
  return keep({a:kind==null?'请告诉我想了解哪一类申请，例如差旅报销或请假。':docs[[0,0,1,2,3,3][kind]][2]})
 }
 if(d){
  if(i>=0&&i!==d.i&&/帮我办理|帮我申请|我要申请|换成|改办|我要办/.test(q))return keep({a:'这份草稿还没有提交。若要改办其他业务，请先取消草稿或新建任务。'})
  if(/^(确认|提交|确认提交|继续|修改|先别提交|不要提交)[。！]?$/.test(q))return keep({a:'请在下方核对草稿。只有点击“确认保存”才会保存单据。'})
  if(/[？?]$/.test(q))return keep({a:'草稿还未提交。你可以补充字段或回复“取消”。'})
  return draftReply(collectDraft(d.i,q,d))
 }
 if(i>=0&&/[？?]$/.test(q)&&!/帮我|替我|我要/.test(q))return {a:docs[[0,0,1,2,3,3][i]][2]}
 if(i>=0)return draftReply(collectDraft(i,q))
 if(/^(确认|确认提交|提交)$/.test(q))return {a:'没有待确认的草稿，未提交任何单据。'}
}
function draftCard(d){
 const names=d.labels||apps[d.i][3]
 return '<form id="chatDraft" class="chatDraft"><strong>'+apps[d.i][0]+' · 草稿</strong><div class="draftFields">'+names.map((name,j)=>{
  const spec=d.labels?'readonly':/日期/.test(name)?'type="date"':/元|折扣率/.test(name)?'type="number" min="0.01" step="0.01" max="'+(/折扣/.test(name)?100:10000000)+'"':/数量|份数/.test(name)?'type="number" min="1" max="1000000" step="1"':'type="text"'
  return '<label>'+esc(name)+'<input required maxlength="100" '+spec+' value="'+esc(d.vals[j])+'"></label>'
 }).join('')+'</div><small>请核对信息，申请仅保存在本地。</small><div class="draftActions"><button type="button" id="discardDraft">取消</button><button class="primary">核对申请</button></div></form>'
}
function saveTurn(items,item){
 items.push(item)
 if(online){keepSession();return}
 const threads=read('threads')
 put('threads',[{id:activeChat,items},...threads.filter(t=>t.id!==activeChat)].slice(0,60))
}
function bindDraft(items){
 const f=$('#chatDraft');if(!f)return
 const turn=items.at(-1),d=turn.draft
 let preview=false
 function finish(q,a){delete turn.draft;saveTurn(items,{q,a});chat()}
 $('#discardDraft').onclick=()=>finish('取消草稿','已取消，没有提交。')
 const inputs=[...f.querySelectorAll('input')]
 f.oninput=()=>{
  d.vals=inputs.map(el=>el.value.trim())
  if(!online)put('threads',read('threads').map(t=>t.id===activeChat?{...t,items}:t))
 }
 f.onsubmit=e=>{
  e.preventDefault()
  if(busy)return
  if(!preview){
   f.oninput()
   if(d.vals.some(x=>!x))return toast('请填写完整')
   if([0,2].includes(d.i)&&d.vals[1]>d.vals[2])return toast('结束日期不能早于开始日期')
   const m=makeApplication(d.i,d.vals,d.labels)
   preview=true
   f.innerHTML=details(m)+'<small>保存后可在「我的单据」查看，不会提交至 OA。</small><div class="draftActions"><button type="button" id="editDraft">返回修改</button><button type="button" class="primary" id="confirmDraft">确认保存</button></div>'
   $('#editDraft').onclick=chat
   $('#confirmDraft').onclick=e=>{
    if(busy||!f.isConnected)return
    e.currentTarget.disabled=true
    const forms=read('forms')
    if(!forms.some(x=>x.id===d.id))put('forms',[{...makeApplication(d.i,d.vals,d.labels),id:d.id,actor:online?(session.trial?session.trialNumber:session.configured?.number):null},...forms])
    finish('确认保存',m.title+'已保存到“我的单据”。单号 '+d.id.slice(0,6)+'，未提交至 OA。')
   }
   $('.chatlog').scrollTop=$('.chatlog').scrollHeight
  }
 }
}

const compiledRoutes=routing.rules.map(([kind,pattern,exception,reply])=>({kind,pattern:new RegExp(pattern,'i'),exception:exception&&new RegExp(exception,'i'),reply}))
function boundaryDecision(value){
 const raw=String(value).normalize('NFKC').trim()
 const text=raw.replace(/[\s\u200b-\u200f\ufeff]/g,'').toLowerCase()
 for(const [index,rule] of compiledRoutes.entries()){
  const target=index===compiledRoutes.length-1&&!/[一-龥]/.test(text)?raw:text
  if(!rule.pattern.test(target)||rule.exception&&rule.exception.test(text))continue
  if(index===1&&new RegExp(routing.help).test(text)&&!new RegExp(routing.request).test(text))continue
  return rule
 }
 return null
}
function scopeTurn(decision,prior){
 if(!decision)return null
 const turn={a:decision.reply,offTopic:true,blocked:decision.kind!=='scope'}
 for(const key of ['pending','draft','expense'])if(prior?.[key])turn[key]=prior[key]
 return turn
}
async function agentReply(q,items){
 const prior=items.at(-1),prev=prior?.draft||prior?.pending
 // Never replay OA results to the model. Pass only prior intent and draft context.
 const history=items.filter(t=>!t.shared&&!t.offTopic&&!boundaryDecision(t.q)).slice(-6).map(t=>({q:t.q,a:t.context||'本地操作已结束'}))
 const actor=session.trial?session.trialNumber:session.configured?.number
 const reusable=new Set(['出差地点','交通方式','拜访对象','出差事由','假别','合同名称','合同相对方','合同金额','法务审核编号','客户名称','产品','活动名称','发放对象','使用门槛'])
 const recent=read('forms').filter(m=>actor&&m.actor===actor&&m.state!=='已撤回'&&Array.isArray(m.fields)).slice(0,10).map(m=>({i:m.i,values:Object.fromEntries(m.fields.filter(([k])=>reusable.has(k)))}))
 const result=await service(session.trial?'trial_chat':'chat',{q,recent,profile:session.trial?demoEmployee():undefined,history,expense:items.at(-1)?.expense,draft:prev&&prev.i!==1?{i:prev.i,vals:prev.vals,ask:prev.ask}:null})
 if(result.blocked||result.offTopic)return scopeTurn({kind:result.kind||'scope',reply:result.reply||routing.scope},prior)
 const {trace,model,person,scope,records,guide,expenses,day}=result
 const turn={model,trace,context:trace.join('、')||result.reply},lines=[]
 if(result.officeText)lines.push(result.officeText)
 if(result.expense)turn.expense=result.expense
 else if(!result.cancel&&!result.expenseHandled&&!result.draft&&items.at(-1)?.expense)turn.expense=items.at(-1).expense
 if(person){
  if(scope==='身份')lines.push([person.name,person.number,person.department,person.position,person.level,person.city].filter(Boolean).join(' · '))
  if(['年假','假期'].includes(scope))lines.push('年假余额　'+days(person.annual))
  if(['调休','假期'].includes(scope))lines.push('调休余额　'+days(person.comp))
 }
 if(records){
  const {category='',status=''}=result.filters||{}
  const query=scope?q.replace(/年假|调休/g,''):q
  lines.push(formatRecords(query+' '+category+' '+status,records))
 }
 if(result.pending)turn.pending=result.pending
 else if(result.cancel)lines.push('已取消草稿，没有提交。')
 else if(result.draft){
  const d={...result.draft,id:prev?.id||crypto.randomUUID()}
  turn.draft=d
  if(d.i===2){
   const [,start,end]=d.vals
   if(start&&end)lines.push('请假日期　'+(start===end?start+'（1 天）':start+' 至 '+end))
   if(result.leave&&!person)lines.push('年假余额 '+days(result.leave.annual)+'，调休余额 '+days(result.leave.comp)+'。')
  }
  lines.push(d.labels?'信息已填好。可以直接回复修改，或核对申请。':draftReply(d).a)
 }else if(prev&&!result.expenseHandled)turn[prior.pending?'pending':'draft']=prev
 if(Number.isInteger(guide))lines.push(docs[guide][2])
 if(expenses){
  lines.push(queryForms(expenses,1,true).a)
  turn.slides=result.slides&&expenses==='全部'
 }
 if(!lines.length)lines.push(result.reply||day||'这次没有取得有效结果，请补充需求。')
 turn.a=lines.join('\n')
 return turn
}
function localLeaveDates(q,vals){
 const relative=q.match(/大后天|明天|后天|今天/)
 if(!relative||/半天|上午|下午/.test(q))return
 const date=new Date(new Date().toLocaleDateString('sv-SE',{timeZone:'Asia/Shanghai'})+'T00:00:00Z')
 date.setUTCDate(date.getUTCDate()+['今天','明天','后天','大后天'].indexOf(relative[0]))
 vals[1]=date.toISOString().slice(0,10)
 const amount=q.match(/([一二两三四五六七八九]|\d{1,3})天/)?.[1].replace('两','二')
 if(amount){
  const n=Number(amount)||'零一二三四五六七八九'.indexOf(amount)
  if(n>0){date.setUTCDate(date.getUTCDate()+n-1);vals[2]=date.toISOString().slice(0,10)}
 }
}
