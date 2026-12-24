# stage 17: trip start date -> closed-day rules (avoid in auto plans, warn on manual ones)
import json
p='allin/index.html';s=open(p,encoding='utf-8').read()
def R(a,b,n=1):
    global s
    assert s.count(a)==n,(a[:70],s.count(a));s=s.replace(a,b)
MON="월요일은 쉬는 날이야 (공휴일이면 열고 다음 날 쉬어)"
YE="연말연시에 쉬어"
W3="셋째 수요일은 쉬는 날이야 (공휴일이면 다음 날 쉬어)"
WIN="겨울엔 닫혀 있어"
CLD={
 "니조성":[["r","12-29","12-31",YE]],
 "나고야성":[["r","12-29","01-01",YE]],
 "도요타 산업기술기념관":[["w",[1],MON]],
 "나고야항 수족관":[["w",[1],MON]],
 "지브리 파크":[["w",[2],"화요일은 쉬는 날이야 (공휴일이면 열고 다음 평일에 쉬어)"],["r","12-28","01-03",YE]],
 "21세기 미술관":[["r","12-29","01-01",YE],["w",[1],MON]],
 "스즈키 다이세쓰관":[["r","12-29","01-03",YE],["w",[1],MON]],
 "묘류지 (닌자 절)":[["r","01-01","01-01","1월 1일은 쉬어"]],
 "가미코치 (봄~가을)":[["r","11-16","04-10",WIN+" (11/16~4월 중순)"]],
 "마키시 공설시장":[["r","01-01","01-03",YE],["n",4,0,[1,2,3,4,5,6,7,8,9,10,11],None,"넷째 일요일은 쉬는 날이야"]],
 "텐진 지하상가":[["r","01-01","01-01","1월 1일은 쉬어"]],
 "간나와 온천 마을 (지옥찜 요리)":[["n",3,3,None,None,W3]],
 "다케가와라 온천":[["n",3,3,None,None,W3]],
 "히로시마성":[["r","12-29","12-31",YE]],
 "슈케이엔 정원":[["r","12-29","12-31",YE]],
 "다마모 공원 (다카마쓰성터)":[["r","12-29","12-31",YE]],
 "마쓰야마성":[["n",3,3,[12],None,"12월 셋째 수요일은 대청소로 쉬어"]],
 "니노마루 정원":[["n",3,3,[12],None,"12월 셋째 수요일은 대청소로 쉬어"]],
 "봇짱 열차 타기":[["r","12-30","01-03",YE],["w",[1,2,3,4,5],"평일엔 안 다녀"]],
 "호코쿠지 (대나무 숲)":[["r","12-29","01-03",YE]],
 "트라피스틴 수도원":[["r","12-29","01-02",YE]],
 "구시로 습원 전망대":[["r","12-31","01-03",YE]],
 "와쇼 시장":[["r","01-01","01-04",YE],["w",[0],"일요일은 쉬는 날이야 (임시로 여는 날도 있어)"]],
 "마슈 호수 제1전망대":[["r","12-30","01-01",YE]],
 "가미노코 연못":[["r","11-30","04-15",WIN+" (임도 통행금지, 예년 4월 하순까지)"]],
 "시레토코 5호":[["r","11-15","04-15",WIN+" (11월 상순~4월 하순)"]],
 "시레토코 고개":[["r","12-01","04-15",WIN+" (도로 통행금지, 예년 4월 하순까지)"]],
 "아바시리 감옥 박물관":[["r","12-31","01-01",YE]],
 "아사히야마 동물원 당일치기":[["r","12-30","01-01",YE]],
 "요이치 위스키 증류소 당일치기":[["d","2026-12-23","2027-01-07","연말연시 휴업이야 (12/23~1/7)"],["d","2027-01-18","2027-01-18","1월 정기 휴일이야"],["r","06-11","06-11","설비 점검으로 쉬어"],["n",3,3,[2,3,4,5,6,7,8,9,10,11,12],"2027-02-01","셋째 수요일은 쉬는 날이야"]],
 "평화공원과 원폭자료관":[["r","12-29","12-31","자료관이 연말에 쉬어"]],
 "하우스텐보스 당일치기":[["d","2027-01-12","2027-01-15","휴원 기간이야 (1/12~15)"]],
 "구마모토성":[["r","12-29","12-29","12월 29일은 쉬어"]],
 "삿포로 시계탑":[["r","01-01","01-03",YE]],
 "삿포로 맥주 박물관":[["r","12-31","01-01",YE]],
 "시로이 고이비토 파크":[["d","2027-01-01","2027-01-02","1/1·1/2는 쉬어"]],
 "모이와야마 야경":[["r","12-31","01-01","로프웨이가 12/31·1/1에 쉬어"]],
 "삿포로 TV타워":[["r","01-01","01-01","1월 1일은 쉬어"]],
 "아카렌가 청사":[["r","12-29","01-03",YE]],
 "마루야마 동물원":[["r","12-29","12-31",YE],["n",2,3,None,None,"둘째·넷째 수요일은 쉬는 날이야 (공휴일이면 다음 날 쉬어)"],["n",4,3,None,None,"둘째·넷째 수요일은 쉬는 날이야 (공휴일이면 다음 날 쉬어)"]],
 "오쿠라야마 전망대":[["r","12-31","01-03",YE]],
 "오사카성":[["r","12-28","01-01",YE]],
 "가이유칸 수족관":[["d","2027-01-12","2027-01-13","휴관일이야 (1/12~13)"]],
}
H=json.loads(s[s.index('const HOURS=')+12:s.index('};const hoursOf=')+1])
miss=[k for k in CLD if k not in H];assert not miss,miss
JS='const CLD='+json.dumps(CLD,ensure_ascii=False,separators=(',',':'))+''';
const dayDate=di=>{if(!st||!/^\\d{4}-\\d\\d-\\d\\d$/.test(st.date||""))return null;const a=st.date.split("-").map(Number),t=new Date(a[0],a[1]-1,a[2]+di);return isNaN(t)?null:t};
const DOW="일월화수목금토",dlab=t=>`${t.getMonth()+1}/${t.getDate()}(${DOW[t.getDay()]})`;
function clOn(x,di){const t=dayDate(di),R=t&&(CLD[x]||CLD[keyOf(x)]);if(!R)return null;const md=String(t.getMonth()+1).padStart(2,"0")+"-"+String(t.getDate()).padStart(2,"0"),ymd=t.getFullYear()+"-"+md,w=t.getDay();
  for(const r of R){if(r[0]==="w"&&r[1].includes(w))return r[2];if(r[0]==="r"&&(r[1]<=r[2]?(md>=r[1]&&md<=r[2]):(md>=r[1]||md<=r[2])))return r[3];if(r[0]==="d"&&ymd>=r[1]&&ymd<=r[2])return r[3];
    if(r[0]==="n"&&w===r[2]&&Math.ceil(t.getDate()/7)===r[1]&&(!r[3]||r[3].includes(t.getMonth()+1))&&(!r[4]||ymd>=r[4]))return r[5]}
  return null}
'''
R('const hoursOf=x=>',JS+'const hoursOf=x=>')
R('function hrsHtml(r){const h=hoursOf(r.it.x);if(!h)return"";const bits=[];','function hrsHtml(r,di){const h=hoursOf(r.it.x);if(!h)return"";const cz=clOn(r.it.x,di),bits=[];')
R('return `<span class="hrs">${bad?','return `<span class="hrs">${cz?`<b class="hw cz">${dlab(dayDate(di))} · ${esc(cz)}</b>`:""}${bad&&!cz?')
R('${r.ll?hrsHtml(r):""}','${r.ll?hrsHtml(r,di):""}')
R('<span>${di+1}일차${st.zn','<span>${di+1}일차${dayDate(di)?`<i class="dd">${dlab(dayDate(di))}</i>`:""}${st.zn')
# generator
R('used=new Set(have),days=[],zn=','used=new Set(have),days=[],kept=[],zn=')
R('if(only&&st.days[d].length){days.push(st.days[d]);continue}','if(only&&st.days[d].length){kept[d]=1;days.push(st.days[d]);continue}')
R('  st.days=days;st.zn=zn;st.by=m;if(!only)st.auto=true}','''  const skip=[];if(dayDate(0)){const bad=d=>days[d].filter(it=>clOn(it.x,d)).length,mov=d=>d>=1&&d<st.nights&&!kept[d],hk=d=>{const h=hotOf(d);return h?h.ll.join():""};
    for(let d=1;d<st.nights;d++){if(!mov(d)||!bad(d))continue;
      for(let e=1;e<st.nights;e++){if(e===d||!mov(e)||hk(e)!==hk(d))continue;const b0=bad(d)+bad(e);[days[d],days[e]]=[days[e],days[d]];if(bad(d)+bad(e)<b0){[zn[d],zn[e]]=[zn[e],zn[d]];break}[days[d],days[e]]=[days[e],days[d]]}}
    for(let d=0;d<days.length;d++){if(kept[d]||(d===st.nights&&st.nights>0))continue;
      days[d]=days[d].flatMap(it=>{if(!clOn(it.x,d))return[it];skip.push(it.x);
        if(zn[d]==="근교 하루 코스"&&it.t===0){const i=trips.findIndex(k=>!clOn(k,d));if(i>=0){const k=trips.splice(i,1)[0];used.add(k);return[{t:0,x:k}]}const z2=zones.filter(q=>q.s.some(k=>!clOn(k,d))).sort((p,q)=>(p.seen-q.seen)||q.s.length-p.s.length)[0];if(z2){const o=[];for(let n=0;n<2;n++){const j=z2.s.findIndex(k=>!clOn(k,d));if(j>=0){const k=z2.s.splice(j,1)[0];used.add(k);o.push({t:n?2:0,x:k})}}z2.seen=true;zn[d]=z2.n;return o}zn[d]="";return[{t:0,x:pick(0,d)},{t:2,x:pick(2,d)}]}
        const z=zones.find(q=>q.n===zn[d]),i=z?z.s.findIndex(k=>!clOn(k,d)):-1;if(i>=0){const k=z.s.splice(i,1)[0];used.add(k);return[{t:it.t,x:k}]}
        let a=null;for(let n=0;n<4;n++){a=pick(Math.min(it.t,3),d);if(!clOn(a,d))break}return[{t:it.t,x:a}]})}}
  st.skip=[...new Set(skip)];
  st.days=days;st.zn=zn;st.by=m;if(!only)st.auto=true}''')
