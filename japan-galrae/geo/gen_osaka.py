import sys;sys.argv=['route.py']
exec(open('route.py').read().split("if __name__=='__main__'")[0])
s=open(APP+'index.html',encoding='utf-8').read()
i=s.index('const GEO=');GEOALL=json.JSONDecoder().raw_decode(s[i+10:])[0]['osaka'];old=GEOALL['p'];TRIP=GEOALL['trip']
i=s.index('const NS=');NSOLD=json.JSONDecoder().raw_decode(s[i+9:])[0]['osaka']
AME=[float(x) for x in (sys.stdin.readline().split() or ['34.67215','135.49830'])]
NEW={'호젠지 요코초':[34.667849,135.502602],'아메리카무라':AME,'난바 야사카 신사':[34.661481,135.496732],'아베노 하루카스':[34.645768,135.514006],'시텐노지':[34.654719,135.516797],
 '나카노시마 (중앙공회당)':[34.69354,135.504008],'덴진바시스지 상점가':[34.700139,135.511599],'오사카 주택박물관':[34.710466,135.511433],'오사카 텐만구':[34.69609,135.512765],'덴포잔 대관람차':[34.656199,135.430973]}
NEW={k:[round(v[0],5),round(v[1],5)] for k,v in NEW.items()}
ALL=dict(old);ALL.update(NEW)
NB=set('なんば 難波 日本橋 心斎橋 四ツ橋 大国町'.split())
PREF={'도톤보리':NB,'구로몬 시장':NB,'난바와 신사이바시':NB,'호젠지 요코초':NB,'아메리카무라':NB,'난바 야사카 신사':NB,'우메다 스카이빌딩':set('大阪 梅田 西梅田 中津 福島'.split()),
 '아베노 하루카스':{'天王寺'},'가이유칸 수족관':{'大阪港'},'덴포잔 대관람차':{'大阪港'},'유니버설 스튜디오 재팬':{'ユニバーサルシティ'}}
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
json.dump(dict(NEW=NEW,NS=NS,NSA=NSA,SLL=SLL,NAV=NAV,ALT=ALT),open('osaka_new.json','w'),ensure_ascii=False)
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
        print('   →',b,':',v[0],v[1],'분',(' '.join(x.replace('Osaka Metro','') for x in v[3])+f' {v[4]}→{v[5]}') if v[0]=='t' else f'{v[2]}m','| 차',NSA[a+'|'+b][0])
print('## USJ →');
for b in NEW:v=NS['유니버설 스튜디오 재팬|'+b];print('   →',b,v[1],v[3:])
