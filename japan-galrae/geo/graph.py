# Build road and rail graphs for Tokyo from Overture segments; cache as pickle.
import pyarrow.parquet as pq,shapely,math,pickle,networkx as nx,collections,os
CITY=os.environ.get('CITY','tokyo');LATS={'tokyo':35.68,'osaka':34.66,'kyoto':35.0,'hakodate':41.77,'nagasaki':32.75,'takayama':36.14,'nagoya':35.15,'hiroshima':34.37}
from shapely import wkb
t=pq.read_table(CITY+'_seg.parquet').to_pylist()
LAT0=LATS[CITY];KX=111320*math.cos(math.radians(LAT0));KY=110940
def M(a,b):return math.hypot((a[0]-b[0])*KX,(a[1]-b[1])*KY)   # points are (lon,lat)
def split(coords,conns):
    # coords: list of (lon,lat); conns: [(id,at)] ; returns list of (idA,idB,subcoords)
    cum=[0]
    for i in range(1,len(coords)):cum.append(cum[-1]+M(coords[i-1],coords[i]))
    L=cum[-1]
    if L<=0:return []
    cs=sorted(conns,key=lambda c:c[1]);out=[]
    def pt(d):
        for i in range(1,len(coords)):
            if cum[i]>=d-1e-9:
                f=0 if cum[i]==cum[i-1] else (d-cum[i-1])/(cum[i]-cum[i-1])
                return (coords[i-1][0]+(coords[i][0]-coords[i-1][0])*f,coords[i-1][1]+(coords[i][1]-coords[i-1][1])*f),i
        return coords[-1],len(coords)-1
    for (ia,aa),(ib,ab) in zip(cs,cs[1:]):
        da,db=aa*L,ab*L
        if db-da<=0:continue
        pa,i=pt(da);pb,j=pt(db)
        mid=[coords[k] for k in range(len(coords)) if da+1e-6<cum[k]<db-1e-6]
        out.append((ia,ib,[pa]+mid+[pb],db-da))
    return out
WALKX={'motorway'};CARX={'footway','steps','path','pedestrian','cycleway','bridleway','track','unknown'}
WF={'steps':1.4,'service':1.25,'path':1.1,'trunk':1.15,'primary':1.05}
CF={'motorway':9,'trunk':0.85,'primary':0.85,'secondary':0.95,'tertiary':1.0,'residential':1.5,'unclassified':1.3,'service':3,'living_street':3}
G=nx.Graph();R=nx.MultiGraph();pos={}
def flags(x,key):
    s=set()
    for f in (x.get(key) or []):
        for v in f['values']:s.add(v)
    return s
nr=0
for x in t:
    if x['subtype'] not in('road','rail') or not x['connectors'] or len(x['connectors'])<2:continue
    g=wkb.loads(x['geometry'])
    if g.geom_type!='LineString':continue
    coords=list(g.coords);nm=(x['names'] or {}).get('primary') or '';cl=x['class'] or 'unknown'
    parts=split(coords,[(c['connector_id'],c['at']) for c in x['connectors']])
    if x['subtype']=='road':
        for a,b,c,L in parts:
            pos[a]=c[0];pos[b]=c[-1]
            d=dict(c=c,m=L,nm=nm,cl=cl,a=a)
            d['w']=None if cl in WALKX else L*WF.get(cl,1.0)
            d['v']=None if cl in CARX else L*CF.get(cl,1.2)
            if G.has_edge(a,b) and G[a][b]['m']<=L:continue
            G.add_edge(a,b,**d)
    else:
        fl=flags(x,'rail_flags')
        if 'is_under_construction' in fl or 'is_abandoned' in fl or 'is_disused' in fl:continue
        names=nm+'|'+'|'.join(v for _,v in ((x['names'] or {}).get('common') or []))
        for a,b,c,L in parts:
            # densify to 40 m so stations can snap close
            pts=[c[0]]
            for p,q in zip(c,c[1:]):
                n=max(1,int(M(p,q)//40))
                for k in range(1,n+1):pts.append((p[0]+(q[0]-p[0])*k/n,p[1]+(q[1]-p[1])*k/n))
            ids=[a]+[f'r{nr}_{k}' for k in range(1,len(pts)-1)]+[b];nr+=1
            for u,v,p,q in zip(ids,ids[1:],pts,pts[1:]):
                pos[u]=p;pos[v]=q;R.add_edge(u,v,m=M(p,q),nm=names,cl=cl)
print('road',G.number_of_nodes(),G.number_of_edges(),'rail',R.number_of_nodes(),R.number_of_edges())
pickle.dump(dict(G=G,R=R,pos=pos),open(CITY+'_graph.pkl','wb'))
