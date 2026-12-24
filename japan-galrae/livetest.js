const {chromium}=require('playwright');const fs=require('fs');const L='libs/node_modules/';
(async()=>{const b=await chromium.launch();const errs=[];
const run=async(city,n,mb,date,shot)=>{
  const ctx=await b.newContext({viewport:{width:390,height:844},reducedMotion:'reduce'});const p=await ctx.newPage();p.setDefaultTimeout(8000);p.on('pageerror',e=>errs.push(city+': '+e.message));
  await p.route('**/cdnjs.cloudflare.com/**',r=>{const u=r.request().url();r.fulfill({body:fs.readFileSync(u.includes('d3')?L+'d3/dist/d3.min.js':L+'topojson/dist/topojson.min.js'),contentType:'application/javascript'})});
  await p.route('**/fonts.g*/**',r=>r.abort());
  await p.goto('http://localhost:8768/index.html#plan',{waitUntil:'load'});await p.waitForTimeout(500);
  console.log('=== '+[city,n,mb,date].join(' '),'| plan visible:',await p.isVisible('#v_plan'),'| demo items:',await p.$$eval('#p_days .its li .x',x=>x.length));
  await p.click(`#p_quick button[data-id="${city}"]`);
  let cur=+(/(\d+)박/.exec(await p.textContent('#p_nights'))||[0,0])[1];while(cur<n){await p.click('#p_plus');cur++}while(cur>n){await p.click('#p_minus');cur--}
  for(const c of mb)await p.click(`#p_mb button[data-c="${c}"]`);await p.click('#p_mbGo');await p.waitForTimeout(300);
  await p.fill('#p_date',date);await p.dispatchEvent('#p_date','change');await p.waitForTimeout(400);
  console.log('note:',await p.textContent('#p_dateNote'));
  const rows=await p.evaluate(()=>[...document.querySelectorAll('#p_days section.card')].map(s=>s.querySelector('h2 span').textContent+' | '+[...s.querySelectorAll('.its li:not(.leg):not(.free):not(.empty) .x')].map(x=>{const cz=x.querySelector('.cz');const t=x.cloneNode(true);t.querySelectorAll('small,.tip,.hrs,.num').forEach(n=>n.remove());return t.textContent.trim()+(cz?' [쉼: '+cz.textContent+']':'')}).join(' / ')));
  rows.forEach(r=>console.log('  '+r));
  console.log('overflow',await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth));
  if(shot){await p.locator('#p_days section.card >> nth=2').scrollIntoViewIfNeeded();await p.screenshot({path:shot})}
  for(const h of ['home','where','pack','split','map']){await p.evaluate(x=>{location.hash=x},h);await p.waitForTimeout(250);if(!await p.isVisible('#v_'+h))console.log('TAB NOT VISIBLE',h)}
  await ctx.close()};
await run('kanazawa',3,'ISTJ','2027-01-10','live_kanazawa.png');
await run('nagoya',3,'ISTJ','2027-02-21');
await run('sapporo',5,'ENFP','2026-12-28');
console.log('errs',errs);await b.close()})();
