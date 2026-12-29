const {chromium}=require('playwright');const fs=require('fs');const L='libs/node_modules/';
const W=(process.argv[2]||'360,390,430').split(',').map(Number);
(async()=>{const b=await chromium.launch();const out=[];
for(const w of W){const errs=[];
 const ctx=await b.newContext({viewport:{width:w,height:800},reducedMotion:'reduce',deviceScaleFactor:1});const p=await ctx.newPage();p.setDefaultTimeout(8000);p.on('pageerror',e=>errs.push(e.message));
 await p.route('**/cdnjs.cloudflare.com/**',r=>{const u=r.request().url();r.fulfill({body:fs.readFileSync(u.includes('d3')?L+'d3/dist/d3.min.js':L+'topojson/dist/topojson.min.js'),contentType:'application/javascript'})});
 await p.route('**/fonts.g*/**',r=>r.abort());
 await p.goto('http://localhost:8768/index.html#home',{waitUntil:'load'});await p.waitForTimeout(500);
 const audit=async(tag)=>{const r=await p.evaluate(()=>{
   const vw=innerWidth,res={over:document.documentElement.scrollWidth>vw,off:[],clip:[],small:[],tiny:[]};
   const vis=e=>{const r=e.getBoundingClientRect();if(!r.width||!r.height)return null;const s=getComputedStyle(e);if(s.visibility==='hidden'||s.display==='none'||+s.opacity===0)return null;for(let a=e;a;a=a.parentElement){if(a.hidden)return null}return r};
   const name=e=>(e.id?'#'+e.id:(e.className&&typeof e.className==='string'?'.'+e.className.split(' ')[0]:e.tagName.toLowerCase()))+' "'+(e.textContent||e.getAttribute('aria-label')||'').trim().replace(/\s+/g,' ').slice(0,22)+'"';
   const view=document.querySelector('section.view:not([hidden])');
   const inScroll=e=>{for(let a=e.parentElement;a&&a!==document.body;a=a.parentElement){const s=getComputedStyle(a);if(/(auto|scroll|hidden)/.test(s.overflowX)&&a.scrollWidth>a.clientWidth+1)return true;if(a.tagName==='svg'||a.tagName==='SVG')return true}return false};
   for(const e of [view,document.querySelector('.tabs'),document.querySelector('.appbar')])if(e)for(const x of e.querySelectorAll('*')){if(x.closest('svg')&&x.tagName.toLowerCase()!=='svg')continue;const r=vis(x);if(!r)continue;
     if((r.right>vw+1||r.left<-1)&&!inScroll(x))res.off.push(name(x)+' L'+Math.round(r.left)+' R'+Math.round(r.right));
     const s=getComputedStyle(x);
     if(x.children.length===0&&x.textContent.trim()&&x.scrollWidth>x.clientWidth+1&&s.overflowX!=='visible'&&!/auto|scroll/.test(s.overflowX))res.clip.push(name(x)+' '+x.clientWidth+'<'+x.scrollWidth);
     if(/^(BUTTON|A|SELECT|INPUT|SUMMARY)$/.test(x.tagName)&&x.type!=='hidden'){if(r.height<32||r.width<32)res.small.push(name(x)+' '+Math.round(r.width)+'x'+Math.round(r.height))}
     if(x.children.length===0&&x.textContent.trim()&&parseFloat(s.fontSize)<11.5)res.tiny.push(name(x)+' '+s.fontSize)}
   const u=a=>{const m={};a.forEach(x=>{const k=x.replace(/"[^"]*"/,'').replace(/\d+/g,'#');(m[k]=m[k]||[]).push(x)});return Object.values(m).map(v=>v[0]+(v.length>1?' ×'+v.length:''))};
   return {over:res.over,off:u(res.off),clip:u(res.clip),small:u(res.small),tiny:u(res.tiny)}});
  out.push({w,tag,...r});await p.screenshot({path:`shots/${w}_${tag}.png`,fullPage:true}).catch(()=>{})};
 const go=async h=>{await p.evaluate(x=>{location.hash=x},h);await p.waitForTimeout(500);await p.evaluate(()=>scrollTo(0,0))};
 await audit('home');
 await go('where');await audit('where_start');await p.click('#q_go');await p.waitForTimeout(200);await audit('where_quiz');
 for(let i=0;i<7;i++){await p.click('#q_opts .opt >> nth=0');await p.waitForTimeout(120)}await p.waitForTimeout(900);await audit('where_result');
 await go('plan');await audit('plan_demo');
 await p.click('#p_quick button[data-id="sapporo"]');for(let i=0;i<2;i++)await p.click('#p_plus');await p.click('#p_mbGo');await p.waitForTimeout(300);
 await p.fill('#p_date','2027-01-09');await p.dispatchEvent('#p_date','change');await p.waitForTimeout(300);
 await p.click('#p_sugD summary').catch(()=>{});await audit('plan_sapporo');
 await p.click('.maptg >> nth=1');await p.waitForTimeout(2500);await p.locator('.dmap:visible').first().scrollIntoViewIfNeeded().catch(()=>{});await audit('plan_map');
 await p.locator('.dmap:visible').first().screenshot({path:`shots/${w}_plan_mapclose.png`}).catch(()=>{});
 await p.click('.hbtn >> nth=0').catch(()=>{});await p.fill('.hpan input[type=search]','호텔').catch(()=>{});await p.waitForTimeout(900);await audit('plan_hotel');
 await p.click('#p_cardGo').catch(()=>{});await p.waitForTimeout(1500);
 await go('pack');await audit('pack');await p.click('#k_sum').catch(()=>{});await p.waitForTimeout(200);await audit('pack_toggled');
 await go('split');await audit('split');
 await go('map');await p.waitForTimeout(1200);await p.click('#m_regions button >> nth=0');await p.click('#m_regions button >> nth=12');await p.click('#m_make');await p.waitForTimeout(1500);await audit('map47');
 out.push({w,tag:'ERRS',errs});await ctx.close()}
fs.writeFileSync('phone.json',JSON.stringify(out,null,1));
for(const o of out){if(o.tag==='ERRS'){console.log(o.w,'errs',o.errs);continue}const l=[];if(o.over)l.push('OVERFLOW');for(const k of ['off','clip','small','tiny'])if(o[k].length)l.push(k+': '+o[k].join(' | '));if(l.length)console.log(o.w,o.tag,'\n   '+l.join('\n   '))}
await b.close()})();
