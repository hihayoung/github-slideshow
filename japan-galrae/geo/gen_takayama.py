import sys;sys.argv=['route.py']
exec(open('route.py').read().split("if __name__=='__main__'")[0])
import collections
s=open(APP+'index.html',encoding='utf-8').read()
i=s.index('const GEO=');GEOALL=json.JSONDecoder().raw_decode(s[i+10:])[0]['takayama'];old=GEOALL['p'];TRIP=GEOALL['trip']
i=s.index('const NS=');NSOLD=json.JSONDecoder().raw_decode(s[i+9:])[0]['takayama']
NEW={'나카바시 (붉은 다리)':[36.14001,137.259204],'진야마에 아침시장':[36.1399,137.2579],'다카야마 쇼와관':[36.144055,137.260023],'히다 고쿠분지':[36.143501,137.253842],'구사카베 민예관':[36.146435,137.258459],
 '요시지마 가문 주택':[36.14664,137.258433],'사쿠라야마 하치만구':[36.148258,137.260541],'다카야마 마을 박물관':[36.142156,137.261282],'히가시야마 절 거리':[36.144718,137.263871],'시로야마 공원':[36.137394,137.264258],'후나사카 주조':[36.140712,137.259657]}
NEW={k:[round(v[0],5),round(v[1],5)] for k,v in NEW.items()};ALL=dict(old);ALL.update(NEW)
SATO='히다 민속촌';BC=(137.25195,36.14135);STOP=(137.2366,36.1320);A='高山濃飛バスセンター';B='飛騨の里'
carmin=lambda m:round(7+m/500) if m<=6500 else round(20+(m-6500)/1000)
BUS=car(BC,STOP)
def calc(a,b):
    p=(ALL[a][1],ALL[a][0]);q=(ALL[b][1],ALL[b][0]);w=walk(p,q);wmin=max(5,round(w['m']/75/5)*5);c=car(p,q)
    if SATO not in (a,b):return ('w',wmin,w,None,c)
    up=b==SATO;o=p if up else q
    w1=walk(o,BC) if up else walk(BC,o);w2=walk(STOP,q) if up else walk(p,STOP)
    bl=dict(t='r',ln='路線バス',a=A if up else B,b=B if up else A,c=BUS['c'] if up else BUS['c'][::-1],m=BUS['m'],min=9)
    l1=dict(t='w',c=w1['c'],st=w1['st'],m=w1['m']);l2=dict(t='w',c=w2['c'],st=w2['st'],m=w2['m'])
    raw=(w1['m']+w2['m'])/75+9+10          # Sarubobo bus: 9 min ride, two buses an hour
    if w['m']/75<=raw:return ('w',wmin,w,None,c)
    X=dict(legs=[l1,bl,l2] if up else [l2,bl,l1],lines=['路線バス'],a=bl['a'],b=bl['b'],sll=bl['c'][0])
    return ('t',math.ceil(raw/5)*5,w,X,c)
def hav(a,b):
    R=6371000;r=math.pi/180;dl=(b[0]-a[0])*r;dn=(b[1]-a[1])*r;h=math.sin(dl/2)**2+math.cos(a[0]*r)*math.cos(b[0]*r)*math.sin(dn/2)**2;return 2*R*math.asin(math.sqrt(h))
NS={};NSA={};SLL={};NAV={};ALT={}
for a in ALL:
    for b in ALL:
        if a==b or a in TRIP or b in TRIP:continue
        k=a+'|'+b
        if k in NSOLD:continue
        mode,mn,w,x,c=calc(a,b)
        if mode=='w':NS[k]=['w',mn,w['m']];NAV[k]={'legs':[{'t':'w','c':w['c'],'st':w['st'],'m':w['m']}]}
        else:NS[k]=['t',mn,int(round(hav(ALL[a],ALL[b]))),x['lines'],x['a'],x['b']];NAV[k]={'legs':x['legs']};SLL[k]=[round(x['sll'][0],5),round(x['sll'][1],5)]
        alt={'car':{'c':c['c'],'m':c['m']}};wa=0
        if w['m']<=4500:alt['walk']={'c':w['c'],'st':w['st'],'m':w['m']};wa=math.ceil(w['m']/75)
        ALT[k]=alt;NSA[k]=[carmin(c['m']),c['m'],wa,w['m'] if wa else 0]
json.dump(dict(NEW=NEW,NS=NS,NSA=NSA,SLL=SLL,NAV=NAV,ALT=ALT),open('takayama_new.json','w'),ensure_ascii=False)
print(len(NS),'pairs',collections.Counter(v[0] for v in NS.values()),'bus leg m',BUS['m'])
d=[]
for k,v in NSOLD.items():
    a,b=k.split('|')
    if a in TRIP or b in TRIP or a not in ALL:continue
    mode,mn,w,x,c=calc(a,b);d.append((k,v[1],v[2],mn,w['m']))
print('existing vs now',[(k,o,om,n,nm) for k,o,om,n,nm in d if abs(o-n)>5 or abs(om-nm)>250])
for a in list(NEW)+[SATO]:
    print('##',a,' / '.join(f"{b[:8]} {NS[a+'|'+b][1]}분{'(버스)' if NS[a+'|'+b][0]=='t' else ''} {NS[a+'|'+b][2]}m" for b in ALL if b!=a and b not in TRIP and a+'|'+b in NS))
