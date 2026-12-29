# Trace each transit line between consecutive stations on the rail graph and validate it.
import pickle,json,math,networkx as nx,sys
D=pickle.load(open('tokyo_graph.pkl','rb'));R=D['R'];pos=D['pos']
LAT0=35.68;KX=111320*math.cos(math.radians(LAT0));KY=110940
def M(a,b):return math.hypot((a[0]-b[0])*KX,(a[1]-b[1])*KY)
mp=json.load(open('/home/user/github-slideshow/japan-galrae/app/data/map/tokyo.json'));o=mp['o']
ST={}
for x,y,n,sub in mp['st']:ST.setdefault(n,[]).append(((o[0]+x/1e5,o[1]+y/1e5),sub))
for n,p in {'田端':(139.7608,35.7381),'駒込':(139.7470,35.7365),'巣鴨':(139.7393,35.7334)}.items():ST[n]=[(p,0)]
S=lambda s:s.split()
JR=['standard_gauge'];SUB=['subway'];LR=['light_rail','monorail']
LINES={
 '東京メトロ銀座線':(S('渋谷 表参道 外苑前 青山一丁目 赤坂見附 溜池山王 虎ノ門 新橋 銀座 京橋 日本橋 三越前 神田 末広町 上野広小路 上野 稲荷町 田原町 浅草'),['銀座線','Ginza'],SUB),
 '東京メトロ日比谷線':(S('中目黒 恵比寿 広尾 六本木 神谷町 虎ノ門ヒルズ 霞ケ関 日比谷 銀座 東銀座 築地 八丁堀 茅場町 人形町 小伝馬町 秋葉原 仲御徒町 上野 入谷 三ノ輪 南千住'),['日比谷線','Hibiya'],SUB),
 '東京メトロ丸ノ内線':(S('池袋 新大塚 茗荷谷 後楽園 本郷三丁目 御茶ノ水 淡路町 大手町 東京 銀座 霞ケ関 国会議事堂前 赤坂見附 四ツ谷 四谷三丁目 新宿御苑前 新宿三丁目 新宿 西新宿 中野坂上'),['丸ノ内線','Marunouchi'],SUB),
 '東京メトロ千代田線':(S('代々木上原 代々木公園 明治神宮前〈原宿〉 表参道 乃木坂 赤坂 国会議事堂前 霞ケ関 日比谷 二重橋前〈丸の内〉 大手町 新御茶ノ水 湯島 根津 千駄木 西日暮里'),['千代田線','Chiyoda'],SUB),
 '東京メトロ半蔵門線':(S('渋谷 表参道 青山一丁目 永田町 半蔵門 九段下 神保町 大手町 三越前 水天宮前 清澄白河 住吉 錦糸町 押上〈スカイツリー前〉'),['半蔵門線','Hanzomon'],SUB),
 '東京メトロ東西線':(S('落合 高田馬場 早稲田 神楽坂 飯田橋 九段下 竹橋 大手町 日本橋 茅場町 門前仲町 木場 東陽町'),['東西線','Tozai'],SUB),
 '東京メトロ有楽町線':(S('池袋 東池袋 護国寺 江戸川橋 飯田橋 市ケ谷 麹町 永田町 桜田門 有楽町 銀座一丁目 新富町 月島 豊洲 辰巳 新木場'),['有楽町線','Yurakucho'],SUB),
 '東京メトロ副都心線':(S('池袋 雑司が谷 西早稲田 東新宿 新宿三丁目 北参道 明治神宮前〈原宿〉 渋谷'),['副都心線','Fukutoshin'],SUB),
 '東京メトロ南北線':(S('白金高輪 麻布十番 六本木一丁目 溜池山王 永田町 四ツ谷 市ケ谷 飯田橋 後楽園 東大前 本駒込'),['南北線','Namboku'],SUB),
 '都営地下鉄大江戸線':(S('都庁前 新宿西口 東新宿 若松河田 牛込柳町 牛込神楽坂 飯田橋 春日 本郷三丁目 上野御徒町 新御徒町 蔵前 両国 森下 清澄白河 門前仲町 月島 勝どき 築地市場 汐留 大門 赤羽橋 麻布十番 六本木 青山一丁目 国立競技場 代々木 新宿 都庁前'),['大江戸線','Oedo'],SUB),
 '都営地下鉄浅草線':(S('五反田 高輪台 泉岳寺 三田 大門 新橋 東銀座 宝町 日本橋 人形町 東日本橋 浅草橋 蔵前 浅草 本所吾妻橋 押上'),['浅草線','Asakusa'],SUB),
 '都営地下鉄三田線':(S('白金高輪 三田 芝公園 御成門 内幸町 日比谷 大手町 神保町 水道橋 春日 白山 千石'),['三田線','Mita'],SUB),
 '都営地下鉄新宿線':(S('新宿 新宿三丁目 曙橋 市ケ谷 九段下 神保町 小川町 岩本町 馬喰横山 浜町 森下 菊川 住吉 西大島'),['新宿線','Shinjuku Line'],SUB),
 'ゆりかもめ':(S('新橋 汐留 竹芝 日の出 芝浦ふ頭 お台場海浜公園 台場 東京国際クルーズターミナル テレコムセンター 青海 東京ビッグサイト 有明 有明テニスの森 市場前 新豊洲 豊洲'),['ゆりかもめ','Yurikamome'],LR),
 '東京臨海高速鉄道りんかい線':(S('新木場 東雲 国際展示場 東京テレポート 天王洲アイル'),['りんかい','Rinkai'],JR+SUB),
 '東武伊勢崎線':(S('浅草 とうきょうスカイツリー 曳舟 東向島'),['東武','伊勢崎','スカイツリーライン'],JR),
 '山手線':(S('大塚 池袋 目白 高田馬場 新大久保 新宿 代々木 原宿 渋谷 恵比寿 目黒 五反田 大崎 品川 高輪ゲートウェイ 田町 浜松町 新橋 有楽町 東京 神田 秋葉原 御徒町 上野 鶯谷 日暮里 西日暮里 田端 駒込 巣鴨 大塚'),['山手','Yamanote','東北本線','東海道本線','JR'],JR),
 '京浜東北線':(S('品川 高輪ゲートウェイ 田町 浜松町 新橋 有楽町 東京 神田 秋葉原 御徒町 上野 鶯谷 日暮里 西日暮里 田端'),['京浜東北','Keihin','東北本線','東海道本線','山手','JR'],JR),
 '中央線快速':(S('東京 神田 御茶ノ水 四ツ谷 新宿'),['中央','Chuo','Chūō'],JR),
 '中央・総武線各駅停車':(S('東中野 大久保 新宿 代々木 千駄ケ谷 信濃町 四ツ谷 市ケ谷 飯田橋 水道橋 御茶ノ水 秋葉原 浅草橋 両国 錦糸町 亀戸'),['中央','総武','Chuo','Sobu','Chūō','Sōbu'],JR),
}
BAD=['新幹線','貨物','留置','着発','引上','機待','機回','収納','Shinkansen']
def wfun(keys,cls):
    def w(u,v,ed):
        best=None
        for d in ed.values():
            nm=d['nm'];f=1.0
            if any(k in nm for k in keys):f=1.0
            elif any(b in nm for b in BAD):f=6
            elif nm.strip('|')=='':f=1.6 if d['cl'] in cls else 5
            else:f=3 if d['cl'] in cls else 8
            x=d['m']*f
            if best is None or x<best:best=x
        return best
    return w
