import json,sys,subprocess,datetime as d
from concurrent.futures import ThreadPoolExecutor as T
K=d.timezone(d.timedelta(hours=9));hm=lambda t:d.datetime.fromtimestamp(t/1000,K).strftime('%m/%d %H:%M')
def emas(r):
    e=r[0][4];o=[]
    for x in r: e+=(x[4]-e)*2/21;o.append(e)
    return o
def cand(c,e4):   # 유력 후보 「채널 안 반대 돌파 깃발」 (side-flag-setup-1229.md의 규칙 그대로)
    out=[];E0=emas(c);k=len(c)-1
    for s in(-1,1):
        q=[(x[0],x[1],x[2],x[3],x[4]) if s<0 else (x[0],-x[1],-x[3],-x[2],-x[4]) for x in c];E=[v if s<0 else -v for v in E0]
        for b in range(k-1,max(20,k-21),-1):
            _,o,h,l,cl=q[b];av=sum(abs(y[4]-y[1]) for y in q[b-20:b])/20;bp=min(y[3] for y in q[b-20:b])
            if not(cl<o and o-cl>=2*av and cl<bp): continue
            f=q[b+1:];top=max(y[2] for y in f);low=min(y[3] for y in f)
            if top>=bp or any(q[j][4]>=E[j] for j in range(b+1,k+1)) or top-low>h-l: continue
            n=0;rest=False
            for j in range(b+1,k+1):
                if q[j][3]<q[j-1][3]: n+=rest;rest=False
                else: rest=True
            m=max(2*cl-o,max(max(y[1],y[4]) for y in f)+min(min(y[1],y[4]) for y in f)-h)
            x=q[k];r=x[2]-x[3];e=x[3]-.1;st=top+.1;rr=(e-m)/(st-e);opp=(c[k][4]>e4)==(s<0)
            ok=k-b>=5 and rest and 1<=n<=3 and max(y[2] for y in q[k-2:])<=max(y[2] for y in q[b+1:k-2]) and x[4]<x[1] and r>0 and (x[4]-x[3])/r<=1/3
            out.append(dict(d='숏' if s<0 else '롱',b=c[b][0],mult=(o-cl)/av,n=k-b,opp=opp,ok=ok,e=abs(e),st=abs(st),tp=abs(m),rr=rr,bp=abs(bp),L=n+1));break
    return out
def walls(c,p,s):   # 진짜 벽 ③: 앞뒤 30분에서 제일 높은 고점(낮은 저점) 중 그 뒤로 안 깨진 것만. 자동선·갭·EMA는 벽이 아님
    o=[];n=len(c)
    for i in range(6,n-3):
        v=[(x[2] if s>0 else -x[3]) for x in c[i-6:i+7]];w=v[6]
        if w==max(v) and w>s*p and w>=max((x[2] if s>0 else -x[3]) for x in c[i+1:]): o.append(abs(w))
    return sorted(set(o),reverse=s<0)
def boxes(c):   # 깨진 좁은 상자와 리테스트 (구조물 확인용, 셋업 판정 아님)
    k=len(c)-1
    for e in range(k-1,max(70,k-37),-1):          # 상자 마지막 봉, 최근 것부터
        ref=sum(x[2]-x[3] for x in c[e-59:e-9])/50
        for L in range(30,9,-1):
            w=c[e-L+1:e+1];T=max(x[2] for x in w);B=min(x[3] for x in w)
            if T-B>2.5*ref: continue
            x=c[e+1];s=-1 if x[4]<B else 1 if x[4]>T else 0
            if not s: break
            lv=B if s<0 else T;f=c[e+1:];o=dict(d='아래' if s<0 else '위',a=w[0][0],z=w[-1][0],L=L,T=T,B=B,lv=lv,s=s,n=len(f),bt=c[e+1][0])
            back=[y for y in f if s*(y[4]-lv)<0]
            t=[i for i,y in enumerate(f) if i and (y[2]>=lv-.1*ref if s<0 else y[3]<=lv+.1*ref)]
            o['back']=back[0][0] if back else None;o['re']=[f[i][0] for i in t]
            if t and not back and t[-1]>=len(f)-2:   # 방금(마지막 두 봉) 리테스트
                y=f[t[-1]];r=max(y[2]-y[3],1e-9);q=(y[4]-y[3])/r
                if s*(y[4]-y[1])>0 and (q<=1/3 if s<0 else q>=2/3):
                    en=(y[3]-.1) if s<0 else (y[2]+.1);st=(max(v[2] for v in f)+.1) if s<0 else (min(v[3] for v in f)-.1)
                    o['sig']=(y[0],en,st,abs(en-st))
            return o
    return None
