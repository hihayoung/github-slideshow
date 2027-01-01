import sys;sys.argv=['route.py']
exec(open('route.py').read().split("if __name__=='__main__'")[0])
s=open(APP+'index.html',encoding='utf-8').read()
i=s.index('const GEO=');GEOALL=json.JSONDecoder().raw_decode(s[i+10:])[0]['nagoya'];old=GEOALL['p'];TRIP=GEOALL['trip']
i=s.index('const NS=');NSOLD=json.JSONDecoder().raw_decode(s[i+9:])[0]['nagoya']
NEW={'노리타케의 숲':[35.179489,136.881293],'시케미치와 엔도지 상점가':[35.175600,136.891800],'미드랜드 스퀘어 전망대':[35.169845,136.885230],'오스 칸논':[35.159807,136.899607],'나고야시 과학관':[35.165100,136.899600],
 '주부전력 미라이 타워':[35.172297,136.908333],'도쿠가와엔과 도쿠가와 미술관':[35.184774,136.932935],'히가시야마 동식물원':[35.158868,136.974132],'히가시야마 스카이타워':[35.156755,136.978847],'가쿠오잔 닛타이지':[35.171576,136.955020],'시로토리 정원':[35.125878,136.900790]}
NEW={k:[round(v[0],5),round(v[1],5)] for k,v in NEW.items()}
ALL=dict(old);ALL.update(NEW)
PREF={}
rm=lambda m:max(2,round(m/(900 if m>20000 else 650 if m>8000 else 550)))
carmin=lambda m:round(7+m/500) if m<=6500 else round(20+(m-6500)/1000)
def hav(a,b):
    R=6371000;r=math.pi/180;dl=(b[0]-a[0])*r;dn=(b[1]-a[1])*r;h=math.sin(dl/2)**2+math.cos(a[0]*r)*math.cos(b[0]*r)*math.sin(dn/2)**2;return 2*R*math.asin(math.sqrt(h))
NS={};NSA={};SLL={};NAV={};ALT={}
def calc(a,b):
    p=(ALL[a][1],ALL[a][0]);q=(ALL[b][1],ALL[b][0]);w=walk(p,q);t=transit(p,q,PREF.get(a),PREF.get(b)) if w['m']>900 else None;tmin=None
    if t:
        wk=sum(l['m'] for l in t['legs'] if l['t']=='w')/75;rd=sum(rm(l['m']) for l in t['legs'] if l['t']=='r');tmin=math.ceil((wk+rd+6*len(t['lines'])+2)/5)*5
    wmin=max(5,round(w['m']/75/5)*5);c=car(p,q)
    return w,t,tmin,wmin,c
for a in ALL:
    for b in ALL:
        if a==b:continue
        k=a+'|'+b
        if a in old and b in old:continue
        if b in TRIP:continue            # trips are reached from the hub only
        w,t,tmin,wmin,c=calc(a,b)
        if t is None or w['m']<=2000 or wmin<=tmin:
            NS[k]=['w',wmin,w['m']];NAV[k]={'legs':[{'t':'w','c':w['c'],'st':w['st'],'m':w['m']}]}
        else:
            NS[k]=['t',tmin,int(round(hav(ALL[a],ALL[b]))),t['lines'],t['a'],t['b']];NAV[k]={'legs':t['legs']};SLL[k]=t['sll']
        alt={'car':{'c':c['c'],'m':c['m']}};wa=0
        if w['m']<=4500 and a not in TRIP:alt['walk']={'c':w['c'],'st':w['st'],'m':w['m']};wa=math.ceil(w['m']/75)
        ALT[k]=alt;NSA[k]=[carmin(c['m']),c['m'],wa,w['m'] if wa else 0]
json.dump(dict(NEW=NEW,NS=NS,NSA=NSA,SLL=SLL,NAV=NAV,ALT=ALT),open('nagoya_new.json','w'),ensure_ascii=False)
import collections
print(len(NS),'pairs',sum(1 for v in NS.values() if v[0]=='w'),'walk',collections.Counter(len(v[3]) for v in NS.values() if v[0]=='t'))
print(collections.Counter(l for v in NS.values() if v[0]=='t' for l in v[3]).most_common())
# regression on existing city pairs
same=0;tot=0
for k,v in NSOLD.items():
    a,b=k.split('|')
    if a not in old or b not in old or a in TRIP or b in TRIP:continue
    w,t,tmin,wmin,c=calc(a,b);tot+=1
    mine=('w',wmin,[]) if (t is None or w['m']<=2000 or wmin<=tmin) else ('t',tmin,t['lines'],t['a'],t['b'])
    ok=mine[0]==v[0] and (v[0]=='w' or mine[2]==v[3]);same+=ok
    if not ok or abs(mine[1]-v[1])>10:print('  diff',k,'was',v[:2],v[3:] if v[0]=='t' else '','now',mine)
print('existing pairs same mode+lines',same,'/',tot)
for a in NEW:
    print('##',a)
    for b in ALL:
        if a==b or b in TRIP:continue
        v=NS[a+'|'+b]
        print('   →',b,':',v[0],v[1],'분',(' '.join(x.replace('名古屋市営地下鉄','') for x in v[3])+f' {v[4]}→{v[5]}') if v[0]=='t' else f'{v[2]}m','| 차',NSA[a+'|'+b][0])
