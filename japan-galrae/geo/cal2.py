import sys;sys.argv=['route.py']
exec(open('route.py').read().split("if __name__=='__main__'")[0])
s=open(APP+'index.html',encoding='utf-8').read()
i=s.index('const GEO=');geo=json.JSONDecoder().raw_decode(s[i+10:])[0]['tokyo']['p']
i=s.index('const NS=');ns=json.JSONDecoder().raw_decode(s[i+9:])[0]['tokyo']
rm=lambda m:max(2,round(m/(900 if m>20000 else 650 if m>8000 else 550)))
rows=[]
for k,v in ns.items():
    if v[0]!='t':continue
    a,b=k.split('|');p=(geo[a][1],geo[a][0]);q=(geo[b][1],geo[b][0]);mode,w,t=best(p,q)
    if mode!='t' or list(t['lines'])!=list(v[3]):continue
    wk=sum(l['m'] for l in t['legs'] if l['t']=='w')/75;rd=sum(rm(l['m']) for l in t['legs'] if l['t']=='r');nb=len(t['lines'])
    rows.append((wk,rd,nb,v[1],k))
best_=None
for wait in [0,2,3,4,5,6,8]:
  for c in [0,2,4,5,6,8,10]:
    for up in (0,1):
        f=lambda x:(math.ceil(x/5) if up else round(x/5))*5
        e=sum(abs(f(wk+rd+nb*wait+c)-o) for wk,rd,nb,o,_ in rows)
        if best_ is None or e<best_[0]:best_=(e,wait,c,up)
print(len(rows),'pairs; best (abs err total, wait, const, ceil):',best_)
e,wait,c,up=best_;f=lambda x:(math.ceil(x/5) if up else round(x/5))*5
for wk,rd,nb,o,k in rows[:48]:print(k,'walk',round(wk),'ride',rd,'boards',nb,'→',f(wk+rd+nb*wait+c),'was',o)