nodes=list(R.nodes());import numpy as np
P=np.array([pos[n] for n in nodes])
def good_nodes(keys,cls):
    ok=set()
    for u,v,d in R.edges(data=True):
        if any(k in d['nm'] for k in keys) or (d['nm'].strip('|')=='' and d['cl'] in cls):ok.add(u);ok.add(v)
    return ok
OUT={};bad=0
for ln,(seq,keys,cls) in LINES.items():
    ok=good_nodes(keys,cls);idx=[i for i,n in enumerate(nodes) if n in ok];Q=P[idx]
    named=set()
    for u,v,d in R.edges(data=True):
        if any(k in d['nm'] for k in keys[:2]):named.add(u);named.add(v)
    snap={}
    for s in dict.fromkeys(seq):
        if s not in ST:print('NO STATION',ln,s);bad+=1;continue
        best=None
        for p,sub in ST[s]:
            dd=np.hypot((Q[:,0]-p[0])*KX,(Q[:,1]-p[1])*KY)
            pen=np.array([0 if nodes[idx[i]] in named else 120 for i in range(len(idx))])
            sc=dd+pen;k=int(np.argmin(sc))
            if best is None or sc[k]<best[0]:
                cand=[nodes[idx[i]] for i in np.nonzero(sc<=sc[k]+45)[0]]
                best=(sc[k],cand,p,dd[k])
        snap[s]=best
        if best[3]>250:print('FAR',ln,s,round(best[3]));bad+=1
    w=wfun(keys,cls);segs=[]
    for a,b in zip(seq,seq[1:]):
        if a not in snap or b not in snap:continue
        H=R
        try:
            dist,paths=nx.multi_source_dijkstra(R,set(snap[a][1]),weight=w)
            tb=min((n for n in snap[b][1] if n in dist),key=lambda n:dist[n]);path=paths[tb]
        except (nx.NetworkXNoPath,ValueError):print('NOPATH',ln,a,b);bad+=1;continue
        c=[pos[n] for n in path];L=sum(M(p,q) for p,q in zip(c,c[1:]));st=M(snap[a][2],snap[b][2])
        flag=''
        if L>max(st*1.5,st+400) or L<st*0.7:flag=' <<<';bad+=1
        if flag:print(f'  {ln} {a}→{b} rail {L:.0f} m, straight {st:.0f} m{flag}')
        segs.append(dict(a=a,b=b,c=c,m=L))
    OUT[ln]=dict(seq=seq,pos={s:snap[s][2] for s in snap},segs=segs)
    print(ln,len(seq),'stations',round(sum(s['m'] for s in segs)/1000,1),'km')
print('problems',bad);pickle.dump(OUT,open('tokyo_lines.pkl','wb'))
