# 큰 시간대 점검 (주봉·일봉·4시간·1시간). 쓰는 법: python3 big.py BTC-USDT-SWAP [되돌려 볼 시각 ms]
# 국면 이름은 안 정한다(기계로 정하는 것은 시험에서 실패). 재료와 자리만 1초에 뽑는다
import json,sys,subprocess,datetime as d
from concurrent.futures import ThreadPoolExecutor as T
K=d.timezone(d.timedelta(hours=9));hm=lambda t:d.datetime.fromtimestamp(t/1000,K).strftime('%m/%d %H시')
MS={'1Mutc':0,'1Wutc':6048e5,'1Dutc':864e5,'4H':144e5,'1H':36e5};NM={'1Mutc':'월봉','1Wutc':'주봉','1Dutc':'일봉','4H':'4시간','1H':'1시간'}
def ema(r):
    e=r[0][4]
    for x in r: e+=(x[4]-e)*2/21
    return e
def swings(c,s,k):                                     # 앞뒤 k봉에서 제일 높은 고점(s=1) / 낮은 저점(s=-1)
    v=[x[2] if s>0 else -x[3] for x in c];return [i for i in range(k,len(c)-k) if v[i]==max(v[i-k:i+k+1])]
def free(c,s,k,p,r):                                   # 그 뒤로 (지금 봉까지) 꼬리로도 안 깨진 것만, 가까운 순
    v=[x[2] if s>0 else -x[3] for x in r];o=[(abs(v[i]),c[i][0]) for i in swings(c,s,k) if v[i]>s*p and v[i]>=max(v[i+1:])]
    return sorted(o,key=lambda x:abs(x[0]-p))
def main():
    I=sys.argv[1];cut=int(sys.argv[2]) if len(sys.argv)>2 else 0
    def g(b):
        u=f'https://www.okx.com/api/v5/market/{"history-" if cut else ""}candles?instId={I}&bar={b}&limit={100 if cut else 200}'+(f'&after={cut}' if cut else '')
        r=json.loads(subprocess.run(['curl','-s','-m','8',u],capture_output=True,text=True).stdout)['data'][::-1]
        return [(int(x[0]),*map(float,x[1:5]),1 if (int(x[0])+MS[b]<=cut if cut and MS[b] else x[8]=='1') else 0) for x in r]
    with T(5) as p: D=dict(zip(MS,p.map(g,MS)))
    now=D['1H'][-1][4];M=D.pop('1Mutc');end=d.datetime.fromtimestamp((cut or D['1H'][-1][0])/1000,d.timezone.utc);left=(end.replace(day=28)+d.timedelta(4)).replace(day=1).date()-end.date()
    print(f'{I} 지금 {now}'+(f" | 이달 시가 {M[-1][1]}, 지난달 {M[-2][3]}~{M[-2][2]} 종가 {M[-2][4]}"+(' ★ 월말이라 5분봉에서도 자석' if left.days<=2 and any(abs(v-now)<now*.03 for v in(M[-1][1],M[-2][2],M[-2][3],M[-2][4])) else '') if len(M)>1 else ''))
    for b,r in D.items():
        c=[x for x in r if x[5]]
        if len(c)<8: print(f'[{NM[b]}] 봉이 모자람({len(c)}개)');continue
        x=c[-1];av=sum(y[2]-y[3] for y in c[-20:])/len(c[-20:]);q=(x[4]-x[3])/max(x[2]-x[3],1e-9)*100;e=ema(c)
        H=[c[i][2] for i in swings(c,1,3)][-2:];L=[c[i][3] for i in swings(c,-1,3)][-2:]
        st=lambda v:'?' if len(v)<2 else '높아짐' if v[1]>v[0] else '낮아짐'
        up=free(c,1,3,now,r)[:2];dn=free(c,-1,3,now,r)[:2]
        print(f"[{NM[b]}] 마감봉 {hm(x[0])} 시작 {'양봉' if x[4]>x[1] else '음봉'} {x[3]}~{x[2]} 마감 {x[4]} (종가 자리 {q:.0f}%, 길이 평소의 {(x[2]-x[3])/av:.1f}배) | 20 EMA {e:.0f} {'위' if now>e else '아래'}")
        print(f"   큰 고점 {st(H)} {H}, 큰 저점 {st(L)} {L}")
        z=(now-dn[0][0])/(up[0][0]-dn[0][0])*100 if up and dn else None
        print(f"   안 깨진 자리 위 {[(v,hm(t)) for v,t in up]} 아래 {[(v,hm(t)) for v,t in dn]}"+(f" | 그 사이 {z:.0f}% {'위 1/3' if z>67 else '아래 1/3' if z<33 else '가운데'}" if z is not None else ' | 한쪽 자리 없음'))
        if b=='4H':
            near=[(v,t) for v,t in up[:1]+dn[:1] if abs(v-now)<=av/2]
            for v,t in near: print(f"   ★ 4시간 자리 {v}에 가까움 ({abs(v-now):.0f} 떨어짐, 4시간봉 평소 길이 {av:.0f}의 절반 안) — 5분 신호를 볼 곳")
        if b=='1Wutc': print(f"   이번 주 시가 {r[-1][1]} (주 후반 자석), 지난주 {x[3]}~{x[2]}")
if __name__=='__main__': main()
