# Stage 23: add eleven Takayama places (zones, coordinates, walking routes, bus to Hida Folk Village, hours, closed days, tips).
# usage: python3 stage23_takayama_places.py app/index.html takayama_new_places.json
import json,sys
p,newp=sys.argv[1],sys.argv[2];s=open(p,encoding='utf-8').read();n=json.load(open(newp,encoding='utf-8'))
def rep(a,b,cnt=1):
    global s
    assert s.count(a)==cnt,(a[:60],s.count(a));s=s.replace(a,b)
def patch_json(name,fn):
    global s
    i=s.index('const '+name+'=');j=i+len('const '+name+'=');o,e=json.JSONDecoder().raw_decode(s[j:]);fn(o)
    s=s[:j]+json.dumps(o,ensure_ascii=False,separators=(',',':'))+s[j+e:]
rep('takayama:{z:[["옛 거리 (시내)",["미야가와 아침시장|m","산마치 거리","다카야마 진야","다카야마 축제 수레 회관"]],["히다 민속촌 쪽",["히다 민속촌"]]],',
 'takayama:{z:[["옛 거리·진야 쪽",["진야마에 아침시장|m","다카야마 진야","나카바시 (붉은 다리)","산마치 거리","후나사카 주조","다카야마 쇼와관"]],["미야가와·하치만구 쪽",["미야가와 아침시장|m","구사카베 민예관","요시지마 가문 주택","다카야마 축제 수레 회관","사쿠라야마 하치만구"]],["히가시야마·시로야마 쪽",["다카야마 마을 박물관","히가시야마 절 거리","시로야마 공원"]],["역·히다 민속촌 쪽",["히다 고쿠분지","히다 민속촌"]]],')
rep('takayama:["bc","qo"]','takayama:["bc","bc","qo","qo"]')
rep('"히다후루카와","신호타카 로프웨이","가미코치 (봄~가을)"],','"히다후루카와","신호타카 로프웨이","가미코치 (봄~가을)","진야마에 아침시장","나카바시 (붉은 다리)","후나사카 주조","다카야마 쇼와관","구사카베 민예관","요시지마 가문 주택","사쿠라야마 하치만구","다카야마 마을 박물관","히가시야마 절 거리","시로야마 공원","히다 고쿠분지"],')
patch_json('GEO',lambda o:o['takayama']['p'].update(n['NEW']))
patch_json('NS',lambda o:o['takayama'].update(n['NS']))
patch_json('NSA',lambda o:o['takayama'].update(n['NSA']))
patch_json('SLL',lambda o:o['takayama'].update(n['SLL']))
H={
 "진야마에 아침시장":{"t":"v","o":360,"c":720,"cl":"매일 열어","n":"다카야마시 공식 안내 기준이야 (6시~정오). 겨울엔 늦게 나오는 가게가 많고 다 팔리면 일찍 닫아","s":"https://www.city.takayama.lg.jp/shisei/1000067/1002615/1002640/1004633.html"},
 "나카바시 (붉은 다리)":{"t":"a","n":"다리라서 시간 제한 없어. 겨울 라이트업은 12/1~3/15, 16:30~21:30","s":"https://www.hidatakayama.or.jp/event/detail_2011.html"},
 "후나사카 주조":{"t":"h","o":510,"c":1080,"cl":"쉬는 날이 정해져 있지 않아","n":"술 파는 가게 기준이야. 코인 시음기는 1코인 100엔부터. 안쪽 식당은 시간이 달라","s":"https://www.hidatakayama.or.jp/spot/detail_3022.html"},
 "다카야마 쇼와관":{"t":"v","n":"영업시간은 공식 페이지로 확인 못 했어. 가기 전에 확인해"},
 "구사카베 민예관":{"t":"h","o":600,"c":960,"cl":"화요일 쉬어 (공휴일이면 다음 날 쉬어)","n":"입장 시간 기준이야. 입장료 1,000엔","s":"https://kusakabe-mingeikan.com/information.html"},
 "요시지마 가문 주택":{"t":"v","n":"영업시간과 쉬는 날은 공식 페이지로 확인 못 했어. 구사카베 민예관 바로 옆이니까 가기 전에 확인해"},
 "사쿠라야마 하치만구":{"t":"a","n":"경내는 시간 제한이 따로 없다고 알려져 있어 (공식 페이지로는 확인 못 했어). 수레 회관이 경내에 있어","s":"http://www.hidahachimangu.jp/access"},
 "다카야마 마을 박물관":{"t":"h","o":540,"c":1140,"cl":"쉬는 날 없어 (임시 휴관은 있어)","n":"전시실 기준이야. 정원은 7:00~21:00. 무료야","s":"https://www.hidatakayama.or.jp/spot/detail_1110.html"},
 "히가시야마 절 거리":{"t":"a","n":"절이 이어진 산책길이라 시간 제한 없어. 절 안은 낮에만 볼 수 있어","s":"https://www.hidatakayama.or.jp/spot/detail_1102.html"},
 "시로야마 공원":{"t":"a","n":"공원은 항상 열려 있어. 다만 곰이 나오면 한동안 닫아 (2026년 1/16~2/25에 닫았어). 가기 전에 다카야마 관광 사이트를 확인해","s":"https://www.hidatakayama.or.jp/spot/detail_1117.html"},
 "히다 고쿠분지":{"t":"a","n":"경내랑 큰 은행나무는 시간 제한 없이 볼 수 있어. 본당 안 배관 시간은 공식 페이지로 확인 못 했어","s":"https://hidakokubunji.jp/"}}
