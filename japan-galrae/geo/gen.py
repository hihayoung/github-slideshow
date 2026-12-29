import sys;sys.argv=['route.py']
exec(open('route.py').read().split("if __name__=='__main__'")[0])
s=open(APP+'index.html',encoding='utf-8').read()
i=s.index('const GEO=');old=json.JSONDecoder().raw_decode(s[i+10:])[0]['tokyo']['p']
NEW={'아메요코 시장':[35.71002,139.77454],'야나카 상점가':[35.72744,139.76669],'신주쿠 교엔':[35.68832,139.7088],'시부야 스카이':[35.65829,139.70226],
 '팀랩 플래닛 (도요스)':[35.64938,139.78973],'고쿄 히가시교엔':[35.6859,139.76008],'도쿄역 마루노우치':[35.68158,139.76602],'아키하바라':[35.69917,139.77263],
 '롯폰기 힐스':[35.66046,139.72928],'도쿄 타워':[35.65845,139.74554]}
# check the Yanaka point against the street that carries the name
for u,v,d in G.edges(data=True):
    if '谷中' in d['nm'] and '銀座' in d['nm']:
        c=d['c'][len(d['c'])//2];print('yanaka street',d['nm'],round(c[1],5),round(c[0],5));break
ALL=dict(old);ALL.update(NEW)
U=set('上野 上野御徒町 上野広小路 御徒町 仲御徒町 湯島'.split())
PREF={'신주쿠':set('新宿 新宿三丁目 新宿西口'.split()),'시부야 스크램블 교차로':{'渋谷'},'시부야 스카이':{'渋谷'},'도쿄역 마루노우치':set('東京 大手町 二重橋前〈丸の内〉'.split()),
 '아키하바라':set('秋葉原 末広町 岩本町'.split()),'우에노 공원':U,'아메요코 시장':U,'긴자':set('銀座 東銀座 銀座一丁目 有楽町 日比谷'.split()),'롯폰기 힐스':{'六本木'}}
rm=lambda m:max(2,round(m/(900 if m>20000 else 650 if m>8000 else 550)))
carmin=lambda m:round(7+m/500) if m<=6500 else round(20+(m-6500)/1000)
def hav(a,b):
    R=6371000;r=math.pi/180;dl=(b[0]-a[0])*r;dn=(b[1]-a[1])*r;h=math.sin(dl/2)**2+math.cos(a[0]*r)*math.cos(b[0]*r)*math.sin(dn/2)**2;return 2*R*math.asin(math.sqrt(h))
NS={};NSA={};SLL={};NAV={};ALT={}
for a in ALL:
    for b in ALL:
        if a==b or (a in old and b in old):continue
        p=(ALL[a][1],ALL[a][0]);q=(ALL[b][1],ALL[b][0]);w=walk(p,q);t=transit(p,q,PREF.get(a),PREF.get(b)) if w['m']>900 else None;k=a+'|'+b
        tmin=None
        if t:
            wk=sum(l['m'] for l in t['legs'] if l['t']=='w')/75;rd=sum(rm(l['m']) for l in t['legs'] if l['t']=='r')
            tmin=math.ceil((wk+rd+6*len(t['lines'])+2)/5)*5
        wmin=max(5,round(w['m']/75/5)*5)
        if t is None or w['m']<=2000 or wmin<=tmin:
            NS[k]=['w',wmin,w['m']];NAV[k]={'legs':[{'t':'w','c':w['c'],'st':w['st'],'m':w['m']}]}
        else:
            NS[k]=['t',tmin,int(round(hav(ALL[a],ALL[b]))),t['lines'],t['a'],t['b']];NAV[k]={'legs':t['legs']};SLL[k]=t['sll']
        c=car(p,q);alt={'car':{'c':c['c'],'m':c['m']}};wa=0
        if w['m']<=4500:alt['walk']={'c':w['c'],'st':w['st'],'m':w['m']};wa=math.ceil(w['m']/75)
        ALT[k]=alt;NSA[k]=[carmin(c['m']),c['m'],wa,w['m'] if wa else 0]
json.dump(dict(NEW=NEW,NS=NS,NSA=NSA,SLL=SLL,NAV=NAV,ALT=ALT),open('tokyo_new.json','w'),ensure_ascii=False)
print(len(NS),'pairs',sum(1 for v in NS.values() if v[0]=='w'),'walk',len(json.dumps(NAV,ensure_ascii=False))//1024,'KB nav',len(json.dumps(ALT,ensure_ascii=False))//1024,'KB alt')
import collections
print(collections.Counter(l for v in NS.values() if v[0]=='t' for l in v[3]).most_common())
print(collections.Counter(len(v[3]) for v in NS.values() if v[0]=='t'))
for a in NEW:
    print('##',a)
    for b in ALL:
        if a==b:continue
        v=NS[a+'|'+b];r=NS[b+'|'+a]
        print('   →',b,':',v[0],v[1],'분',(' '.join(x.replace('東京メトロ','').replace('都営地下鉄','都営') for x in v[3])+f' {v[4]}→{v[5]}') if v[0]=='t' else f'{v[2]}m','| 차',NSA[a+'|'+b][0],'분','' if (r[0],r[1])==(v[0],v[1]) else f'  (반대 {r[0]} {r[1]}분)')
