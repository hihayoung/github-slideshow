const HOLC={};function hols(y){if(HOLC[y])return HOLC[y];const B=new Set(),ad=(m,d)=>B.add(m*100+d),nm=(m,n)=>1+((8-new Date(y,m-1,1).getDay())%7)+(n-1)*7,eq=b=>Math.floor(b+0.242194*(y-1980)-Math.floor((y-1980)/4)),key=u=>(u.getMonth()+1)*100+u.getDate(),nx=(u,n)=>new Date(u.getFullYear(),u.getMonth(),u.getDate()+n);
  ad(1,1);ad(1,nm(1,2));ad(2,11);ad(2,23);ad(3,eq(20.8431));ad(4,29);ad(5,3);ad(5,4);ad(5,5);ad(7,nm(7,3));ad(8,11);ad(9,nm(9,3));ad(9,eq(23.2488));ad(10,nm(10,2));ad(11,3);ad(11,23);
  const S=new Set(B);[...B].sort((a,b)=>a-b).forEach(k=>{const d=new Date(y,Math.floor(k/100)-1,k%100);if(d.getDay()===0){let u=nx(d,1);while(S.has(key(u)))u=nx(u,1);S.add(key(u))}const m=nx(d,1);if(B.has(key(nx(d,2)))&&!S.has(key(m))&&m.getDay()!==0)S.add(key(m))});
  return HOLC[y]=S}
const isHol=t=>hols(t.getFullYear()).has((t.getMonth()+1)*100+t.getDate());
const SHF=new Set(["도요타 산업기술기념관","나고야항 수족관","지브리 파크","21세기 미술관","스즈키 다이세쓰관","간나와 온천 마을 (지옥찜 요리)","다케가와라 온천","마루야마 동물원"]);
function clOn(x,di){const t=dayDate(di);if(!t)return null;const k=CLD[x]?x:keyOf(x),R=CLD[k];if(!R)return null;if(!SHF.has(k))return clRaw(R,t,0);const fx=clRaw(R,t,-1);if(fx)return fx;if(isHol(t))return null;
  for(let n=0;n<7;n++){const u=new Date(t.getFullYear(),t.getMonth(),t.getDate()-n);if(n&&!isHol(u))break;const c=clRaw(R,u,1);if(c)return n?"쉬는 날이 공휴일이라 이날로 밀려서 쉬어":c}return null}
