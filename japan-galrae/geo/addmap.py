# Merge new Tokyo routes and nearby buildings into the app's map file.
import json,math,sys,os,pyarrow.parquet as pq,numpy as np
from shapely import wkb
from shapely.geometry import LineString,MultiLineString
from shapely.ops import unary_union
APP='/home/user/github-slideshow/japan-galrae/app/'
CITY=os.environ.get('CITY','tokyo');m=json.load(open(APP+'data/map/'+CITY+'.json'));n=json.load(open(CITY+'_new.json'))
ox,oy=m['o'];KX=111320*math.cos(math.radians({'tokyo':35.68,'osaka':34.66,'kyoto':35.0,'hakodate':41.77,'nagasaki':32.75,'takayama':36.14,'nagoya':35.15,'hiroshima':34.37}[CITY]));KY=110940
old_nav=len(m['nav']);m['nav'].update(n['NAV']);m['alt'].update(n['ALT'])
# station markers the new legs need
have={s[2] for s in m['st']}
L=__import__('pickle').load(open(CITY+'_lines.pkl','rb'))
need={}
for v in n['NAV'].values():
    for l in v['legs']:
        if l['t']=='r':
            for nm in(l['a'],l['b']):
                if nm not in have:need[nm]=l['ln']
print('stations missing from map markers:',sorted(need))
# buildings near new walking legs
lines=[]
for v in n['NAV'].values():
    for l in v['legs']:
        if l['t']=='w' and len(l['c'])>1:lines.append(LineString([(c[1]*KX,c[0]*KY) for c in l['c']]))
for v in n['ALT'].values():
    if 'walk' in v and len(v['walk']['c'])>1:lines.append(LineString([(c[1]*KX,c[0]*KY) for c in v['walk']['c']]))
buf=unary_union([l.buffer(70) for l in lines]);print('buffer km2',round(buf.area/1e6,2))
def dec(a):
    x,y=a[0],a[1];p=[(x,y)]
    for i in range(2,len(a),2):x+=a[i];y+=a[i+1];p.append((x,y))
    return p
seen=set()
for a in m['L']['bld']:
    p=dec(a);cx=sum(q[0] for q in p)/len(p);cy=sum(q[1] for q in p)/len(p);seen.add((round(cx/12),round(cy/12)))
closed=sum(1 for a in m['L']['bld'][:500] if dec(a)[0]==dec(a)[-1]);print('existing closed rings in 500:',closed)
from shapely.prepared import prep
pb=prep(buf);add=[]
t=pq.read_table(CITY+'_bld.parquet',columns=['geometry']).column('geometry').to_pylist()
for g in t:
    g=wkb.loads(g)
    if g.geom_type=='MultiPolygon':g=max(g.geoms,key=lambda q:q.area)
    if g.geom_type!='Polygon':continue
    c=g.centroid
    if not pb.contains(__import__('shapely').geometry.Point(c.x*KX,c.y*KY)):continue
    ring=[(x*KX,y*KY) for x,y in g.exterior.coords]
    from shapely.geometry import Polygon
    P=Polygon(ring)
    if P.area<70:continue
    P=P.simplify(1.5)
    pts=[(round((x/KX-ox)*1e5),round((y/KY-oy)*1e5)) for x,y in P.exterior.coords]
    if not closed:pts=pts[:-1]
    if len(pts)<3:continue
    cx=sum(q[0] for q in pts)/len(pts);cy=sum(q[1] for q in pts)/len(pts);k=(round(cx/12),round(cy/12))
    if k in seen:continue
    seen.add(k);a=[pts[0][0],pts[0][1]]
    for p,q in zip(pts,pts[1:]):a+=[q[0]-p[0],q[1]-p[1]]
    add.append(a)
print('new buildings',len(add));m['L']['bld']+=add
out=sys.argv[1];json.dump(m,open(out,'w'),ensure_ascii=False,separators=(',',':'))
print('nav',old_nav,'→',len(m['nav']),'alt',len(m['alt']),'size KB',len(open(out,'rb').read())//1024)
