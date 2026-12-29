const {chromium}=require('playwright');const fs=require('fs');const L='libs/node_modules/';
const DATES=(process.argv[2]||'2026-12-28,2027-01-09,2027-02-20,2027-04-28,2027-07-17').split(',');
const NIGHTS=[2,4,7],MB=['ENFP','ISTJ','INTP'];
(async()=>{const b=await chromium.launch();const issues=[];let n=0,closedDropped=0;const errs=[];
const ctx=await b.newContext({viewport:{width:390,height:844},reducedMotion:'reduce'});
await ctx.route('**/cdnjs.cloudflare.com/**',r=>{const u=r.request().url();r.fulfill({body:fs.readFileSync(u.includes('d3')?L+'d3/dist/d3.min.js':L+'topojson/dist/topojson.min.js'),contentType:'application/javascript'})});
await ctx.route('**/fonts.g*/**',r=>r.abort());
const p=await ctx.newPage();p.setDefaultTimeout(8000);let cur='';p.on('pageerror',e=>errs.push(cur+': '+e.message));
await p.goto('http://localhost:8768/index.html#plan',{waitUntil:'load'});await p.waitForTimeout(500);
const cities=await p.$$eval('#p_quick button',x=>x.map(e=>e.dataset.id));
const only=process.argv[3]?process.argv[3].split(','):cities;
for(const city of cities.filter(c=>only.includes(c)))for(const nights of NIGHTS)for(const mb of MB){const date=DATES[n%DATES.length];n++;cur=[city,nights,mb,date].join(' ');
 try{
 await p.evaluate(()=>{try{localStorage.clear()}catch(e){}});await p.reload({waitUntil:'load'});await p.waitForTimeout(250);
 await p.click(`#p_quick button[data-id="${city}"]`);
 let c=+(/(\d+)박/.exec(await p.textContent('#p_nights'))||[0,0])[1];while(c<nights){await p.click('#p_plus');c++}while(c>nights){await p.click('#p_minus');c--}
 for(const ch of mb)await p.click(`#p_mb button[data-c="${ch}"]`);await p.click('#p_mbGo');await p.waitForTimeout(150);
 await p.fill('#p_date',date);await p.dispatchEvent('#p_date','change');await p.waitForTimeout(250);
 const r=await p.evaluate(()=>({note:document.querySelector('#p_dateNote').textContent,over:document.documentElement.scrollWidth>innerWidth,
  days:[...document.querySelectorAll('#p_days section.card')].map(s=>({h:s.querySelector('h2 span').textContent,items:[...s.querySelectorAll('.its li:not(.leg):not(.free):not(.empty)')].map(li=>{const x=li.querySelector('.x');if(!x)return null;const t=x.cloneNode(true);t.querySelectorAll('small,.tip,.hrs,.num').forEach(n=>n.remove());return {t:(li.querySelector('.slot b')||{}).textContent||'',name:t.textContent.trim(),cz:!!li.querySelector('.cz'),hw:[...li.querySelectorAll('.hw')].map(e=>e.textContent.trim()).join(';'),num:!!li.querySelector('.num')}}).filter(Boolean),legs:[...s.querySelectorAll('.its li.leg .lg')].map(e=>e.textContent.replace(/\s+/g,' ').trim())}))}));
 const bad=m=>issues.push(cur+' | '+m);
 if(r.over)bad('가로 넘침');if(r.days.length!==nights+1)bad('일차 수 '+r.days.length);
 if(/뺀 곳/.test(r.note))closedDropped++;
 const seen={};
 r.days.forEach((d,di)=>{if(!d.items.length)bad((di+1)+'일차 비어 있음');
  if(di>0&&di<nights&&d.items.filter(i=>i.num).length===0)bad((di+1)+'일차에 장소 없음: '+d.items.map(i=>i.name).join('/'));
  let prev=-1;d.items.forEach(i=>{const m=/(\d+):(\d+)/.exec(i.t);if(!m){bad((di+1)+'일차 시간 없음 '+i.name);return}const v=+m[1]*60+ +m[2];if(v<prev)bad((di+1)+'일차 시간 역순 '+i.name+' '+i.t);prev=v;if(v>=23*60||v<6*60)bad((di+1)+'일차 '+i.t+' '+i.name);
   if(i.cz)bad((di+1)+'일차 쉬는 날인데 들어감: '+i.name);if(i.hw)bad((di+1)+'일차 '+i.name+' 시간 경고: '+i.hw.slice(0,60));
   if(i.num){if(seen[i.name])bad('중복 '+i.name+' ('+seen[i.name]+'일차, '+(di+1)+'일차)');seen[i.name]=di+1}});
  d.legs.forEach(l=>{if(/NaN|undefined|null/.test(l))bad((di+1)+'일차 이동 표시 이상: '+l.slice(0,60));const h=/약 (\d+)시간/.exec(l);if(h&&+h[1]>=4&&!/당일치기|돌아오기/.test(d.items.map(i=>i.name).join()+l))bad((di+1)+'일차 긴 이동: '+l.slice(0,70))})});
 }catch(e){issues.push(cur+' | 실행 실패 '+e.message.split('\n')[0])}}
console.log('combos',n,'| 쉬는 곳 빠진 조합',closedDropped,'| issues',issues.length,'| page errors',errs.length);
const g={};issues.forEach(i=>{const k=i.split(' | ')[1].replace(/\d+일차/g,'N일차');(g[k]=g[k]||[]).push(i.split(' | ')[0])});
Object.entries(g).sort((a,b)=>b[1].length-a[1].length).forEach(([k,v])=>console.log(' '+v.length+'× '+k+'  ← '+v.slice(0,3).join(', ')));
errs.slice(0,5).forEach(e=>console.log('ERR',e));fs.writeFileSync('audit2.json',JSON.stringify({issues,errs},null,1));await b.close()})();
