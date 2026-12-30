import sys;sys.argv=['route.py']
exec(open('route.py').read().split("if __name__=='__main__'")[0])
import collections
s=open(APP+'index.html',encoding='utf-8').read()
i=s.index('const GEO=');GEOALL=json.JSONDecoder().raw_decode(s[i+10:])[0]['hakodate'];old=GEOALL['p'];TRIP=GEOALL['trip']
i=s.index('const NS=');NSOLD=json.JSONDecoder().raw_decode(s[i+9:])[0]['hakodate']
NEW={'구 하코다테구 공회당':[41.765037,140.70892],'하리스토스 정교회':[41.762844,140.712212],'하코다테 메이지칸':[41.766632,140.718792],'세이칸 연락선 기념관 마슈마루':[41.77293,140.721854],
 '다이몬 요코초':[41.772393,140.730001],'하코다테 공원':[41.756306,140.715673],'다치마치 곶':[41.745029,140.721184],'외국인 묘지':[41.7697,140.7005],
 '유노카와 열대식물원':[41.774912,140.790551],'유쿠라 신사':[41.782082,140.791015],'야치가시라 온천':[41.751695,140.714223]}
NEW={k:[round(v[0],5),round(v[1],5)] for k,v in NEW.items()};ALL=dict(old);ALL.update(NEW)
YAKEI='하코다테산 야경';BASE=(140.714177,41.76092);TOP=(140.704913,41.759235);RW='函館山ロープウェイ'
SKIP=set(TRIP)|{'트라피스틴 수도원'}          # outside the downloaded area; the app keeps its own fallback for these
TRUNK=set(LN['函館市電']['seq'])
tram=lambda m:max(2,round(m/200))
carmin=lambda m:round(7+m/500) if m<=6500 else round(20+(m-6500)/1000)
def hav(a,b):
    R=6371000;r=math.pi/180;dl=(b[0]-a[0])*r;dn=(b[1]-a[1])*r;h=math.sin(dl/2)**2+math.cos(a[0]*r)*math.cos(b[0]*r)*math.sin(dn/2)**2;return 2*R*math.asin(math.sqrt(h))
def base(p,q):
    w=walk(p,q);wmin=max(5,round(w['m']/75/5)*5);c=car(p,q)
    if w['m']<=1500:return ('w',wmin,w,None,c)
    t=transit(p,q)
    if not t:return ('w',wmin,w,None,c)
    for l in t['legs']:
        if l['t']=='r':
            l['min']=tram(l['m'])
            if l['a'] in TRUNK and l['b'] in TRUNK:l['ln']='函館市電'
    t['lines']=[l['ln'] for l in t['legs'] if l['t']=='r']
    wk=sum(l['m'] for l in t['legs'] if l['t']=='w')/75;rd=sum(l['min'] for l in t['legs'] if l['t']=='r');t['raw']=wk+rd+6*len(t['lines'])+2;t['tm']=math.ceil(t['raw']/5)*5
    if w['m']/75<=t['raw']:return ('w',wmin,w,None,c)
    return ('t',t['tm'],w,t,c)
def calc(a,b):
    pa=(ALL[a][1],ALL[a][0]);pb=(ALL[b][1],ALL[b][0])
    if YAKEI not in (a,b):return base(pa,pb)
    up=b==YAKEI;o=pa if up else pb
    mode,mn,w,x,c=base(o,BASE) if up else base(BASE,o)
    rleg=dict(t='r',ln=RW,a='山麓駅' if up else '山頂駅',b='山頂駅' if up else '山麓駅',c=[[BASE[1],BASE[0]],[TOP[1],TOP[0]]][::1 if up else -1],m=800,min=3)
    legs=[dict(t='w',c=w['c'],st=w['st'],m=w['m'])] if mode=='w' else x['legs']
    raw=(w['m']/75 if mode=='w' else x['raw'])+13       # ropeway runs every 10-15 min; 3 min ride
    lines=([] if mode=='w' else x['lines'])
    X=dict(legs=legs+[rleg] if up else [rleg]+legs,lines=lines+[RW] if up else [RW]+lines,a=(x['a'] if x else '山麓駅') if up else '山頂駅',b='山頂駅' if up else (x['b'] if x else '山麓駅'),sll=(x['sll'] if (x and up) else ([BASE[1],BASE[0]] if up else [TOP[1],TOP[0]])))
    return ('t',math.ceil(raw/5)*5,None,X,c)
NS={};NSA={};SLL={};NAV={};ALT={}
for a in ALL:
    for b in ALL:
        if a==b or a in SKIP or b in SKIP:continue
        k=a+'|'+b
        if a in old and b in old and YAKEI not in (a,b):continue
        mode,mn,w,x,c=calc(a,b)
        if mode=='w':NS[k]=['w',mn,w['m']];NAV[k]={'legs':[{'t':'w','c':w['c'],'st':w['st'],'m':w['m']}]}
        else:NS[k]=['t',mn,int(round(hav(ALL[a],ALL[b]))),x['lines'],x['a'],x['b']];NAV[k]={'legs':x['legs']};SLL[k]=[round(x['sll'][0],5),round(x['sll'][1],5)]
        alt={'car':{'c':c['c'],'m':c['m']}};wa=0
        if w and w['m']<=4500:alt['walk']={'c':w['c'],'st':w['st'],'m':w['m']};wa=math.ceil(w['m']/75)
        ALT[k]=alt;NSA[k]=[carmin(c['m'])+(10 if YAKEI in (a,b) else 0),c['m'],wa,w['m'] if wa else 0]
json.dump(dict(NEW=NEW,NS=NS,NSA=NSA,SLL=SLL,NAV=NAV,ALT=ALT),open('hakodate_new.json','w'),ensure_ascii=False)
print(len(NS),'pairs',collections.Counter(v[0] for v in NS.values()),collections.Counter(tuple(v[3]) for v in NS.values() if v[0]=='t').most_common())
same=0;tot=0;d=[]
for k,v in NSOLD.items():
    a,b=k.split('|')
    if a not in ALL or b not in ALL or a in SKIP or b in SKIP:continue
    mode,mn,w,x,c=calc(a,b);tot+=1;ok=mode==v[0] and (mode=='w' or x['lines']==v[3]);same+=ok;d.append(mn-v[1])
    if not ok or abs(mn-v[1])>5:print('  diff',k,'was',v[1],v[3:] if v[0]=='t' else 'w','now',mode,mn,(x['lines'],x['a'],x['b']) if x else '')
print('existing same',same,'/',tot,'mean min diff',round(sum(d)/len(d),1))
for a in list(NEW)+[YAKEI]:
    print('##',a)
    for b in ALL:
        if a==b or b in SKIP:continue
        v=NS[a+'|'+b];print('   →',b,':',v[1],'분',(' + '.join(v[3])+f' {v[4]}→{v[5]}') if v[0]=='t' else f'걷기 {v[2]}m','| 차',NSA[a+'|'+b][0])
print(sorted({l[y] for v in NAV.values() for l in v['legs'] if l['t']=='r' for y in 'ab'}))
