const {chromium}=require('playwright-core'),assert=require('node:assert/strict')
;(async()=>{
const browser=await chromium.launch({channel:'chrome'})
try{
const p=await browser.newPage(),errors=[],network=[]
p.setDefaultTimeout(3500)
p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>network.push(r.url()))
await p.goto(process.argv[2]||'file://'+process.cwd()+'/lab.html',{timeout:25000})
for(let t=0;t<3;t++){
 await p.selectOption('#type',String(t))
 for(let i=0;i<4;i++){
  await p.locator('nav button').nth(i).click()
  if(i===3){
   await p.click('#entry button')
   assert.equal(await p.isVisible('#draft'),false)
   await p.locator('#readings input').nth(2).fill(['5','10','20'][t])
  }
  await p.click('#entry button')
  await p.waitForSelector('#draft textarea')
  assert.match(await p.inputValue('#draft textarea'),[/均未超出/,/接近参考/,/超出参考/,/均未超出/][i])
 }
}
await p.fill('#draft textarea','虚构样例，人工备注')
await p.emulateMedia({media:'print'})
assert(await p.isVisible('.printonly'))
await p.pdf({path:'.install/lab.pdf',format:'A4',printBackground:true})
await p.emulateMedia({media:'screen'})
await p.click('#edit')
await p.locator('#readings input').nth(2).fill('20.5')
await p.click('#entry button')
assert.match(await p.inputValue('#draft textarea'),/接近参考/)
await p.click('#blank');assert.equal(await p.locator('#meta input').first().inputValue(),'')
await p.setViewportSize({width:390,height:844})
assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
assert.deepEqual(errors,[]);assert.equal(network.length,1)
console.log('12 cases, required values, edit, exact limit, print, blank form, mobile and network isolation OK')
}finally{await browser.close()}
})().catch(e=>{console.error(e.message.slice(0,300));process.exitCode=1})