# UI
R('    <p class="msg" id="p_msg" role="status"></p>','    <div class="field"><span><label for="p_date">출발 날짜</label> <small>안 넣어도 돼</small></span><div class="daterow"><input type="date" id="p_date"><button type="button" class="ghost" id="p_dateX" hidden>지우기</button></div><p class="hint" id="p_dateNote"></p></div>\n    <p class="msg" id="p_msg" role="status"></p>')
R('$("nights").textContent=`${st.nights}박 ${st.nights+1}일`;\n  $("quick").innerHTML','''$("nights").textContent=`${st.nights}박 ${st.nights+1}일`;
  {const t0=dayDate(0),di=$("date");if(document.activeElement!==di)di.value=t0?st.date:"";$("dateX").hidden=!t0;let n=0;if(t0)st.days.forEach((d,i)=>d.forEach(it=>{if(clOn(it.x,i))n++}));const sk=t0&&st.auto&&Array.isArray(st.skip)?st.skip:[];
   $("dateNote").textContent=t0?`${dlab(t0)} ~ ${dlab(dayDate(st.nights))}`+(sk.length?` · 여행 날짜에 쉬어서 뺀 곳: ${sk.join(", ")}`:"")+(n?` · 쉬는 날에 걸린 곳이 ${n}개 있어 (아래 일정에 표시했어)`:"")+" · 공휴일이나 임시 휴무는 공식 안내에서 확인해":"날짜를 넣으면 쉬는 날인 곳을 피해서 짜고, 일정에 날짜와 요일도 같이 보여줘"}
  $("quick").innerHTML''')
