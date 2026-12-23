const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try{
  const p=await browser.newPage()
  let delayed=true
  await p.route('http://localhost:35419/**',r=>{
   if(!r.request().url().includes('/api/'))return r.fulfill({path:'vercel/index.html',contentType:'text/html'})
   if(r.request().postDataJSON().op==='status')return r.fulfill({json:{trial:true,trialNumber:'demo',ai:true}})
   if(!delayed)return r.fulfill({json:{trace:[],officeText:'重试成功'}})
  })
  await p.clock.install()
  await p.goto('http://localhost:35419/#chat')
  const q='我想申请事假，怎么操作？'
  await p.fill('#prompt',q);await p.click('#send')
  await p.locator('.agentPending').waitFor()
  await p.clock.fastForward(8500)
  assert.match(await p.innerText('.agentPending'),/等待/)
  await p.clock.fastForward(23000)
  await p.locator('.answer').waitFor({timeout:3000})
  assert.match(await p.innerText('.answer'),/超时/)
  assert.equal(await p.inputValue('#prompt'),q)
  assert(await p.isEnabled('#send'))
  delayed=false
  await p.click('#send')
  await p.getByText('重试成功',{exact:true}).waitFor({timeout:3000})
  console.log('timeout, preserved input and retry OK')
 }finally{await browser.close()}
})()