def pushes(c,sg):
    v=[(x[2] if sg>0 else -x[3]) for x in c];a=min(range(len(c)),key=lambda i:(c[i][3] if sg>0 else -c[i][2]));rec=[]
    for i in range(max(3,a),len(c)-3):
        if v[i]==max(v[i-3:i+4]) and (not rec or v[i]>v[rec[-1]]):
            if rec and i-rec[-1]<5: rec[-1]=i
            else: rec.append(i)
    return [(hm(c[i][0]),abs(v[i])) for i in rec[-3:]],(len(c)-1-rec[-1] if rec else 999),len(rec)
def main():
    I=sys.argv[1];P=[float(x) for x in sys.argv[2:4]] if len(sys.argv)>3 else None;cut=int(sys.argv[-1]) if len(sys.argv) in(3,5) else 0
    def g(b):
        u=f'https://www.okx.com/api/v5/market/{"history-" if cut else ""}candles?instId={I}&bar={b}&limit=300'+(f'&after={cut}' if cut else '')
        r=json.loads(subprocess.run(['curl','-s','-m','8',u],capture_output=True,text=True).stdout)['data'][::-1]
        ms={'5m':3e5,'15m':9e5,'4H':144e5}[b];r=[(int(x[0]),*map(float,x[1:5]),x[8]) for x in r]
        return [(*x[:5],'1') for x in r if x[0]+ms<=cut] if cut else r
    with T(3) as p: m5,m15,h4=p.map(g,['5m','15m','4H'])
    c=[x for x in m5 if x[5]=='1'];h=[x for x in h4 if x[5]=='1'];e4=emas(h)[-1];now=m5[-1][4]
    print('현재',now,'| 4시간 20 EMA',round(e4,1),'(위)' if now>e4 else '(아래)')
    for n,r in(('5분',m5),('15분',m15)):
        y=[x for x in r if x[5]=='1'];x=y[-1];q=(x[4]-x[3])/max(x[2]-x[3],1e-9)*100;av=sum(z[2]-z[3] for z in y[-20:])/20
        print(n,'마감봉',hm(x[0]),x[1:5],'양봉' if x[4]>x[1] else '음봉',f'종가 자리 {q:.0f}% 길이 {x[2]-x[3]:.1f}(평균 {av:.1f}) | 20 EMA {emas(r)[-1]:.1f}')
        z=y[-20:];Z=emas(y)[-20:];up=sum(v[4]>e for v,e in zip(z,Z));ih=max(range(20),key=lambda i:z[i][2]);il=min(range(20),key=lambda i:z[i][3])
        dn=(z[ih][2]-min(v[3] for v in z[ih:]))/av;ri=(max(v[2] for v in z[il:])-z[il][3])/av
        print(f'   국면 재료: 20봉 중 EMA 위 {up}봉 | 20봉 고점에서 {19-ih}봉째 되돌림 {dn:.1f}배, 저점에서 {19-il}봉째 반등 {ri:.1f}배 (평소 봉 길이 기준, 좁은 채널은 1~3봉·2배 미만)')
    w=c[-144:];hi=max(x[2] for x in w);lo=min(x[3] for x in w);z=(now-lo)/(hi-lo)*100
    print(f'최근 12시간 {lo}~{hi}, 지금 {z:.0f}%','위 1/3' if z>67 else '아래 1/3' if z<33 else '⚠ 가운데')
    q48=c[-50:-2];Ec=emas(c);A5=sum(x[2]-x[3] for x in c[-50:])/50;sl=(Ec[-1]-Ec[-11])/A5;H4,L4=max(x[2] for x in c[-48:]),min(x[3] for x in c[-48:]);z4=(now-L4)/(H4-L4)*100   # 관망 구간 (형 12/30 15:22): 5분 20 EMA가 거의 평평하고 돌파도 없음
    bo='위' if all(x[4]>max(y[2] for y in q48) for x in c[-2:]) else '아래' if all(x[4]<min(y[3] for y in q48) for x in c[-2:]) else ''
    print((f'⏸ 관망 구간: 5분 추세가 안 보임 (20 EMA 10봉 기울기 {sl:+.1f}, 4시간 범위 {L4}~{H4}의 {z4:.0f}%) — 심리적 자본만 쓰는 자리라고 꼭 말할 것. 예외는 범위 끝 1/3의 두 번째 신호뿐' if abs(sl)<1 and not bo else f'▶ 5분 방향 있음: 20 EMA 10봉 기울기 {sl:+.1f}'+(f', 4시간 범위 {bo}로 2봉 마감 돌파' if bo else '')))
    a50=sum(x[2]-x[3] for x in c[-50:])/50;t=c[-20:];H=max(x[2] for x in t)-min(x[3] for x in t)
    if H<=3*a50: print(f'⚠ 형 실수: 좁은 거래범위(20봉 높이가 평소 봉의 {H/a50:.1f}배) — 안에서 들어가지 말 것')
    for sg,nm in((1,'위로'),(-1,'아래로')):
        q,ago,n=pushes(c,sg)
        if n>=3 and ago<=30: print(f'⚠ {nm} 세 번 밀림 {q} 마지막 {ago}봉 전 — 웻지·MTR 의심, 추세 방향 진입 주의')
    print('벽(뚜렷한 고점·저점) 위',walls(c,now,1)[:3],'아래',walls(c,now,-1)[:3])
    o=boxes(c)
    if o:
        sd='숏' if o['s']<0 else '롱';ed='하단' if o['s']<0 else '상단'
        h=f"□ 깨진 좁은 상자 {o['B']}~{o['T']} ({hm(o['a'])}~{hm(o['z'])[6:]}, {o['L']}봉), {hm(o['bt'])[6:]}에 {o['d']}로 깨짐"
        if o['back']: print(h,f"| {hm(o['back'])[6:]}에 상자 안으로 되돌아와 마감 — 돌파 실패(셋업 6번 범위 돌파 실패) 쪽 확인")
        elif not o['re']: print(h,f"| 아직 {ed} {o['lv']} 리테스트 없음 — 되돌아오면 {sd} 신호봉을 볼 자리")
        else: print(h,f"| {ed} {o['lv']} 리테스트 {', '.join(hm(t)[6:] for t in o['re'][-3:])}, 안으로 마감 못 함")
        if o.get('sig'):
            t,en,st,r=o['sig'];g=o['s'];print(f"   ↳ {hm(t)[6:]} {sd} 신호봉: 진입 {en:.1f} 손절 {st:.1f} (거리 {r:.1f}) 1배 {en+g*r:.1f} 2배 {en+2*g*r:.1f} | 앞 벽 {[(v,round(abs(v-en)/r,1)) for v in walls(c,en,g)[:2]]}배 — 국면을 정한 채널선이 앞에 있는지만 더 볼 것")
    F=cand(c,e4)
    for f in F:
        print(('★ 유력 후보 「채널 안 반대 돌파 깃발」' if f['opp'] else '· 옆으로 가는 깃발(큰 방향과 같은 쪽 — 후보 아님)'),f"{f['d']} | 돌파봉 {hm(f['b'])} 몸통 {f['mult']:.1f}배, {f['n']}봉째, 돌파 지점 {f['bp']}",
              f"| 신호봉 나옴: 진입 {f['e']:.1f} 손절 {f['st']:.1f} 측정 이동 {f['tp']:.0f} = {f['rr']:.1f}배{' (1배 미만, 패스)' if f['rr']<1 else ''}" if f['ok'] else '| 아직 신호봉 없음 (두 번째 신호부터, 종가가 봉 끝 1/3)')
    if not F: print('유력 후보 없음')
    if P:
        E,S=P;up=E>S;s=1 if up else -1;b=c[-24:];hi=max(x[2] for x in b);lo=min(x[3] for x in b);z=(E-lo)/(hi-lo)*100;y=c[-60:]
        print(f"[{'롱' if up else '숏'} {E}/{S}] 24봉 안 자리 {z:.0f}%",'⚠ 가운데 1/3' if 33<=z<=67 else '',f'손절 거리 {abs(E-S):.1f}')
        print('앞 벽',[(v,round(abs(v-E)/abs(E-S),1)) for v in walls(c,E,s)[:3]],'배')
if __name__=='__main__': main()