R('$("minus").onclick=()=>{if(st.nights<=0)return;if(!demo&&st.auto)','''const setDate=v=>{st.date=/^\\d{4}-\\d\\d-\\d\\d$/.test(v)?v:"";if(!dayDate(0))st.date="";if(!demo&&st.auto){genPlan();$("msg").textContent=st.date?`${st.by} 스타일로 날짜에 맞춰 다시 짰어`:`${st.by} 스타일로 일정을 다시 짰어`}else{leaveDemo();st.skip=[];$("msg").textContent=""}save();render()};
$("date").onchange=e=>setDate(e.target.value);$("dateX").onclick=()=>{$("date").value="";setDate("")};
$("minus").onclick=()=>{if(st.nights<=0)return;if(!demo&&st.auto)''')
R('st={place:st.place,spot:st.spot,nights:st.nights,days:[]};save();render()};','st={place:st.place,spot:st.spot,nights:st.nights,days:[],date:st.date};save();render()};')
css='''<style id="v72date">
#v_plan{
.daterow{display:flex;gap:8px;align-items:center}
.daterow input{flex:1;min-width:0;min-height:48px;padding:0 12px;border:1px solid var(--line);border-radius:12px;background:var(--card,var(--bg));color:var(--ink);font-size:16px}
.daterow .ghost{flex:none;min-height:44px;padding:0 12px}
.field small{font-weight:400;font-size:12.5px;margin-left:4px}
#p_dateNote{margin:0;font-size:12.5px;line-height:1.5;color:var(--muted)}
.card h2 .dd{font-style:normal;font-weight:500;font-size:13px;color:var(--muted);margin-left:8px;font-family:var(--body);letter-spacing:0}
.its .hrs .cz{display:inline-block;align-self:flex-start;padding:2px 8px;border-radius:6px;background:var(--accent-deep);color:#fff}
}
</style>'''
i=s.index('<style id="v52hotel">');s=s[:i]+css+s[i:]
open(p,'w',encoding='utf-8').write(s);print('postfix17 ok')