patch_json('HOURS',lambda o:o.update(H))
patch_json('CLD',lambda o:o.update({"구사카베 민예관":[["w",[2],"화요일은 쉬는 날이야 (공휴일이면 다음 날 쉬어)"]]}))
rep('"나가사키현 미술관","나가사키 역사문화박물관"]);','"나가사키현 미술관","나가사키 역사문화박물관","구사카베 민예관"]);')
T=[["진야마에 아침시장","다카야마 진야 바로 앞 광장이야. 미야가와 아침시장이랑은 다른 곳이고 걸어서 10분쯤 떨어져 있어"],
 ["나카바시","다카야마 진야에서 걸어서 2분쯤, 산마치 거리 들어가는 길목에 있어"],
 ["후나사카 주조","산마치 거리 남쪽 끝에 있어. 문 위에 삼나무 공(스기다마)이 달려 있으면 양조장이야"],
 ["다카야마 쇼와관","산마치 거리에서 북쪽으로 한 블록, 가미이치노마치 길에 있어"],
 ["구사카베 민예관","미야가와 아침시장 북쪽 끝에서 걸어서 3분쯤. 요시지마 가문 주택이랑 나란히 붙어 있는데 표는 따로야"],
 ["요시지마 가문 주택","구사카베 민예관 바로 옆 건물이야. 입구가 따로라서 헷갈리기 쉬워"],
 ["사쿠라야마 하치만구","다카야마역에서 걸어서 20분쯤. 축제 수레 회관이 이 신사 경내에 있어"],
 ["다카야마 마을 박물관","산마치 거리에서 동쪽으로 한 블록. 흰 벽 창고 건물이고 무료야"],
 ["히가시야마 절 거리","절 열 몇 곳이 이어진 산책길이야. 오르막이랑 계단이 있고 겨울엔 눈이 쌓여서 미끄러워"],
 ["시로야마 공원","다카야마 진야에서 언덕을 15분쯤 올라가. 산길이라 겨울엔 눈이 깊고 곰 주의 안내가 나오면 가지 마"],
 ["히다 고쿠분지","다카야마역 동쪽 출구에서 걸어서 5분쯤. 삼층탑이 보이면 맞아"],
 ["히다 민속촌","다카야마역 옆 노히 버스센터 1번 승강장에서 '사루보보 버스'를 타고 히다노사토에서 내려. 9분쯤 걸리고 1시간에 두 번쯤 다녀. 걸어가면 30분 넘는 오르막이야"]]
A=' ["우에노 공원","JR'
rep(A,''.join(' '+json.dumps(t,ensure_ascii=False)+',\n' for t in T)+A)
K={"高山濃飛バスセンター":"다카야마 노히 버스센터","飛騨の里":"히다노사토"}
def stko(o):
    for k,v in K.items():o.setdefault(k,v)
patch_json('STKO',stko)
open(p,'w',encoding='utf-8').write(s);print('ok',len(s))
