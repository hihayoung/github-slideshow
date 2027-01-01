# Trace each transit line between consecutive stations on the rail graph and validate it.
import pickle,json,math,networkx as nx,sys,os
CITY=os.environ.get('CITY','tokyo');LATS={'tokyo':35.68,'osaka':34.66,'kyoto':35.0,'hakodate':41.77,'nagasaki':32.75,'takayama':36.14,'nagoya':35.15,'hiroshima':34.37}
D=pickle.load(open(CITY+'_graph.pkl','rb'));R=D['R'];pos=D['pos']
LAT0=LATS[CITY];KX=111320*math.cos(math.radians(LAT0));KY=110940
def M(a,b):return math.hypot((a[0]-b[0])*KX,(a[1]-b[1])*KY)
mp=json.load(open('/home/user/github-slideshow/japan-galrae/app/data/map/'+CITY+'.json'));o=mp['o']
ST={}
for x,y,n,sub in mp['st']:ST.setdefault(n,[]).append(((o[0]+x/1e5,o[1]+y/1e5),sub))
for n,p in ({} if CITY!='tokyo' else {'田端':(139.7608,35.7381),'駒込':(139.7470,35.7365),'巣鴨':(139.7393,35.7334)}).items():ST[n]=[(p,0)]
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
if CITY=='osaka':
    TR=['tram','light_rail']
    LINES={
 'Osaka Metro御堂筋線':(S('中津 梅田 淀屋橋 本町 心斎橋 なんば 大国町 動物園前 天王寺 昭和町 西田辺 長居'),['御堂筋線'],SUB),
 'Osaka Metro谷町線':(S('都島 天神橋筋六丁目 中崎町 東梅田 南森町 天満橋 谷町四丁目 谷町六丁目 谷町九丁目 四天王寺前夕陽ヶ丘 天王寺 阿倍野 文の里 田辺 駒川中野'),['谷町線'],SUB),
 'Osaka Metro四つ橋線':(S('西梅田 肥後橋 本町 四ツ橋 なんば 大国町 花園町 岸里 玉出 北加賀屋 住之江公園'),['四つ橋線'],SUB),
 'Osaka Metro中央線':(S('大阪港 朝潮橋 弁天町 九条 阿波座 本町 堺筋本町 谷町四丁目 森ノ宮 緑橋'),['中央線'],SUB),
 'Osaka Metro千日前線':(S('野田阪神 玉川 阿波座 西長堀 桜川 なんば 日本橋 谷町九丁目 鶴橋 今里'),['千日前線'],SUB),
 'Osaka Metro堺筋線':(S('天神橋筋六丁目 扇町 南森町 北浜 堺筋本町 長堀橋 日本橋 恵美須町 動物園前 天下茶屋'),['堺筋線'],SUB),
 'Osaka Metro長堀鶴見緑地線':(S('大正 ドーム前千代崎 西長堀 西大橋 心斎橋 長堀橋 松屋町 谷町六丁目 玉造 森ノ宮 大阪ビジネスパーク 京橋'),['長堀鶴見緑地線'],SUB),
 '大阪環状線':(S('大阪 福島 野田 西九条 弁天町 大正 芦原橋 今宮 新今宮 天王寺 寺田町 桃谷 鶴橋 玉造 森ノ宮 大阪城公園 京橋 桜ノ宮 天満 大阪'),['環状線','Ringbahn','大和路線','関西本線','阪和線','JR'],JR),
 '桜島線':(S('西九条 安治川口 ユニバーサルシティ 桜島'),['桜島線','ゆめ咲','Yumesaki'],JR),
 '南海電気鉄道南海本線':(S('難波 新今宮 天下茶屋 岸里玉出 粉浜 住吉大社 住ノ江'),['南海本線','南海電気鉄道南海本線','高野線'],JR),
 '京阪電気鉄道京阪本線':(S('淀屋橋 北浜 天満橋 京橋 野江'),['京阪本線'],JR),
 '東西線':(S('京橋 大阪城北詰 大阪天満宮 北新地 新福島 海老江'),['JR東西線'],JR),
    }
