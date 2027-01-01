"""가짜 OKX 서버 + 시계를 맞춘 크롬. 환경변수 DATA = fetch.py가 만든 파일
   · 스크립트 전체가 { } 안이라 window의 함수를 바꿔도 안쪽 호출은 그대로 → 안에서 eval하는 __ev(글, 값)를 심어 씀
   · Srv(now=시각): 그 시각까지만 있는 시세(실시간 흉내). 안 주면 화면 시계대로
   · 진행 중인 봉을 꼭 넣을 것 — 안 넣으면 마지막 마감봉이 진행 중으로 읽혀 리플레이와 한 봉 어긋남"""
import json,os,re,bisect,datetime,urllib.parse as U
D=json.load(open(os.environ['DATA']));BM={'1m':6e4,'5m':3e5,'15m':9e5,'30m':18e5,'1H':36e5,'4H':144e5};BM={k:int(v) for k,v in BM.items()}
IDX={k:[int(x[0]) for x in v] for k,v in D.items() if k!='inst'}
SRC=open(os.environ.get('HTML',os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../index.html')),encoding='utf-8').read()
HOOK=""";window.__ev=(s,a)=>{const f=eval(s);return typeof f==='function'?f(a):f};
window.__comp=()=>{const strip=o=>JSON.parse(JSON.stringify(o,(k,v)=>typeof v==='number'?+v.toPrecision(10):v));
  for(const c of[alCache,patCache,rngCache,gapCache,cntCache])c.k='';draw();
  return strip({n:C.length,first:C[0].t,vis:C[C.length-2],al:alCache.r,pat:patCache.r,rng:rngCache.r,gap:gapCache.r,cnt:cntCache.r})};
"""
i=SRC.rindex('}\n</script>');HTML=SRC[:i]+HOOK+SRC[i:]
class Srv:
    def __init__(s,now=None):s.now=now;s.hits=[]
    def rows(s,key,after,limit,live,nowms):
        L=D.get(key)
        if not L:return []
        inst,bar=key.split('|');bm=BM[bar];R=L[:bisect.bisect_right(IDX[key],nowms-bm)]
        if live and R and int(R[-1][0])+bm<=nowms:
            c=R[-1][4]
            for b in ('1m','5m'):
                j=bisect.bisect_right(IDX[inst+'|'+b],nowms-BM[b])
                if j:c=D[inst+'|'+b][j-1][4];break
            R=R+[[str(int(R[-1][0])+bm),c,c,c,c,'0','0','0','0']]
        return [x for x in R if not after or int(x[0])<after][-limit:][::-1]
    def route(s,pg):
        def h(r):
            u=U.urlparse(r.request.url);q={k:v[0] for k,v in U.parse_qs(u.query).items()}
            if u.hostname=='app.test':return r.fulfill(body=HTML,content_type='text/html; charset=utf-8') if u.path=='/' else r.fulfill(status=404,body='')
            if u.hostname!='www.okx.com':return r.abort()
            now=pg.evaluate('Date.now()') if s.now is None else s.now;d=[]
            if u.path.endswith('instruments'):d=D['inst'].get(q.get('instId','BTC-USDT-SWAP'),[])
            elif 'candles' in u.path:
                s.hits.append((u.path.split('/')[-1],q.get('instId'),q.get('bar')))
                d=s.rows(q['instId']+'|'+q['bar'],int(q['after']) if 'after' in q else None,int(q.get('limit',100)),'history' not in u.path,now)
            return r.fulfill(json={'code':'0','data':d},headers={'access-control-allow-origin':'*'})
        pg.route('**/*',h)
ALLON={'alA':{'on':'1'},'pat':{'on':'1'},'rng':{'on':'1'},'gap':{'on':'1'},'cnt':{'side':'both'},'rad':{'on':False}}
def mk(b,srv,now,bar='5m',inst='BTC-USDT-SWAP',vp=(1400,900),mobile=False,extra=None):
    cx=b.new_context(viewport={'width':vp[0],'height':vp[1]},device_scale_factor=2 if mobile else 1,has_touch=mobile,is_mobile=mobile,timezone_id='Asia/Seoul',locale='ko-KR',service_workers='block')
    pg=cx.new_page();pg.errs=[];pg.on('pageerror',lambda e:pg.errs.append(str(e)));pg.clock.install(time=datetime.datetime.fromtimestamp(now/1000))
    srv.route(pg);st={'inst':inst,'bar':bar,**ALLON,**(extra or {})}
    pg.add_init_script("if(!localStorage.getItem('qtyCalc'))localStorage.setItem('qtyCalc',%s)"%json.dumps(json.dumps(st)))
    pg.goto('https://app.test/');pg.wait_for_function("window.__ev&&__ev('C.length')>100&&__ev('last')>0",timeout=30000);return pg
