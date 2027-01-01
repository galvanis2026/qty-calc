"""시험용 실제 시세 받기 (OKX) → data.json.  python3 fetch.py <저장할 파일>
   1·5·15분은 시험용, 1H·4H·30m은 자동선 상위 시간봉·장 시간 지표용"""
import json,subprocess,sys,time
OUT=sys.argv[1]
def get(u):
    for k in range(6):
        try:return json.loads(subprocess.run(['curl','-s','-m','20',u],capture_output=True,text=True,check=True).stdout)['data']
        except Exception:time.sleep(1+k)
    raise SystemExit('못 받음 '+u)
out={};now=int(time.time()*1000);I=['BTC-USDT-SWAP','SOL-USDT-SWAP']
for inst in I:
    for bar,n in [('1m',5400),('5m',5400),('15m',3600),('30m',2700),('1H',1500),('4H',1500)]:
        a=now;L=[]
        while len(L)<n:
            d=get(f'https://www.okx.com/api/v5/market/history-candles?instId={inst}&bar={bar}&limit=300&after={a}')
            if not d:break
            L+=d;a=int(d[-1][0]);time.sleep(.12)
        out[inst+'|'+bar]=sorted([x for x in L if x[8]=='1'],key=lambda x:int(x[0]));print(inst,bar,len(out[inst+'|'+bar]),flush=True)
out['inst']={i:get(f'https://www.okx.com/api/v5/public/instruments?instType=SWAP&instId={i}') for i in I}
json.dump(out,open(OUT,'w'))