if CITY=='kyoto':
    LR2=['light_rail','tram']
    LINES={
 '京都市営地下鉄烏丸線':(S('北大路 鞍馬口 今出川 丸太町 烏丸御池 四条 五条 京都 九条 十条 くいな橋 竹田'),['烏丸線'],SUB),
 '京都市営地下鉄東西線':(S('太秦天神川 西大路御池 二条 二条城前 烏丸御池 京都市役所前 三条京阪 東山 蹴上 御陵'),['地下鉄東西線','東西線'],SUB),
 '京阪電気鉄道京阪本線':(S('出町柳 神宮丸太町 三条 祇園四条 清水五条 七条 東福寺 鳥羽街道 伏見稲荷 龍谷大前深草 藤森'),['京阪本線','鴨東線'],JR+SUB),
 '阪急電鉄京都線':(S('京都河原町 烏丸 大宮 西院 西京極 桂'),['阪急電鉄京都線'],JR+SUB),
 '阪急電鉄嵐山線':(S('桂 上桂 松尾大社 嵐山'),['阪急電鉄嵐山線'],JR),
 '京福電気鉄道嵐山本線':(S('四条大宮 西院 西大路三条 山ノ内 嵐電天神川 蚕ノ社 太秦広隆寺 帷子ノ辻 有栖川 車折神社 鹿王院 嵐電嵯峨 嵐山'),['嵐山本線','Arashiyama Main'],LR2),
 '京福電気鉄道北野線':(S('帷子ノ辻 常盤 撮影所前 鳴滝 宇多野 御室仁和寺 妙心寺 龍安寺 等持院・立命館大学衣笠キャンパス前 北野白梅町'),['北野線'],LR2),
 '山陰線':(S('京都 梅小路京都西 丹波口 二条 円町 花園 太秦 嵯峨嵐山'),['山陰'],JR),
 '奈良線':(S('京都 東福寺 稲荷'),['奈良線'],JR),
    }
if CITY=='hakodate':
    import pyarrow.parquet as pq
    from shapely import wkb
    acc={}
    for x in pq.read_table('hakodate_infra.parquet').to_pylist():
        if x['class']!='stop_position':continue
        nm=(x['names'] or {}).get('primary')
        if nm:g=wkb.loads(x['geometry']).centroid;acc.setdefault(nm,[]).append((g.x,g.y))
    for nm,ps in acc.items():ST[nm]=[((sum(p[0] for p in ps)/len(ps),sum(p[1] for p in ps)/len(ps)),0)]
    TRUNK='湯の川 湯の川温泉 函館アリーナ前 駒場車庫前 競馬場前 深堀町 柏木町 杉並町 五稜郭公園前 中央病院前 千代台 堀川町 昭和橋 千歳町 新川町 松風町 函館駅前 市役所前 魚市場通 十字街'
    LINES={
 '函館市電':(S(TRUNK+' 末広町 大町 函館どつく前'),['函館市電'],['tram']),
 '函館市電 2系統':(S(TRUNK+' 宝来町 青柳町 谷地頭'),['函館市電'],['tram']),
    }
if CITY=='nagasaki':
    import pyarrow.parquet as pq
    from shapely import wkb
    ALIAS={'平和公園 (松山町)':['平和公園 (松山町)','平和公園'],'めがね橋 (賑橋)':['めがね橋 (賑橋)','めがね橋'],'原爆資料館':['原爆資料館','原爆資料館 (浜口町)'],'新地中華街':['新地中華街','新地中華街 (築町)'],'崇福寺':['崇福寺 (正覚寺下)'],
     'スタジアムシティノース':['スタジアムシティノース','銭座町'],'スタジアムシティサウス':['スタジアムシティサウス','宝町'],'大浦海岸通':['大浦海岸通り'],'諏訪神社':['諏訪神社'],'市役所':['市役所'],'長崎駅前':['長崎駅前']}
    acc={}
    for x in pq.read_table('nagasaki_infra.parquet').to_pylist():
        if x['class']!='stop_position':continue
        nm=(x['names'] or {}).get('primary')
        if nm:g=wkb.loads(x['geometry']).centroid;acc.setdefault(nm,[]).append((g.x,g.y))
    ST={}
    NORTH='大橋 平和公園_(松山町) 原爆資料館 大学病院 浦上駅前 茂里町 スタジアムシティノース スタジアムシティサウス 八千代町 長崎駅前'
    EAST='市役所 諏訪神社 新大工町 新中川町 蛍茶屋'
    S=lambda s:[x.replace('_',' ') for x in s.split()]
    LINES={
 '長崎電気軌道 1系統':(S(NORTH+' 五島町 大波止 出島 新地中華街 西浜町 観光通 思案橋 崇福寺'),['長崎電気軌道'],['tram']),
 '長崎電気軌道 3系統':(S(NORTH+' 桜町 '+EAST),['長崎電気軌道'],['tram']),
 '長崎電気軌道 5系統':(S('石橋 大浦天主堂 大浦海岸通 メディカルセンター 新地中華街 西浜町 浜町アーケード めがね橋_(賑橋) '+EAST),['長崎電気軌道'],['tram']),
    }
    for ln,(seq,_,_) in LINES.items():
        for n in seq:
            ST[n]=[(p,0) for a in ALIAS.get(n,[n]) for p in acc.get(a,[])]
            if not ST[n]:print('NO POS',n);del ST[n]
