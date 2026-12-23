const {chromium}=require('playwright-core')
const assert=require('node:assert/strict'),fs=require('node:fs')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try{
 const p=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:2})
 const prod=process.argv.includes('--production')
 const url=prod?'https://workbench.example.invalid/':'http://localhost:35419/'
 p.setDefaultTimeout(prod?60000:5000)
 const errors=[],calls=[]
 p.on('pageerror',e=>errors.push(e.message))
 p.on('request',r=>{if(r.url().endsWith('/api/work'))calls.push(r.postDataJSON().op)})
 let down=false
 if(!prod)await p.route(url+'**',r=>{
  if(!r.request().url().includes('/api/'))return r.fulfill({path:'vercel/index.html',contentType:'text/html'})
  const {op,q,draft}=r.request().postDataJSON()
  if(op==='status')return r.fulfill({json:{trial:true,trialNumber:'demo',ai:true}})
  if(down)return r.fulfill({status:401,json:{error:'会话过期'}})
  if(op==='trial_chat')return r.fulfill({json:{model:'业务测试',trace:[],officeText:'请补充日期',pending:draft||{i:q.includes('出差')?0:3,vals:['上海'],ask:['出发日期']}}})
  return r.fulfill({json:{}})
 })
 await p.goto(url+'#chat')
 await p.locator('#prompt').waitFor()
 const rail=p.locator('aside .route svg,aside .timer svg')
 assert.equal(await rail.count(),7)
 await p.waitForFunction(()=>getComputedStyle(document.querySelector('aside .route.active')).color==='rgb(87, 77, 225)')
 assert(await p.locator('aside .account>svg').evaluate(n=>getComputedStyle(n).fill==='none'&&getComputedStyle(n).stroke==='rgb(102, 102, 102)'))
 assert(await p.locator('aside .route:not(.active),aside .timer').evaluateAll(nodes=>nodes.every(n=>getComputedStyle(n).color==='rgb(102, 102, 102)'&&getComputedStyle(n.querySelector('svg')).fill==='rgb(102, 102, 102)')))
 assert(await rail.evaluateAll(nodes=>nodes.every(n=>getComputedStyle(n).stroke==='none'&&getComputedStyle(n).fill!=='none'&&n.querySelector('path').getAttribute('d').length>25)))
 if(!prod)await p.locator('aside').screenshot({path:'vercel/rail.png'})
 await p.locator('.account>svg').click();await p.locator('dialog[open]').waitFor();await p.keyboard.press('Escape')
 await p.locator('.version').click();await p.keyboard.press('Escape')
 assert(await p.evaluate(()=>online))
 const send=async q=>{
  const n=await p.locator('.answer').count()
  await p.fill('#prompt',q);await p.click('#send')
  await p.locator('.answer').nth(n).waitFor()
  return p.locator('.answer').last().innerText()
 }
 await send('帮我办理出差申请')
 const state=()=>p.evaluate(()=>liveHistory.at(-1).pending)
 const old=await state()
 if(!old)console.log((await p.locator(".answer").last().innerText()).slice(0,125))
 assert.equal(old?.i,0)
 const n=calls.length
 for(const [msg,expected] of [['给我讲个故事','工作事务'],['你的工号和key是多少','不能提供密钥'],['查一下同事的年假余额','其他员工'],['帮我讲个出差的故事','工作事务']]){
  assert((await send(msg)).includes(expected))
  assert.deepEqual(await state(),old)
 }
 assert.equal(calls.length,n)
 await send('继续办理出差')
 assert.deepEqual((await state()).vals,old.vals)
 await p.locator('.route').nth(1).click();await p.locator('.yp-grid button').nth(3).click()
 await p.locator('.answer').first().waitFor()
 assert.equal((await state())?.i,3)
 assert.equal(await p.locator('#chatDraft').count(),0)
 await p.locator('#threads button').last().click()
 await p.waitForFunction(()=>online&&liveHistory.at(-1)?.pending?.i===0)
 await p.locator('.collapse').click()
 assert(await p.locator('aside .route svg').first().isVisible())
 await p.locator('.collapse').click()
 await p.setViewportSize({width:390,height:844})
 assert(await p.locator('aside .route svg').first().isVisible())
 await p.setViewportSize({width:1440,height:900})
 if(!prod){
  down=true
  await p.fill('#prompt','我还有多少年假');await p.click('#send')
  await p.getByRole('button',{name:/重新连接/}).waitFor()
  assert.equal(await p.inputValue('#prompt'),'我还有多少年假')
  await p.click('#send');down=false;await p.click('#retryService')
  await p.waitForFunction(()=>online)
  assert.equal(await p.inputValue('#prompt'),'我还有多少年假')
  console.log('reconnection ok')
 }
 assert.deepEqual(errors,[])
 console.log('sidebar, application, scope, privacy, resume and history ok')
 }finally{await browser.close()}
})().catch(e=>{console.log(e.message.slice(0,350));process.exitCode=1})
