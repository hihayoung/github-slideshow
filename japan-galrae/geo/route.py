# Router for Tokyo: walking, driving and transit routes between places, in the app's data format.
import pickle,json,math,networkx as nx,numpy as np,sys,itertools,os
CITY=os.environ.get('CITY','tokyo');LATS={'tokyo':35.68,'osaka':34.66,'kyoto':35.0,'hakodate':41.77,'nagasaki':32.75,'takayama':36.14,'nagoya':35.15,'hiroshima':34.37}
APP='/home/user/github-slideshow/japan-galrae/app/'
D=pickle.load(open(CITY+'_graph.pkl','rb'));G=D['G'];pos=D['pos'];LN=pickle.load(open(CITY+'_lines.pkl','rb'))
LAT0=LATS[CITY];KX=111320*math.cos(math.radians(LAT0));KY=110940
def M(a,b):return math.hypot((a[0]-b[0])*KX,(a[1]-b[1])*KY)          # (lon,lat)
ll=lambda p:[round(p[1],5),round(p[0],5)]                              # -> [lat,lon]
wW=lambda u,v,d:d['w'];wV=lambda u,v,d:d['v']
def nodeset(key):
    s=set()
    for u,v,d in G.edges(data=True):
        if d[key] is not None:s.add(u);s.add(v)
    # keep only the biggest connected part so every snap can reach every other
    H=nx.Graph((u,v) for u,v,d in G.edges(data=True) if d[key] is not None)
    big=max(nx.connected_components(H),key=len);return [n for n in s if n in big]
NW=nodeset('w');NV=nodeset('v');PW=np.array([pos[n] for n in NW]);PV=np.array([pos[n] for n in NV])
def snap(p,car=False):
    P,N=(PV,NV) if car else (PW,NW);d=np.hypot((P[:,0]-p[0])*KX,(P[:,1]-p[1])*KY);k=int(np.argmin(d));return N[k],float(d[k])
def simp(c,tol):
    # Douglas-Peucker on (lon,lat) in metres
    if len(c)<3:return c
    keep=[0,len(c)-1];st=[(0,len(c)-1)]
    while st:
        a,b=st.pop();ax,ay=c[a][0]*KX,c[a][1]*KY;bx,by=c[b][0]*KX,c[b][1]*KY;dx,dy=bx-ax,by-ay;L=math.hypot(dx,dy);mx=0;mi=-1
        for i in range(a+1,b):
            px,py=c[i][0]*KX-ax,c[i][1]*KY-ay
            d=abs(px*dy-py*dx)/L if L>0 else math.hypot(px,py)
            if d>mx:mx,mi=d,i
        if mx>tol:keep.append(mi);st+= [(a,mi),(mi,b)]
    return [c[i] for i in sorted(set(keep))]
import re as _re
def clean(n):
    n=(n or '').split(';')[0].strip()
    return '' if _re.search(r'駅|階|改札|出入口|番線|ホーム|エレベーター|エスカレーター|乗り場|降車場|^B?[0-9]+F$|通路|連絡|コンコース|のりば|デッキ$',n) else n
def path_edges(path):
    out=[]
    for u,v in zip(path,path[1:]):
        d=G[u][v];c=d['c'] if d['a']==u else d['c'][::-1];out.append((c,clean(d['nm']),d['m'],d['cl']))
    return out
