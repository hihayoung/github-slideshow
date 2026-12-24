const {chromium}=require('playwright');const fs=require('fs');const L='dl/libs/';
(async()=>{const b=await chromium.launch();const errs=[];
const cases=process.argv.slice(2).map(a=>a.split(','));
for(const [city,nights,mbti,date] of cases){
  const ctx=await b.newContext({viewport:{width:390,height:844},reducedMotion:'reduce'});const p=await ctx.newPage();p.setDefaultTimeout(8000);p.on('pageerror',e=>errs.push(String(e)));
  await p.route('**/cdnjs.cloudflare.com/**',r=>{const u=r.request().url();r.fulfill({body:fs.readFileSync(u.includes('d3')?L+'d3/dist/d3.min.js':L+'topojson/dist/topojson.min.js'),contentType:'application/javascript'})});
  await p.goto('http://localhost:8768/index.html#plan',{waitUntil:'networkidle'});await p.waitForTimeout(250);
  await p.click(`#p_quick button[data-id="${city}"]`);
  for(let i=0;i<4;i++){const c=mbti[i];await p.click(`#p_mb button[data-c="${c}"]`)}
  const cur=async()=>parseInt(await p.textContent('#p_nights'));
  while(await cur()<+nights)await p.click('#p_plus');while(await cur()>+nights)await p.click('#p_minus');
  await p.click('#p_mbGo');await p.waitForTimeout(300);
  const dump=async()=>p.evaluate(()=>[...document.querySelectorAll('#p_days section.card')].map(s=>s.querySelector('h2 span').textContent+' | '+[...s.querySelectorAll('.its li:not(.leg):not(.free):not(.empty) .x')].map(x=>{const cz=x.querySelector('.cz');const t=x.cloneNode(true);t.querySelectorAll('small,.tip,.hrs,.num').forEach(n=>n.remove());return t.textContent.trim()+(cz?' [쉼: '+cz.textContent+']':'')}).join(' / ')));
  const before=await dump();
  await p.fill('#p_date',date);await p.dispatchEvent('#p_date','change');await p.waitForTimeout(400);
  const after=await dump();
  console.log('=== '+[city,nights,mbti,date].join(' '));console.log('note:',await p.textContent('#p_dateNote'));console.log('msg:',await p.textContent('#p_msg'));
  after.forEach((l,i)=>console.log((l.replace(/^\d+일차[^|]*/,m=>m)!==before[i]?'* ':'  ')+l));
  const ov=await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth);if(ov)console.log('OVERFLOW');
  const saved=await p.evaluate(()=>JSON.parse(localStorage.getItem('plan-v1')).date);console.log('saved date',saved);
  if(date===cases[0][3]&&city===cases[0][0]){await p.locator('#p_date').scrollIntoViewIfNeeded();await p.screenshot({path:'date_'+city+'.png',fullPage:true})}
  await ctx.close()}
console.log('errs',errs);await b.close()})();