if CITY=='nagoya':
    LINES={
 '名古屋市営地下鉄東山線':(S('中村日赤 本陣 亀島 名古屋 伏見 栄 新栄町 千種 今池 池下 覚王山 本山 東山公園 星ヶ丘'),['東山線'],SUB),
 '名古屋市営地下鉄名城線':(S('金山 東別院 上前津 矢場町 栄 久屋大通 名古屋城 名城公園 黒川 志賀本通 平安通 大曽根 ナゴヤドーム前矢田 砂田橋 茶屋ヶ坂 自由ヶ丘 本山 名古屋大学 八事日赤 八事 総合リハビリセンター 瑞穂運動場東 新瑞橋 妙音通 堀田 熱田神宮伝馬町 熱田神宮西 西高蔵 金山'),['名城線'],SUB),
 '名古屋市営地下鉄名港線':(S('金山 日比野 六番町 東海通 港区役所 築地口 名古屋港'),['名港線'],SUB),
 '名古屋市営地下鉄鶴舞線':(S('浄心 浅間町 丸の内 伏見 大須観音 上前津 鶴舞 荒畑 御器所 川名 いりなか 八事'),['鶴舞線'],SUB),
 '名古屋市営地下鉄桜通線':(S('太閤通 名古屋 国際センター 丸の内 久屋大通 高岳 車道 今池 吹上 御器所 桜山 瑞穂区役所 瑞穂運動場西 新瑞橋'),['桜通線'],SUB),
    }
if CITY=='hiroshima':
    import pyarrow.parquet as pq
    from shapely import wkb
    acc={}
    for x in pq.read_table('hiroshima_infra.parquet').to_pylist():
        if x['class']!='stop_position':continue
        nm=(x['names'] or {}).get('primary')
        if nm:g=wkb.loads(x['geometry']).centroid;acc.setdefault(nm,[]).append((g.x,g.y))
    TR=['tram','light_rail']
    LINES={
 '広島電鉄 本線':(S('広島駅 稲荷町 銀山町 胡町 八丁堀 立町 紙屋町東 紙屋町西 原爆ドーム前 本川町 十日市町 土橋 小網町 天満町 観音町 西観音町 福島町 広電西広島'),['広島電鉄'],TR),
 '広島電鉄 宇品線':(S('紙屋町東 本通 袋町 中電前 市役所前 鷹野橋 日赤病院前'),['広島電鉄'],TR),
 '広島電鉄 白島線':(S('八丁堀 女学院前 縮景園前 家庭裁判所前 白島'),['広島電鉄'],TR),
 '広島電鉄 比治山線':(S('広島駅 松川町 比治山下 比治山橋 南区役所前'),['広島電鉄'],TR),
 '山陽本線':(S('広島 新白島 横川 西広島 新井口 五日市 廿日市 宮内串戸 阿品 宮島口'),['山陽','San’yō','Sanyō'],JR),
    }
    for ln,(seq,_,_) in LINES.items():
        if ln=='山陽本線':continue
        for n in seq:
            if n in acc:ST[n]=[(p,0) for p in acc[n]]
            else:print('NO POS',n)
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
print('problems',bad);pickle.dump(OUT,open(CITY+'_lines.pkl','wb'))