def bearing(a,b):return math.degrees(math.atan2((b[0]-a[0])*KX,(b[1]-a[1])*KY))
def steps(edges):
    # group edges into instructions: s start, l/r turn, f carry on along a newly named road
    if not edges:return []
    def head(c):                      # direction leaving the start of c (look ~15 m ahead)
        acc=0
        for p,q in zip(c,c[1:]):
            acc+=M(p,q)
            if acc>=15:return bearing(c[0],q)
        return bearing(c[0],c[-1])
    def tail(c):
        acc=0;r=c[::-1]
        for p,q in zip(r,r[1:]):
            acc+=M(p,q)
            if acc>=15:return bearing(q,r[0])
        return bearing(c[0],c[-1])
    st=[['s',edges[0][1],edges[0][2]]]
    for (pc,pn,pm,_),(c,n,m,_) in zip(edges,edges[1:]):
        t=(head(c)-tail(pc)+540)%360-180
        if abs(t)>42 and pm>4:st.append(['r' if t>0 else 'l',n,m])
        elif n and n!=st[-1][1] and st[-1][1]:st.append(['f',n,m])
        else:
            if n and not st[-1][1]:st[-1][1]=n if m>st[-1][2] else st[-1][1]
            st[-1][2]+=m
    # fold very short pieces into the next instruction
    out=[]
    for s in st:
        if out and out[-1][2]<18 and out[-1][0] in('s','f'):s[2]+=out[-1][2];s[0]=out[-1][0] if out[-1][0]=='s' else s[0];out[-1]=s
        elif out and s[2]<12:out[-1][2]+=s[2]
        else:out.append(s)
    while len(out)>8:
        i=min(range(1,len(out)),key=lambda i:out[i][2]);out[i-1][2]+=out[i][2];del out[i]
    return [[a,b,int(round(c))] for a,b,c in out]
_wc={}
def walk(p,q):
    k=(round(p[0],5),round(p[1],5),round(q[0],5),round(q[1],5))
    if k in _wc:return _wc[k]
    a,da=snap(p);b,db=snap(q)
    if a==b:edges=[]
    else:
        try:_,path=nx.bidirectional_dijkstra(G,a,b,weight=wW)
        except nx.NetworkXNoPath:path=[a,b]
        edges=path_edges(path) if len(path)>1 and G.has_edge(path[0],path[1]) else []
    c=[p];
    for e in edges:c+=e[0] if not c or c[-1]!=e[0][0] else e[0][1:]
    c.append(q);c=simp(c,4)
    m=da+db+sum(e[2] for e in edges)
    if not edges:m=M(p,q)*1.2
    r=dict(c=[ll(x) for x in c],st=steps(edges),m=int(round(m)));_wc[k]=r
    _wc[(k[2],k[3],k[0],k[1])]=dict(c=r['c'][::-1],st=steps([(e[0][::-1],e[1],e[2],e[3]) for e in edges[::-1]]),m=r['m'])
    return r
_cc={}
def car(p,q):
    k=(round(p[0],5),round(p[1],5),round(q[0],5),round(q[1],5))
    if k in _cc:return _cc[k]
    a,da=snap(p,True);b,db=snap(q,True)
    try:_,path=nx.bidirectional_dijkstra(G,a,b,weight=wV);edges=path_edges(path)
    except (nx.NetworkXNoPath,KeyError):edges=[]
    c=[p]
    for e in edges:c+=e[0]
    c.append(q);c=simp(c,6);m=da+db+sum(e[2] for e in edges)
    r=dict(c=[ll(x) for x in c],m=int(round(m)));_cc[k]=r;_cc[(k[2],k[3],k[0],k[1])]=dict(c=r['c'][::-1],m=r['m']);return r
# ---- transit graph
WAIT=float(sys.argv[2]) if len(sys.argv)>2 and sys.argv[1]=='cal' else 4.0
XFER=8.0;RSPEED=200.0 if CITY=='hakodate' else 160.0 if CITY=='nagasaki' else 180.0 if CITY=='hiroshima' else 550.0;WSPEED=75.0
TG=nx.DiGraph();SP={}
for ln,L in LN.items():
    for s,p in L['pos'].items():SP[(s,ln)]=p
    for sg in L['segs']:
        t=sg['m']/RSPEED+0.35
        TG.add_edge((sg['a'],ln),(sg['b'],ln),t=t,kind='r',c=sg['c'],m=sg['m'])
        TG.add_edge((sg['b'],ln),(sg['a'],ln),t=t,kind='r',c=sg['c'][::-1],m=sg['m'])
keys=list(SP)
for a,b in itertools.combinations(keys,2):
    if a[1]==b[1]:continue
    d=M(SP[a],SP[b])
    if a[0]==b[0] and d<450 or d<(380 if CITY=='osaka' else 300):
        t=XFER+d*1.25/WSPEED
        TG.add_edge(a,b,t=t,kind='x',m=d);TG.add_edge(b,a,t=t,kind='x',m=d)
