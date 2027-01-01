"""같은 시각을 실시간으로 본 것과 리플레이로 본 것이 같은가.  DATA=… python3 t1.py [시각 수]"""
import random,sys
from h import *
from playwright.sync_api import sync_playwright
N=int(sys.argv[1]) if len(sys.argv)>1 else 8;random.seed(7);bad=tot=0
with sync_playwright() as p:
    b=p.chromium.launch()
    for inst in ['BTC-USDT-SWAP','SOL-USDT-SWAP']:
        for bar in ['1m','5m','15m']:
            ts=IDX[inst+'|'+bar];bm=BM[bar];rp=mk(b,Srv(),ts[-1]+bm+20000,bar,inst)
            for k in range(N):
                T=ts[random.randrange(2300 if bar!='15m' else 2000,len(ts)-(1 if k else 350))]+bm
                rp.evaluate("t=>__ev('t=>rpSeek(t)',t)",T);R=rp.evaluate('__comp()')
                lv=mk(b,Srv(T),T+500,bar,inst);L=lv.evaluate('__comp()');lv.context.close()
                d=[f for f in R if R[f]!=L[f]];tot+=1;bad+=bool(d);print(inst[:3],bar,T,'다름 '+' '.join(d) if d else '같음',flush=True)
            if rp.errs:print('오류',rp.errs[:3])
            rp.context.close()
print('모두',tot,'다름',bad)
