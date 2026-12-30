import sys;sys.argv=['route.py']
exec(open('route.py').read().split("if __name__=='__main__'")[0])
import pyarrow.parquet as pq,collections
from shapely import wkb
s=open(APP+'index.html',encoding='utf-8').read()
i=s.index('const GEO=');GEOALL=json.JSONDecoder().raw_decode(s[i+10:])[0]['kyoto'];old=GEOALL['p']
i=s.index('const NS=');NSOLD=json.JSONDecoder().raw_decode(s[i+9:])[0]['kyoto']
NEW={'야사카 신사':[35.003602,135.778261],'산넨자카·니넨자카':[34.996802,135.781023],'덴류지':[35.015929,135.676995],'도게쓰교':[35.013654,135.677851],'료안지':[35.033463,135.718088],
 '난젠지':[35.011113,135.792512],'헤이안 신궁':[35.016068,135.782896],'산주산겐도':[34.988172,135.771778],'도후쿠지':[34.97661,135.770858],'교토 타워':[34.987552,135.759329]}
NEW={k:[round(v[0],5),round(v[1],5)] for k,v in NEW.items()};ALL=dict(old);ALL.update(NEW)
# bus stops (name -> list of positions)
BS=[]
for x in pq.read_table('kyoto_infra.parquet').to_pylist():
    if x['class']!='bus_stop':continue
    nm=(x['names'] or {}).get('primary') or ''
    if not nm or '送迎' in nm or '観光' in nm or '駐車' in nm:continue
    g=wkb.loads(x['geometry']).centroid;BS.append((nm,(g.x,g.y)))
cnt=collections.Counter(n for n,_ in BS)
def stops(p):
    c=sorted(((M(p,q),n,q) for n,q in BS if cnt[n]>=2),key=lambda t:t[0])   # a real stop has a pole on each side of the road
    return [x for x in c if x[0]<550][:6] or c[:1]
def bus(p,q):
    best=None
    for da,na,pa in stops(p)[:3]:
        for db,nb,pb in stops(q)[:3]:
            if na==nb:continue
            c=car(pa,pb)
            if c['m']<900:continue
            wa=walk(p,pa);wb=walk(pb,q);t=wa['m']/75+8+c['m']/300+wb['m']/75
            if best is None or t<best[0]:best=(t,wa,wb,c,na,nb)
    if not best:return None
    t,wa,wb,c,na,nb=best
    legs=[dict(t='w',c=wa['c'],st=wa['st'],m=wa['m']),dict(t='r',ln='路線バス',a=na,b=nb,c=c['c'],m=c['m']),dict(t='w',c=wb['c'],st=wb['st'],m=wb['m'])]
    return dict(legs=legs,min=math.ceil(t/5)*5,lines=['路線バス'],a=na,b=nb,sll=c['c'][0])
PREF={'교토 타워':{'京都'},'니시키 시장':set('四条 烏丸 京都河原町'.split())}
rm=lambda m:max(2,round(m/(900 if m>20000 else 650 if m>8000 else 550)))
carmin=lambda m:round(7+m/500) if m<=6500 else round(20+(m-6500)/1000)
def hav(a,b):
    R=6371000;r=math.pi/180;dl=(b[0]-a[0])*r;dn=(b[1]-a[1])*r;h=math.sin(dl/2)**2+math.cos(a[0]*r)*math.cos(b[0]*r)*math.sin(dn/2)**2;return 2*R*math.asin(math.sqrt(h))
def calc(a,b):
    p=(ALL[a][1],ALL[a][0]);q=(ALL[b][1],ALL[b][0]);w=walk(p,q);wmin=max(5,round(w['m']/75/5)*5);c=car(p,q)
    if w['m']<=2000:return ('w',wmin,w,None,c)
    t=transit(p,q,PREF.get(a),PREF.get(b));opt=[]
    if t:
        wk=sum(l['m'] for l in t['legs'] if l['t']=='w')/75;rd=sum(rm(l['m']) for l in t['legs'] if l['t']=='r');t['tm']=math.ceil((wk+rd+6*len(t['lines'])+2)/5)*5;opt.append((t['tm']-3,t))
    bu=bus(p,q)
    if bu:bu['tm']=bu['min'];opt.append((bu['tm'],bu))
    if not opt:return ('w',wmin,w,None,c)
    x=min(opt,key=lambda o:o[0])[1]
    if wmin<=x['tm']:return ('w',wmin,w,None,c)
    return ('t',x['tm'],w,x,c)
NS={};NSA={};SLL={};NAV={};ALT={}
for a in ALL:
    for b in ALL:
        if a==b or (a in old and b in old):continue
        k=a+'|'+b;mode,mn,w,x,c=calc(a,b)
        if mode=='w':NS[k]=['w',mn,w['m']];NAV[k]={'legs':[{'t':'w','c':w['c'],'st':w['st'],'m':w['m']}]}
        else:NS[k]=['t',mn,int(round(hav(ALL[a],ALL[b]))),x['lines'],x['a'],x['b']];NAV[k]={'legs':x['legs']};SLL[k]=[x['sll'][0],x['sll'][1]] if x['lines']==['路線バス'] else x['sll']
        alt={'car':{'c':c['c'],'m':c['m']}};wa=0
        if w['m']<=4500:alt['walk']={'c':w['c'],'st':w['st'],'m':w['m']};wa=math.ceil(w['m']/75)
        ALT[k]=alt;NSA[k]=[carmin(c['m']),c['m'],wa,w['m'] if wa else 0]
json.dump(dict(NEW=NEW,NS=NS,NSA=NSA,SLL=SLL,NAV=NAV,ALT=ALT),open('kyoto_new.json','w'),ensure_ascii=False)
print(len(NS),'pairs',collections.Counter(v[0] for v in NS.values()),collections.Counter(l for v in NS.values() if v[0]=='t' for l in v[3]).most_common())
same=0;tot=0;d=[]
for k,v in NSOLD.items():
    a,b=k.split('|');mode,mn,w,x,c=calc(a,b);tot+=1
    ok=mode==v[0] and (mode=='w' or x['lines']==v[3]);same+=ok;d.append(mn-v[1])
    if not ok:print('  diff',k,'was',v[1],v[3:] if v[0]=='t' else 'w','now',mode,mn,(x['lines'],x['a'],x['b']) if x else '')
print('existing same',same,'/',tot,'mean min diff',round(sum(d)/len(d),1))
for a in NEW:
    print('##',a)
    for b in ALL:
        if a==b:continue
        v=NS[a+'|'+b];print('   →',b,':',v[1],'분',(' '.join(x.replace('京都市営地下鉄','').replace('電気鉄道','') for x in v[3])+f' {v[4]}→{v[5]}') if v[0]=='t' else f'걷기 {v[2]}m','| 차',NSA[a+'|'+b][0])
print(sorted({x for v in NS.values() if v[0]=='t' for x in v[4:6]}))