PREF={}
def transit(p,q,pa=None,pb=None):
    cand=lambda x:sorted(((M(x,SP[k]),k) for k in keys),key=lambda t:t[0])
    H=TG.copy();ok=False
    for end,x in(('S',p),('T',q)):
        cs=[c for c in cand(x) if c[0]<1100][:14]
        if len(cs)<3:cs=cand(x)[:3]
        for d,k in cs:
            w=walk(x,SP[k]) if end=='S' else walk(SP[k],x)
            t=w['m']/WSPEED+(WAIT if end=='S' else 0)
            pf=pa if end=='S' else pb
            if pf and k[0] not in pf:t+=7
            if end=='S':H.add_edge('S',k,t=t,kind='w',w=w)
            else:H.add_edge(k,'T',t=t,kind='w',w=w)
    try:tot,path=nx.single_source_dijkstra(H,'S','T',weight='t')
    except nx.NetworkXNoPath:return None
    legs=[];lines=[];cur=None
    for u,v in zip(path,path[1:]):
        e=H[u][v]
        if e['kind']=='w':
            cur=None;w=e['w'];legs.append(dict(t='w',c=w['c'],st=w['st'],m=w['m']))
        elif e['kind']=='x':
            cur=None;legs.append(dict(t='w',c=[ll(SP[u]),ll(SP[v])],st=[],m=int(round(e['m']))))
        else:
            if cur is None:cur=dict(t='r',ln=u[1],a=u[0],b=v[0],c=[SP[u]],m=0);legs.append(cur);lines.append(u[1])
            cur['c']+=e['c'];cur['b']=v[0];cur['m']+=e['m'];cur['_end']=SP[v]
    for l in legs:
        if l['t']=='r':
            c=simp(l['c']+[l.pop('_end')],7);l['c']=[ll(x) for x in c];l['m']=int(round(l['m']))
    rides=[l for l in legs if l['t']=='r']
    if not rides:return None
    return dict(legs=legs,min=tot,lines=lines,a=rides[0]['a'],b=rides[-1]['b'],m=sum(l['m'] for l in legs),sll=rides[0]['c'][0])
def best(p,q):
    w=walk(p,q);wm=w['m']/WSPEED;t=None
    if w['m']>900:t=transit(p,q)
    if t is None or wm<=t['min']+2 or w['m']<=1300:return 'w',w,t
    return 't',w,t
if __name__=='__main__' and len(sys.argv)>1 and sys.argv[1]=='cal':
    s=open(APP+'index.html',encoding='utf-8').read()
    i=s.index('const GEO=');geo=json.JSONDecoder().raw_decode(s[i+10:])[0][CITY]['p']
    i=s.index('const NS=');ns=json.JSONDecoder().raw_decode(s[i+9:])[0][CITY]
    same=0;rows=[];err=[]
    for k,v in ns.items():
        a,b=k.split('|');p=(geo[a][1],geo[a][0]);q=(geo[b][1],geo[b][0]);mode,w,t=best(p,q)
        if mode=='w':mine=('w',w['m']/WSPEED,w['m'],[])
        else:mine=('t',t['min'],t['m'],t['lines'],t['a'],t['b'])
        ok=mine[0]==v[0] and (v[0]=='w' or list(mine[3])==list(v[3]))
        same+=ok;err.append((mine[1],v[1]))
        rows.append(f"{'=' if ok else 'X'} {k}: was {v[0]} {v[1]}분 {v[2]}m {v[3:] if v[0]=='t' else ''} | now {mine[0]} {mine[1]:.0f}분 {mine[2]}m {mine[3:] if mine[0]=='t' else ''}")
    print('same mode+lines',same,'/',len(ns));import statistics
    print('minutes diff (mine-was): mean',round(statistics.mean(a-b for a,b in err),1),'median',statistics.median(round(a-b) for a,b in err))
    for r in rows:
        if r[0]=='X':print(r)
    for r in rows[:6]:print(r)
