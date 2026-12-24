const fs=require('fs');let st={date:""};const keyOf=x=>x;
const CLD={"지브리 파크":[["w",[2],"화요일 쉼"],["r","12-28","01-03","연말"]],"21세기 미술관":[["r","12-29","01-01","연말"],["w",[1],"월요일 쉼"]],"마루야마 동물원":[["n",2,3,null,null,"수"],["n",4,3,null,null,"수"]],"오사카성":[["r","12-28","01-01","연말"]]};
const dayDate=di=>{if(!st||!/^\d{4}-\d\d-\d\d$/.test(st.date||""))return null;const a=st.date.split("-").map(Number),t=new Date(a[0],a[1]-1,a[2]+di);return isNaN(t)?null:t};
eval(fs.readFileSync(__dirname+'/holidays.js','utf8')+`
function clRaw(R,t,only){const md=String(t.getMonth()+1).padStart(2,"0")+"-"+String(t.getDate()).padStart(2,"0"),ymd=t.getFullYear()+"-"+md,w=t.getDay();
  for(const r of R){if(only&&(r[0]==="w"||r[0]==="n")!==(only>0))continue;if(r[0]==="w"&&r[1].includes(w))return r[2];if(r[0]==="r"&&(r[1]<=r[2]?(md>=r[1]&&md<=r[2]):(md>=r[1]||md<=r[2])))return r[3];if(r[0]==="d"&&ymd>=r[1]&&ymd<=r[2])return r[3];
    if(r[0]==="n"&&w===r[2]&&Math.ceil(t.getDate()/7)===r[1]&&(!r[3]||r[3].includes(t.getMonth()+1))&&(!r[4]||ymd>=r[4]))return r[5]}
  return null}
for(const y of [2026,2027,2028])console.log(y,[...hols(y)].sort((a,b)=>a-b).map(k=>Math.floor(k/100)+"/"+k%100).join(" "));
const T=(x,d)=>{st.date=d;console.log(x,d,"일월화수목금토"[dayDate(0).getDay()],isHol(dayDate(0))?"공휴일":"",'->',clOn(x,0))};
T("21세기 미술관","2027-01-11");T("21세기 미술관","2027-01-12");T("21세기 미술관","2027-01-18");T("21세기 미술관","2027-03-22");T("21세기 미술관","2027-03-23");
T("지브리 파크","2027-02-23");T("지브리 파크","2027-02-24");T("지브리 파크","2026-12-30");T("마루야마 동물원","2027-02-10");T("마루야마 동물원","2027-02-12");T("오사카성","2026-12-31");T("오사카성","2027-01-11");
`);
