import sys;sys.argv=['route.py']
exec(open('route.py').read().split("if __name__=='__main__'")[0])
import collections
# Miyajima is an island: keep its walking network too (route.py keeps only the biggest connected part)
_H=nx.Graph((u,v) for u,v,d in G.edges(data=True) if d['w'] is not None)
_N=[n for c in nx.connected_components(_H) if len(c)>150 for n in c];_P=np.array([pos[n] for n in _N])
def snap(p,car=False):
    P,N=(PV,NV) if car else (_P,_N);d=np.hypot((P[:,0]-p[0])*KX,(P[:,1]-p[1])*KY);k=int(np.argmin(d));return N[k],float(d[k])
s=open(APP+'index.html',encoding='utf-8').read()
i=s.index('const GEO=');GEOALL=json.JSONDecoder().raw_decode(s[i+10:])[0]['hiroshima'];old=GEOALL['p'];TRIP=GEOALL['trip']
i=s.index('const NS=');NSOLD=json.JSONDecoder().raw_decode(s[i+9:])[0]['hiroshima']
NEW={'원폭 돔':[34.395466,132.453524],'오리즈루 타워':[34.39567,132.454685],'혼도리 상점가':[34.39382,132.456973],'히로시마 미술관':[34.398621,132.458108],'히로시마 현립미술관':[34.399967,132.466121],
 '히지야마 공원과 현대미술관':[34.386388,132.473331],
 '다이쇼인':[34.291728,132.318577],'센조카쿠와 오층탑':[34.297303,132.320269],'모미지다니 공원':[34.293809,132.325038],'미야지마 수족관':[34.295475,132.315651]}
NEW={k:[round(v[0],5),round(v[1],5)] for k,v in NEW.items()};ALL=dict(old);ALL.update(NEW)
MISEN='미센 로프웨이';ISL={k for k,v in ALL.items() if v[1]<132.34}
PM=(132.3061,34.3107);PI=(132.3212,34.3022);FERRY='宮島フェリー'
SKIP=set(TRIP)|{MISEN}
carmin=lambda m:round(7+m/500) if m<=6500 else round(20+(m-6500)/1000)
def hav(a,b):
    R=6371000;r=math.pi/180;dl=(b[0]-a[0])*r;dn=(b[1]-a[1])*r;h=math.sin(dl/2)**2+math.cos(a[0]*r)*math.cos(b[0]*r)*math.sin(dn/2)**2;return 2*R*math.asin(math.sqrt(h))
def fix(t):
    for l in t['legs']:
        if l['t']=='r':
            if l['ln'].startswith('広島電鉄'):l['ln']='広島電鉄';l['min']=max(2,round(l['m']/180))
            else:l['min']=max(3,round(l['m']/780))
    t['lines']=[l['ln'] for l in t['legs'] if l['t']=='r']
    wk=sum(l['m'] for l in t['legs'] if l['t']=='w')/75;rd=sum(l['min'] for l in t['legs'] if l['t']=='r');t['raw']=wk+rd+6*len(t['lines'])+2
def base(p,q,force=False):
    w=walk(p,q);wmin=max(5,round(w['m']/75/5)*5);c=car(p,q)
    if w['m']<=1500 and not force:return ('w',wmin,w,None,c)
    t=transit(p,q)
    if not t:return ('w',wmin,w,None,c)
    fix(t);t['tm']=math.ceil(t['raw']/5)*5
    if w['m']/75<=t['raw'] and not force:return ('w',wmin,w,None,c)
    return ('t',t['tm'],w,t,c)
def calc(a,b):
    pa=(ALL[a][1],ALL[a][0]);pb=(ALL[b][1],ALL[b][0]);ia=a in ISL;ib=b in ISL
    if ia==ib:
        if ia:w=walk(pa,pb);return ('w',max(5,round(w['m']/75/5)*5),w,None,None)
        return base(pa,pb)
    out=ib;city=pa if out else pb;isl=pb if out else pa
    mode,mn,w0,x,c=base(city,PM,True) if out else base(PM,city,True)
    wi=walk(PI,isl) if out else walk(isl,PI)
    f=dict(t='r',ln=FERRY,a='宮島口' if out else '宮島',b='宮島' if out else '宮島口',c=[[PM[1],PM[0]],[PI[1],PI[0]]][::1 if out else -1],m=1700,min=10)
    li=dict(t='w',c=wi['c'],st=wi['st'],m=wi['m'])
    raw=x['raw']+10+8+wi['m']/75            # ferry: 10 min crossing, about every 15 min
    X=dict(legs=x['legs']+[f,li] if out else [li,f]+x['legs'],lines=x['lines']+[FERRY] if out else [FERRY]+x['lines'],a=x['a'] if out else '宮島',b='宮島' if out else x['b'],sll=x['sll'] if out else [PI[1],PI[0]])
    return ('t',math.ceil(raw/5)*5,None,X,None)
NS={};NSA={};SLL={};NAV={};ALT={}
for a in ALL:
    for b in ALL:
        if a==b or a in SKIP or b in SKIP:continue
        k=a+'|'+b
        if k in NSOLD:continue
        mode,mn,w,x,c=calc(a,b)
        if mode=='w':NS[k]=['w',mn,w['m']];NAV[k]={'legs':[{'t':'w','c':w['c'],'st':w['st'],'m':w['m']}]}
        else:NS[k]=['t',mn,int(round(hav(ALL[a],ALL[b]))),x['lines'],x['a'],x['b']];NAV[k]={'legs':x['legs']};SLL[k]=[round(x['sll'][0],5),round(x['sll'][1],5)]
        if c:
            alt={'car':{'c':c['c'],'m':c['m']}};wa=0
            if w and w['m']<=4500:alt['walk']={'c':w['c'],'st':w['st'],'m':w['m']};wa=math.ceil(w['m']/75)
            ALT[k]=alt;NSA[k]=[carmin(c['m']),c['m'],wa,w['m'] if wa else 0]
        elif mode=='w':                      # on the island: walking only
            ALT[k]={'walk':{'c':w['c'],'st':w['st'],'m':w['m']}};NSA[k]=[0,0,math.ceil(w['m']/75),w['m']]
json.dump(dict(NEW=NEW,NS=NS,NSA=NSA,SLL=SLL,NAV=NAV,ALT=ALT),open('hiroshima_new.json','w'),ensure_ascii=False)
print(len(NS),'pairs',collections.Counter(v[0] for v in NS.values()),collections.Counter(tuple(v[3]) for v in NS.values() if v[0]=='t').most_common())
for k,v in NSOLD.items():
    a,b=k.split('|')
    if a not in ALL or b not in ALL or a in SKIP or b in SKIP:continue
    mode,mn,w,x,c=calc(a,b)
    if mode!=v[0] or abs(mn-v[1])>5:print('  diff',k,'was',v[:2],v[3:] if v[0]=='t' else '','now',mode,mn,(x['lines'],x['a'],x['b']) if x else '')
for a in ['원폭 돔','히로시마 현립미술관','히지야마 공원과 현대미술관','다이쇼인','미야지마 수족관','평화기념공원']:
    print('##',a)
    for b in ALL:
        if a==b or b in SKIP or a+'|'+b not in NS:continue
        v=NS[a+'|'+b];print('   →',b,':',v[1],'분',(' + '.join(v[3])+f' {v[4]}→{v[5]}') if v[0]=='t' else f'걷기 {v[2]}m','| 차',NSA.get(a+'|'+b,['-'])[0])
print(sorted({l[y] for v in NAV.values() for l in v['legs'] if l['t']=='r' for y in 'ab'}))
