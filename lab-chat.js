const labState=new WeakMap()
function openLab(q='帮我撰写一份检测报告'){
 if(busy)return toast('请等待当前任务完成')
 if(liveHistory.length)freshTask()
 const turn={q,a:'请选择设备并核对读数，确认后即可生成报告初稿。',lab:true}
 liveHistory.push(turn);keepSession();goChat()
}
function labRequest(q){
 return /智能报告撰写|(?:检测|检验|电能表|电压表|温度记录仪|仪器|设备).{0,10}报告/.test(q)&&!/初审|审核|报销|用印|差旅/.test(q)
}
function labChat(q){
 const frame=$('#labFrame')
 if(!frame||!frame.dataset.ready)return toast('记录表正在加载')
 $('#prompt').value=''
 const turn={q,a:'',lab:true}
 liveHistory.push(turn)
 const row=document.createElement('div');row.className='bubble';row.textContent=q
 const reply=document.createElement('div');reply.className='answer'
 const card=frame.parentElement
 reply.append(card.querySelector('span'))
 card.before(reply,row)
 card.prepend(document.createElement('span'))
 frame.contentWindow.postMessage({cmd:'ask',q},'*')
 keepSession()
}
function mountLab(){
 const frame=$('#labFrame')
 if(!frame)return
 frame.srcdoc=new TextDecoder().decode(Uint8Array.from(atob('LAB_DEMO_BASE64'),c=>c.charCodeAt(0)))
 $('#prompt').placeholder='例如：选择电压表、测点3改为10.01、生成报告'
}
window.addEventListener('message',e=>{
 const frame=$('#labFrame')
 if(!frame||e.source!==frame.contentWindow||!e.data)return
 const data=e.data
 if(data.cmd==='ready'){
  frame.dataset.ready='yes'
  e.source.postMessage({cmd:'restore',state:labState.get(liveHistory),q:liveHistory[0].q},'*')
 }else if(data.cmd==='state'){
  labState.set(liveHistory,data.state)
  if(data.reply){
   liveHistory.at(-1).a=data.reply
   frame.parentElement.querySelector('span').textContent=data.reply
   frame.parentElement.scrollIntoView({block:'start'})
  }
  frame.style.height=Math.min(3200,data.height+6)+'px'
 }
})
