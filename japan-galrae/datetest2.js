const {chromium}=require('playwright');const fs=require('fs');const L='dl/libs/';
(async()=>{const b=await chromium.launch();const errs=[];
for(const w of [360,390,430]){
  const ctx=await b.newContext({viewport:{width:w,height:844},reducedMotion:'reduce',deviceScaleFactor:w===390?2:1});const p=await ctx.newPage();p.setDefaultTimeout(8000);p.on('pageerror',e=>errs.push(String(e)));
  await p.route('**/cdnjs.cloudflare.com/**',r=>{const u=r.request().url();r.fulfill({body:fs.readFileSync(u.includes('d3')?L+'d3/dist/d3.min.js':L+'topojson/dist/topojson.min.js'),contentType:'application/javascript'})});
  await p.goto('http://localhost:8768/index.html#plan',{waitUntil:'networkidle'});await p.waitForTimeout(250);
  // manual plan: nagoya, add Ghibli by hand on day 2, then set a date making day 2 a Tuesday
  await p.click('#p_quick button[data-id="nagoya"]');
  await p.evaluate(()=>{document.getElementById('p_sugD').open=true});
  await p.selectOption('#p_sugDay',{index:1});
  const chips=await p.$$eval('#p_sug button',B=>B.map(x=>x.textContent));
  const gi=chips.findIndex(t=>t.includes('지브리'));await p.click(`#p_sug button >> nth=${gi}`);
  const ni=(await p.$$eval('#p_sug button',B=>B.map(x=>x.textContent))).findIndex(t=>t.includes('나고야성'));await p.click(`#p_sug button >> nth=${ni}`);
  await p.fill('#p_date','2027-02-08');await p.dispatchEvent('#p_date','change');await p.waitForTimeout(300);
  const cz=await p.$$eval('.cz',n=>n.map(x=>x.textContent));
  console.log(w,'note:',await p.textContent('#p_dateNote'));console.log(w,'cz:',cz,'msg:',JSON.stringify(await p.textContent('#p_msg')));
  console.log(w,'overflow',await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),'dateX hidden',await p.$eval('#p_dateX',e=>e.hidden));
  if(w===390){await p.screenshot({path:'date_390_top.png'});const el=await p.$('.cz');await el.scrollIntoViewIfNeeded();await p.evaluate(()=>scrollBy(0,-200));await p.screenshot({path:'date_390_cz.png'})}
  await p.reload({waitUntil:'networkidle'});await p.waitForTimeout(300);
  console.log(w,'after reload date',await p.inputValue('#p_date'),'cz',(await p.$$('.cz')).length);
  await p.click('#p_dateX');await p.waitForTimeout(200);
  console.log(w,'cleared: cz',(await p.$$('.cz')).length,'dd',(await p.$$('.dd')).length,'note:',await p.textContent('#p_dateNote'),'items',await p.$$eval('#p_days .its li .x',n=>n.length));
  await ctx.close()}
console.log('errs',errs);await b.close()})();
