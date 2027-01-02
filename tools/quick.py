import json,sys,subprocess,datetime as d
from concurrent.futures import ThreadPoolExecutor as T
TK,ND,UN=.1,1,'BTC'   # 호가 한 칸 · 소수 자리 · 수량 단위. main이 종목에 맞춰 바꿈 (BTC가 아닌 종목은 0.1이 너무 큼: SOXL 33.79, 01/01 21시)
P1=lambda v:f'{v:.{ND}f}';PD=lambda v:f'{v:.0f}' if ND<2 else P1(v)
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
            x=q[k];r=x[2]-x[3];e=x[3]-TK;st=top+TK;rr=(e-m)/(st-e);opp=(c[k][4]>e4)==(s<0)
            ok=k-b>=5 and rest and 1<=n<=3 and max(y[2] for y in q[k-2:])<=max(y[2] for y in q[b+1:k-2]) and x[4]<x[1] and r>0 and (x[4]-x[3])/r<=1/3
            out.append(dict(d='숏' if s<0 else '롱',b=c[b][0],mult=(o-cl)/av,n=k-b,opp=opp,ok=ok,e=abs(e),st=abs(st),tp=abs(m),rr=rr,bp=abs(bp),L=n+1));break
    return out
def bigs(c,h,p,s):   # 큰 벽 = 목표와 손익비를 재는 곳: 최근 24시간의 끝 + 4시간봉의 뚜렷한 고점·저점 중 안 깨진 것 (형 12/31 07:14). 지금 움직임의 고점·저점(60봉 안)은 뚫으려고 들어가는 자리라 큰 벽이 아님 (12/31 07:30)
    v=lambda x:x[2] if s>0 else -x[3];o={max(v(x) for x in c[-288:-60])};z=h[-60:]
    for i in range(2,len(z)-2):
        if v(z[i])==max(v(x) for x in z[i-2:i+3]) and v(z[i])>=max(v(x) for x in z[i+1:]): o.add(v(z[i]))
    return sorted((abs(w) for w in o if w>s*p and w>=max(v(x) for x in c[-48:])),reverse=s<0)
def walls(c,p,s):   # 중간 고점(저점): 앞뒤 30분에서 제일 높고 그 뒤로 안 깨진 것. 들어간 뒤 움직임을 볼 곳일 뿐, 진입을 정하거나 배수를 재는 데 쓰지 않음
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
                    en=(y[3]-TK) if s<0 else (y[2]+TK);st=(max(v[2] for v in f)+TK) if s<0 else (min(v[3] for v in f)-TK)
                    o['sig']=(y[0],en,st,abs(en-st))
            return o
    return None
def gapline(c,P):   # 돌파의 나이와 갭 (형 12/30 17:34, breakout-gap-order-1230.md). 측정갭·소진갭은 갭이 닫히기 전에는 모름(11A-5, 11B-14) → 판정이 아니라 재료
    n=len(c);best=None
    for s in(1,-1):
        q=[(x[0],*x[1:5]) if s>0 else (x[0],-x[1],-x[3],-x[2],-x[4]) for x in c];last=-99
        for i in range(max(70,n-140),n):
            _,o,h,l,k=q[i];bp=max(y[2] for y in q[i-48:i]);ab=sum(abs(y[4]-y[1]) for y in q[i-20:i])/20
            if k>bp and k-o>=1.5*ab and i-last>=20: last=i;ev=(i,bp)
        if last>=n-40 or last>=n-100 and all(y[4]>ev[1] for y in q[last+1:]):   # 40봉이 지나도 갭이 종가로 안 닫혔으면 계속 보여 줌
            if not best or last>best[1]: best=(s,last,ev[1],q)
    if not best: print('◆ 살아 있는 돌파 없음 (최근 40봉 안에 4시간 범위를 넘은 돌파도, 안 닫힌 갭도 없음) — 돌파 매매 아님');return
    s,i,bp,q=best;a=sum(y[2]-y[3] for y in q[i-20:i])/20;lo=min(range(i-60,i+1),key=lambda j:q[j][3]);leg=q[lo][3];j=i
    while j>i-12 and q[j][3]>q[j-1][3] and q[j][2]>q[j-1][2]: j-=1
    sp=min(y[3] for y in q[j:i+1]);f=q[i+1:];A=abs;pb=min([y[3] for y in f] or [q[i][4]]);op=pb>bp;top=max(y[2] for y in q[i:])
    if any(y[4]<sp for y in f): print(f"◆ {hm(q[i][0])[6:]} {'위' if s>0 else '아래'} 돌파는 끝남: 돌파 시작점 {A(sp)} 밖으로 되돌아와 마감");return
    mm=(bp+pb if op else 2*bp)-leg;x=q[i];big=x[2]-x[3]>=max(y[2]-y[3] for y in q[i-20:i])
    E=[t for t,v in(('레그 바닥에서 10봉 넘음',i-lo>=10),('20봉 중 가장 큰 봉',big),('돌파봉 꼬리 1/4 이상',x[2]-x[4]>=.25*(x[2]-x[3])),('다음 봉이 반대색',bool(f) and f[0][4]<f[0][1]),('측정 이동 목표에 닿음',top>=mm)) if v]
    print(f"◆ 돌파 {hm(x[0])[6:]} {'위' if s>0 else '아래'}로: 레그 시작 {A(leg)}({hm(q[lo][0])[6:]})에서 {i-lo}봉째에 돌파, 지금 {n-1-lo}봉째 | 돌파 지점 {A(bp)}, 눌림 끝 {A(pb)} → 갭 {'열림 '+P1(pb-bp) if op else '꼬리로 닫힘'+(' · 종가도 안으로 마감(소진갭)' if any(y[4]<bp for y in f) else ' · 종가는 아직 밖')}")
    print(f"   측정갭이면 목표 {P1(A(mm))}{'(닿음)' if top>=mm else ''} | 5분봉이 {A(bp)} 안으로 마감하면 소진갭 | 소진 쪽 모양 {len(E)}/5 {E} — 모양 개수로는 결과가 안 갈렸음, 목표를 정하는 재료로만")
    if len(f)>=12:   # 돌파 뒤 옆으로 간 범위에서의 자리 (12/30 17:10 롱을 놓친 까닭: 돌파 전 레그까지 섞어 재서 위 1/3로 나왔음)
        hi=max(y[2] for y in c[i:]);dn=min(y[3] for y in c[i+1:]) if s>0 else min(y[3] for y in c[i:])
        if s<0: hi=max(y[2] for y in c[i+1:])
        w=hi-dn;z=(c[-1][4]-dn)/w*100;v=(min(y[3] for y in c[-2:])-dn)/w*100;u=(max(y[2] for y in c[-2:])-dn)/w*100
        print(f"   돌파 뒤 범위 {dn}~{hi} ({len(f)}봉, 평소 봉의 {w/a:.1f}배): 지금 {z:.0f}%, 방금 두 봉의 저점 {v:.0f}%·고점 {u:.0f}%"+(' ★ 아래 1/3 — 두 번째 바닥에서 양봉 마감이면 셋업 5번 롱 자리, ⏸여도 말할 것. 단 고점은 낮아지고 저점은 높아지는 중(좁아지는 횡보)이면 하지 말자' if v<=33 and w>=2.5*a else '')+(' ★ 위 1/3 — 두 번째 꼭대기에서 음봉 마감이면 셋업 5번 숏 자리, 롱은 안 삼' if u>=67 and w>=2.5*a else '')+f" | 미리 줄 자리: 롱 {dn}~{P1(dn+w/3)}, 숏 {P1(hi-w/3)}~{hi}, 밖으로 5분봉 2개 마감하면 첫 눌림")
    if P and (P[0]>P[1])==(s>0):
        e,st=s*P[0],s*P[1];o=[]
        for nm,v in(('짧은 손절(지금)',st),('돌파 지점 밖',min(bp,st)-TK),('돌파 시작점 밖',min(sp,bp)-TK)): o.append(f"{nm} {P1(A(v))} 거리 {PD(e-v)} → 측정 이동까지 {(mm-e)/(e-v):.1f}배")
        print('   '+' | '.join(o)+' — 짧으면 스윙형(2배 이상), 길면 확률형(1배)')
def rng(c):   # 레이더 rngCalc와 같은 거래범위 상자 — 마지막 봉까지 살아 있는 것의 (바닥, 꼭대기)
    N=len(c);H=[x[2] for x in c];L=[x[3] for x in c];C=[x[4] for x in c];O=[x[1] for x in c];S=[0]
    for h,l in zip(H,L): S.append(S[-1]+h-l)
    act=None;end=-1
    def find(i,ra,lim):
        hi,lo=H[i],L[i]
        for n in range(1,lim+1):
            j=i-n+1
            if j<0: break
            hi=max(hi,H[j]);lo=min(lo,L[j])
            if n>=20 and hi-lo>=3*ra and abs(C[i]-O[j])<=.33*(hi-lo):
                up,dn=lo+(hi-lo)*2/3,lo+(hi-lo)/3;last=alt=0
                for k in range(j,i+1):
                    a,b=H[k]>=up,L[k]<=dn;z=(1 if C[k]>=(up+dn)/2 else -1) if a and b else 1 if a else -1 if b else 0
                    if z: alt+=last!=0 and z!=last;last=z
                if alt>=3: return n,hi,lo
    for i in range(50,N):
        ra=(S[i+1]-S[i-49])/50 or 1e-9;tol=.25*ra
        if act:
            d=1 if C[i]>act['t']+tol else -1 if C[i]<act['b']-tol else 0
            if d:
                if act['o']==0 or d!=act['d']: act.update(o=1,d=d,k=i)
                else: act['o']+=1
                if act['o']>=5: end=act['k'];act=None
            else:
                act['o']=0;r3=(act['t']-act['b'])/3
                if H[i]>=act['t']-r3: act['lu']=i
                if L[i]<=act['b']+r3: act['ld']=i
                hn=max(H[max(0,i-39):i+1]);ln=min(L[max(0,i-39):i+1]);nb=min(ln,act['t']-act['h']*.5);nt=max(hn,act['b']+act['h']*.5);did=False
                if i-act['ld']>40 and nb>act['b']: act['b']=nb;did=True
                elif i-act['lu']>40 and nt<act['t']: act['t']=nt;did=True
                if did: act['lu']=act['ld']=i
        if not act:
            f=find(i,ra,min(150,i-end)) if min(150,i-end)>=20 else None
            if f: act=dict(t=f[1],b=f[2],h=f[1]-f[2],o=0,d=0,k=-1,lu=i,ld=i)
    return (act['b'],act['t']) if act else None
def arbox(I,c,now):   # AR박스 (형 12/30 21:32: 거래범위는 눈으로, AR박스 중심으로 그린다). 빨간 선 = 레이더와 같음(최근 7일 15분봉 거래량 상위 3%)
    def f(k):
        u=f'https://www.okx.com/api/v5/market/history-candles?instId={I}&bar=15m&limit=300&after={int(now-k*27e7)}'
        return json.loads(subprocess.run(['curl','-s','-m','8',u],capture_output=True,text=True).stdout).get('data',[])
    with T(3) as p: r=sorted({int(x[0]):(int(x[0]),*map(float,x[1:5]),float(x[6])) for d in p.map(f,(0,1,2)) for x in d if int(x[0])+9e5<=now}.values())[-672:]
    if len(r)<336: return None
    red=sorted(x[5] for x in r)[int(.97*len(r))];A=sum(x[2]-x[3] for x in r[-50:])/50
    for i in range(len(r)-1,max(24,len(r)-97),-1):   # 하루 안의 마지막 빨간 선 봉
        if r[i][5]<red: continue
        w=r[i-24:i];s=1 if r[i][2]>=max(x[2] for x in w) else -1 if r[i][3]<=min(x[3] for x in w) else 0
        if not s: continue
        q=[(x[2],x[3]) if s>0 else (-x[3],-x[2]) for x in r];z=q[i][0];e=None;ok=False
        for j in range(i+1,len(r)):
            if e is None or q[j][1]<q[e][1]:
                if not ok: e=j;continue
            if not ok and z-q[e][1]>=A and q[j][0]-q[e][1]>=.33*(z-q[e][1]): ok=True;break
        z0=abs(z);o1=abs(q[e][1]) if e is not None else None;d=dict(s=s,t=r[i][0],v=r[i][5],red=red,z=z0,o=o1,ok=ok)
        if ok:
            lo,hi=min(z0,o1),max(z0,o1);n=0;g=0
            for x in reversed([x for x in c if x[0]>r[e][0]]):
                k=1 if x[4]>hi else -1 if x[4]<lo else 0
                if not k or g and k!=g: break
                g=k;n+=1
            d.update(lo=lo,hi=hi,out=g*n)
        return d
    return dict(red=red)
def arline(a,now):
    if not a: print('▣ AR박스: 15분봉 자료를 못 받음');return None
    if 's' not in a: print(f"▣ AR박스 없음 — 하루 안에 끝자리에서 빨간 선(15분 {a['red']:.0f} {UN})을 넘은 봉이 없음. 형이 눈으로 그린 박스를 쓸 것");return None
    h=f"▣ AR박스 ({'오르다' if a['s']>0 else '내리다'} 터짐, {hm(a['t'])} 15분봉 {a['v']:.0f} {UN} > 빨간 선 {a['red']:.0f}): 0 {a['z']}"
    if not a['ok']: print(h+f" · 1은 아직 안 정해짐 (지금까지 {a['o']})");return None
    lo,hi=a['lo'],a['hi'];n=a['out'];print(h+f" · 1 {a['o']} · 중심 {P1((lo+hi)/2)} | 지금 {(now-lo)/(hi-lo)*100:.0f}%"+(f" · 5분봉 {abs(n)}개째 {'위' if n>0 else '아래'}에서 마감" if n else ' · 안에 있음'))
    return None if abs(n)>=5 else (lo,hi)
def legs(c,ar=None):   # 선으로 세는 H·L (형 12/30 19:58, leg-h2-rule-1230.md). 레이더 legCalc·legAdv와 같은 규칙(한쪽을 고치면 같이). 박스만 다름: 여기는 AR박스가 있으면 그것 먼저
    n=len(c);S=[0]
    for x in c: S.append(S[-1]+x[2]-x[3])
    P=[];d=1;hi=lo=20
    for i in range(20,n):
        t=1.5*(S[i]-S[i-20])/20
        if d>0:
            if c[i][2]>=c[hi][2]: hi=i
            elif c[hi][2]-c[i][3]>=t: P.append((hi,1));d=-1;lo=min(range(hi+1,i+1),key=lambda j:c[j][3])
        elif c[i][3]<=c[lo][3]: lo=i
        elif c[i][2]-c[lo][3]>=t: P.append((lo,-1));d=1;hi=max(range(lo+1,i+1),key=lambda j:c[j][2])
    P.append((hi if d>0 else lo,d));out=[];b=rng(c)
    for s in(1,-1):
        q=[(x[0],*x[1:5]) if s>0 else (x[0],-x[1],-x[3],-x[2],-x[4]) for x in c];T=max(range(max(0,n-40),n),key=lambda j:q[j][2])
        E=[i for i,z in P if i>T and z==-s];k=len(E);nm='H' if s>0 else 'L';A=abs;o=dict(s=s,T=T,E=E,run=bool(E) and P[-1]==(E[-1],-s),sig=None)
        if 1<=k<=4 and P[-1][0]>=E[-1]:
            g=None
            for j in range(E[-1],min(n-1,E[-1]+2)+1):
                x,y=q[j],q[j-1];r=x[2]-x[3]
                if not(r>0 and x[4]>x[1] and (x[4]-x[3])/r>=.65): continue
                st=x[4]-x[1]>=r/3 and (x[4]-x[3])/r>=2/3 and (x[2]-x[4])/r<=.25 and x[4]>y[4]
                if g is None or st and not g[1]: g=(j,st)
            if g and n-1-g[0]<=2: o['sig']=g
        r=o['sig'][0] if o['sig'] else n-1;w=c[max(0,r-59):r+1];bx=(*ar,'AR박스') if ar else (min(b[0],c[r][3]),max(b[1],c[r][2]),'거래범위 상자') if b else None
        if not bx and r>=60:
            l,h=min(x[3] for x in w),max(x[2] for x in w)
            if h>l and A(c[r][4]-w[0][4])<.35*(h-l): bx=(l,h,'최근 60봉 범위')
        o['bx']=bx
        if o['sig'] and bx:
            W=bx[1]-bx[0];a=(S[r+1]-S[r-49])/50;tl=.25*a/W;e,g=q[E[-1]][3],q[r][2];B,U=(bx[0],bx[1]) if s>0 else (-bx[1],-bx[0]);pe,pg=(e-B)/W,(g-B)/W;sw=B-.25*a
            o['v']='하지 말자 — 선이 박스 끝 1/3까지 안 감' if pe>1/3+tl else f'선 {nm}2 기다리기 — 첫 선만 끝남' if k<2 else '패스 — 들어갈 값이 박스 가운데를 넘음, 진입가를 당기지 말 것' if pg>.5+tl else '신호봉이 약함 — 강한 봉을 기다림' if not o['sig'][1] else f'이제부터 볼 자리 (들어가라는 뜻 아님) — 박스 밖 손절 {P1(A(sw))}, 거리 {P1(g-sw)}, 반대쪽 끝까지 {(U-g)/(g-sw):.1f}배, 물량은 그만큼 줄임'
        out.append(o)
    return out
def grade(c,o,E):   # EMA 등급 (형 12/30 22:47 확인): 진입가(신호봉 끝)와 5분·15분 20 EMA. 막는 규칙이 아니라 등급. 1년 반: 둘 다 뒤 60%, 하나만 앞 59%, 둘 다 앞 55%, 15분이 멀리 앞 51%
    s=o['s'];x=c[o['sig'][0]];p=x[2] if s>0 else x[3];a=sum(y[2]-y[3] for y in c[-50:])/50;d5,d15=(s*(v-p)/a for v in E);u,w=('위','아래') if s>0 else ('아래','위')
    g=f'하지 말자 (15분 EMA가 멀리 {u})' if d15>2 else f'제일 좋은 자리 (둘 다 {w})' if d5<=0 and d15<=0 else f'보통 (둘 다 {u} — 귀찮으면 보내도 됨)' if d5>0 and d15>0 else f'괜찮음 (하나만 {u})'
    return f" | EMA 등급: {g} · 5분 {PD(E[0])}, 15분 {PD(E[1])}, 진입가 {p}"
def legline(c,ar=None,em=None):
    for o in legs(c,ar):
        s,E=o['s'],o['E'];nm='H' if s>0 else 'L';p=lambda i:c[i][3] if s>0 else c[i][2];T=c[o['T']]
        print(f"{'↘' if s>0 else '↗'} 선으로 센 {nm} ({'고점' if s>0 else '저점'} {hm(T[0])[6:]} {T[2] if s>0 else T[3]}부터): "+(', '.join(f"{nm}{k+1}{'?' if o['run'] and k==len(E)-1 else ''} {hm(c[i][0])[6:]} {p(i)}" for k,i in enumerate(E[:5])) or '아직 없음')+(' · 5개째라 세기 중단' if len(E)>4 else '')+(f" | {o['bx'][2]} {o['bx'][0]}~{o['bx'][1]}" if o['bx'] else '')
              +(f" | {hm(c[o['sig'][0]][0])[6:]} 신호봉({'강함' if o['sig'][1] else '약함'}) → {o.get('v','박스 아님, 추세 쪽 셋업으로 볼 것')}" if o['sig'] else '')+(grade(c,o,em) if em and o['sig'] and o['sig'][1] and '볼 자리' in o.get('v','') else ''))
def pbline(c,h):   # 강한 움직임의 절반 되돌림 (형 12/31 07:20). 강의 30D-3·31A-6·09A-10: 강한 추세의 50% 되돌림에서 양봉(음봉) 너머 스톱. 6배·12봉·38~62%는 Claude 값, 성적은 안 세어 봄
    n=len(c);a=sum(x[2]-x[3] for x in c[-60:-10])/50
    for s in(1,-1):
        q=[(x[0],*x[1:5]) if s>0 else (x[0],-x[1],-x[3],-x[2],-x[4]) for x in c];T=max(range(n-24,n),key=lambda j:q[j][2]);H=q[T][2];L=T
        for j in range(T,max(0,T-60),-1):
            if j<L and q[j][2]-q[L][3]>.25*(H-q[L][3]) and q[j][3]>q[L][3]: break
            if q[j][3]<=q[L][3]: L=j
        w=H-q[L][3]
        if w<6*a or T-L>12 or T==n-1: continue
        A=abs;lo=min(x[3] for x in q[T+1:]);z=(H-lo)/w*100;x=q[-1];r=max(x[2]-x[3],1e-9);d=(x[4]-x[3])/r;t=(min(x[1],x[4])-x[3])/r;b=(x[4]-x[1])/r;u=(x[2]-max(x[1],x[4]))/r
        if z<25 or z>75: continue
        hit=min(y[3] for y in q[-3:])<=H-.38*w and 38<=z<=62;sig=b>0 and d>=2/3 and u<=.25 and (t>=1/3 or b>=1/3)
        m=f"◎ 강한 {'상승' if s>0 else '하락'} {A(q[L][3])}({hm(q[L][0])[6:]})→{A(H)}({hm(q[T][0])[6:]}, {T-L}봉, 평소 봉의 {w/a:.0f}배)의 {PB(z/100)} · 절반 {P1(A(H-w/2))}"+(' · 얕은 되돌림이라 앞 고점(저점)까지로 재면 손익비가 나쁜 게 당연함, 그걸로 막지 말 것' if z<45 else '')
        if hit and sig:
            e=x[2]+TK;st=lo-TK;print(m+f" ★ 절반 근처에서 신호봉(종가 자리 {d*100:.0f}%, {'아래' if s>0 else '위'}꼬리 {t*100:.0f}%, 몸통 {b*100:.0f}%) → 첫 신호(H1·L1)여도 들어갈 자리, H2를 기다리라고 막지 말 것 | 진입 {P1(A(e))} 손절 {P1(A(st))} 거리 {PD(e-st)} · 큰 벽 {[(v,round(A(v-A(e))/(e-st),1)) for v in bigs(c,h,A(e),s)[:2]]}배"+(' · 단 ⚠ 세 번 밀림이 같이 떠 있음, 추세 끝이면 스캘핑만' if pushes(c,s)[2]>=3 and pushes(c,s)[1]<=30 else ''))
        else: print(m+(' — 절반 근처, 신호봉 기다림' if hit else ''))
def pushes(c,sg):
    v=[(x[2] if sg>0 else -x[3]) for x in c];a=min(range(len(c)),key=lambda i:(c[i][3] if sg>0 else -c[i][2]));rec=[]
    for i in range(max(3,a),len(c)-3):
        if v[i]==max(v[i-3:i+4]) and (not rec or v[i]>v[rec[-1]]):
            if rec and i-rec[-1]<5: rec[-1]=i
            else: rec.append(i)
    return [(hm(c[i][0]),abs(v[i])) for i in rec[-3:]],(len(c)-1-rec[-1] if rec else 999),len(rec)
def zz(c):   # 선(레그)의 꺾인 점: legs와 같은 규칙(평소 봉 1.5개 넘게 되돌리면 꺾임). (번호, 1=고점 -1=저점), 마지막은 가는 중
    S=[0];P=[];d=1;hi=lo=20
    for x in c: S.append(S[-1]+x[2]-x[3])
    for i in range(20,len(c)):
        t=1.5*(S[i]-S[i-20])/20
        if d>0:
            if c[i][2]>=c[hi][2]: hi=i
            elif c[hi][2]-c[i][3]>=t: P.append((hi,1));d=-1;lo=min(range(hi+1,i+1),key=lambda j:c[j][3])
        elif c[i][3]<=c[lo][3]: lo=i
        elif c[i][2]-c[lo][3]>=t: P.append((lo,-1));d=1;hi=max(range(lo+1,i+1),key=lambda j:c[j][2])
    return P+[(hi if d>0 else lo,d)]
def brk(c):   # 살아 있는 5분봉 돌파 (gapline과 같은 규칙): (방향, 번호, 돌파 지점, 시작점, 끝났나)
    n=len(c);best=None
    for s in(1,-1):
        q=[(x[0],*x[1:5]) if s>0 else (x[0],-x[1],-x[3],-x[2],-x[4]) for x in c];last=-99
        for i in range(max(70,n-40),n):
            _,o,h,l,k=q[i];bp=max(y[2] for y in q[i-48:i]);ab=sum(abs(y[4]-y[1]) for y in q[i-20:i])/20
            if k>bp and k-o>=1.5*ab and i-last>=20: last=i;bb=bp
        if last>0 and (not best or last>best[1]):
            j=last
            while j>last-12 and q[j][3]>q[j-1][3] and q[j][2]>q[j-1][2]: j-=1
            sp=min(y[3] for y in q[j:last+1]);best=(s,last,abs(bb),abs(sp),any(y[4]<sp for y in q[last+1:]))
    return best
def rsi15(m15,n=14):
    c=[x[4] for x in m15 if x[5]=='1'];u=d_=0;o=[None]*len(c)
    for i in range(1,len(c)):
        g=max(c[i]-c[i-1],0);l=max(c[i-1]-c[i],0)
        if i<=n: u+=g/n;d_+=l/n
        else: u=(u*(n-1)+g)/n;d_=(d_*(n-1)+l)/n
        if i>=n: o[i]=100-100/(1+u/max(d_,1e-9))
    return o
PB=lambda z:f'{z*100:.0f}% 빠짐(100→{100-z*100:.0f})'   # 되돌림은 늘 이렇게 두 숫자로 (형 12/31 10:53: 100까지 올랐다가 60이면 40만 빠진 것. 숫자 하나만 쓰면 헷갈림)
SAY={'1':'앞 고점(저점)은 넘으려고 들어가는 곳, 손익비는 그 너머로 잼 · 끌고 가기','2':'망설이면 못 타는 자리, H1에 들어감 · 끌고 가기','3':'H2까지 기다리는 자리 · 끌고 가기','4':'먹을 것이 정해진 자리, 추세 고점(저점) 위에서 전량 · 스캘핑',
 '5':'끝에서 제일 세 보이는 게 정상, 신호봉 마감 뒤에만 · 가운데→반대쪽 끝','6':'뚫은 사람들이 갇힘, 손절은 뚫은 꼬리 끝 · 가운데→반대쪽 끝','△':'안에서는 안 함, 위아래 알람만 · 밖 2개 마감이면 되돌림, 10봉 안에 되돌아오면 반대',
 'F':'마지막 한 입, 스캘핑만: 전량 · 익절은 앞 고점(저점) 앞에 박고 안 옮김 · 이거 관리하다 뒤의 추세 전환을 놓칠 수 있음, 끝나면 바로 반대쪽(셋업 7번) 준비','7':'열 번에 네 번 맞고 크게 먹는 자리, 세 번까지 · 2배에서 3분의 1, 나머지 스윙','8':'15분 20 EMA에서 절반은 반드시 정리 · 1번만','M':'가운데라 이름 붙일 셋업이 없음 — 하지 말자'}
def setups(c,m15,ab,now):   # 셋업 후보 (형 12/31 09:42 "상의할 때 이게 어떤 셋업인지 딱 결정을 해야 돼, 거기서부터 시작"). 잰 값으로 뽑은 재료일 뿐, 이름은 Claude가 캡처를 보고 정하고 형이 고름. 규칙과 할 말은 claude/1-setup-talk.md
    n=len(c);a=sum(x[2]-x[3] for x in c[-50:])/50;E0=emas(c);Z=zz(c);B=brk(c);out=[];notes=[];nm={1:'롱',-1:'숏'};tight={}
    box=(ab['lo'],ab['hi'],'AR박스') if ab and ab.get('ok') and abs(ab['out'])<5 else None
    if not box:
        r=rng(c)
        if r: box=(*r,'거래범위')
    for s in(1,-1):
        q=[(x[0],*x[1:5]) if s>0 else (x[0],-x[1],-x[3],-x[2],-x[4]) for x in c];E=[s*v for v in E0];T=max(range(n-60,n),key=lambda j:q[j][2]);H=q[T][2];L=T
        for j in range(T,max(0,T-200),-1):   # 추세 시작 = 거꾸로 가며 62% 넘게 되돌린 곳 앞
            if j<L and q[j][2]-q[L][3]>.62*(H-q[L][3]) and L<T-3: break
            if q[j][3]<=q[L][3]: L=j
        W=H-q[L][3];L0=L;fresh=False
        if B and B[0]==s and not B[4] and L<=B[1]<=T and n-1-B[1]<=40 and s*B[3]-q[L][3]<.35*W:   # 바닥에서 갓 나온 돌파면 추세 나이는 돌파가 시작된 봉부터 셈 (09강: 돌파가 나오면 처음부터 다시 셈). 오래 내려온 끝의 늦은 돌파는 원래 나이 그대로
            L=min(range(max(L,B[1]-12),B[1]+1),key=lambda j:q[j][3]);fresh=True
        lb=T-L;hs=[i for i,z in Z if z==s and L<i<=T];pu=0;m=-1e18
        for i in hs:
            if q[i][2]>m: pu+=1;m=q[i][2]
        if T not in hs: pu+=1
        since=n-1-T;dp=(H-min(x[3] for x in q[T:]))/a;pb=dp*a/max(W,1e-9);ff=lb>=20 and pu>=3 and W>=6*a;cl=max(x[2]-x[3] for x in q[max(0,T-2):T+1])>=3*sum(x[2]-x[3] for x in q[max(0,T-32):T-2])/30 and n-1-T>=8;k=next((len(o['E']) for o in legs(c,box[:2] if box else None) if o['s']==s),0);hn=('H' if s>0 else 'L')+str(k) if k else '아직 안 밀림'
        ps=pushes(c,s);wp=(f' · ⚠ {ps[2]}번 밀린 뒤(추세 끝이면 최종 깃발)' if ps[2]>=3 and ps[1]<=30 and not fresh else '');w0=wp;hf=lambda v:' · 절반을 훌쩍 넘겨 되돌림, 힘이 약해진 쪽' if v>.62 else '';wp+=hf(pb);up=sum(q[i][4]>E[i] for i in range(n-20,n));sl=(E[-1]-E[-11])/a;tch=min([(q[i][3]-E[i])/a for i in range(max(T+1,n-5),n)] or [9]);d3=max(0,H-min([x[3] for x in q[T+1:]] or [H]))/a;p3=d3*a/max(W,1e-9);clr=all(q[i][3]>E[i] for i in range(n-10,n))
        hh=[i for i,z in Z[:-1] if z==s][-2:];ll=[i for i,z in Z[:-1] if z==-s][-2:];st=len(hh)==2 and len(ll)==2 and q[hh[1]][2]>q[hh[0]][2] and q[ll[1]][3]>q[ll[0]][3]   # 계단: 고점도 저점도 높아짐
        i0=max(min(L,ll[0]) if st else L,n-120);i0=min(range(i0,T+1),key=lambda j:E[j]);mx=-1e18;dip=0
        for v in E[i0:]: mx=max(mx,v);dip=max(dip,(mx-v)/a)
        dv=max((E[i]-q[i][4])/a for i in range(T,n));w3=[t for t,v in((f'20 EMA가 물결침 {dip:.1f}배',dip>=.5),(f'EMA를 깊게 뚫음 {dv:.1f}배',dv>=1),('절반 넘게 되돌림',p3>.5)) if v];wide=len(w3)>1;ws=f" · 넓은 표시 {len(w3)}/3"+(f"({', '.join(w3)})" if w3 else '')   # 3번과 4번 가르기 (형 2027-01-02 18:09): 셋 중 둘 이상이면 넓은 채널(4번), 애매하면 4번처럼. 평소 봉 .5배·1배는 Claude 임시값. 3·4번의 되돌림(d3·p3·tch)은 고점 봉 다음 봉부터 잼: 전에는 고점을 찍은 큰 봉의 길이까지 되돌림으로 세서 치솟는 중에도 3번이 나왔음
        if up>=14 or sl>=1:
            no=[t for t,v in((f'되돌림 {since}봉',since>3),(f'평소 봉의 {dp:.1f}배',dp>=2),('20 EMA에 닿음',not clr)) if v];tight[s]=no
            if since>=1 and not no and sl>=1 and not ff: out.append((2,'2',f'좁은 채널 되돌림 {nm[s]}: 되돌림 {since}봉 {dp:.1f}배, 20 EMA 안 닿음'+wp))
            elif no and since<=20 and tch<=.25 and .25<=p3<=.8 and sl>=.5 and not ff: out.append((4,'4',f'넓은 채널 되돌림 {nm[s]}: {since}봉 {d3:.1f}배, {PB(p3)}'+ws) if wide else (3,'3',f'보통 채널 되돌림 {nm[s]}: 20 EMA까지 {PB(p3)}, 선으로 {hn}'+ws+w0+hf(p3)))
        if cl and not ff and pb<=.6 and W>=6*a: out.append((.4,'F',f"최종 깃발? {nm[s]} 쪽: 추세는 짧지만 큰 봉(클라이맥스) 뒤 {since}봉째 옆으로, 앞 {'고점' if s>0 else '저점'} {abs(H)}"))
        if ff and pb<=.6 and since<=40 and (since>=3 or dp>=1): out.append((0,'F',f"최종 깃발? {nm[s]} 쪽: 추세 {lb}봉, {pu}번 밀림, 끝에서 {since}봉째 쉬는 중, {PB(pb)}, 앞 {'고점' if s>0 else '저점'} {abs(H)}"))
        if B and B[0]==s and not B[4] and B[1]<n-1 and since>=1 and pb<.95: out.append((1.5 if ff else .3 if fresh else 1,'1',f"돌파 되돌림 {nm[s]}: {hm(c[B[1]][0])[6:]} 돌파 뒤 {n-1-B[1]}봉째, {PB(pb)}, 선으로 {hn}, 끝나는 선 {B[3]}"+(' · 갓 나온 돌파' if fresh else '')+(' · 오래된 추세 끝의 늦은 돌파, 최종 깃발로 부를 것' if ff else wp)))
        if st and d3>=2 and .33<=p3<=.9 and (wide or w3 and tch<=.25 and sl<.5 and not ff) and not any(o[1] in '234' for o in out if nm[s] in o[2]): out.append((4,'4',f'넓은 채널 되돌림 {nm[s]}: {since}봉 {d3:.1f}배, {PB(p3)}'+ws+('' if wide else f' · 애매해서 4번처럼 봄(EMA 기울기 {sl:+.1f})')))
        # 7번: 반대쪽(-s로 가려는) 추세 반전 재료 = 이 방향 추세의 극점 T, 거기서 EMA 넘는 반응, 33% 이상 재시험
        for e in [i for i,z in Z if z==s and L0<i<=T-8 and T>=n-4 and 0<=H-q[i][2]<=1.2*a][-1:]:   # 같은 자리를 다시 시험하는 중(이중 바닥·새 저점)
            rd=q[e][2]-min(x[3] for x in q[e:T+1])
            if rd>=3*a and any(q[i][3]<E[i] for i in range(e,T)): out.append((.5,'7',f"MTR {nm[-s]}: {hm(c[e][0])[6:]} {'고점' if s>0 else '저점'} {abs(q[e][2])}을 {T-e}봉 만에 다시 시험, {'같은 높이' if H-q[e][2]<=.25*a else ('HH' if s>0 else 'LL')+'(차선)'} — 추세선을 먼저 깼는지는 그림에서 확인"))
        lb=T-L0;W=H-q[L0][3]
        if lb>=20 and W>=6*a and since>=8:
            R=min(range(T,n),key=lambda j:q[j][3]);rd=H-q[R][3]
            if R-T>=4 and rd>=3*a and q[R][3]<E[R] and R<n-1:
                rt=max(x[2] for x in q[R:]);z=(rt-q[R][3])/rd
                if z>=.33 and rt<=H+a:
                    t='같은 높이' if abs(rt-H)<=.25*a else ('LH' if s>0 else 'HL')+'(기본)' if rt<H else ('HH' if s>0 else 'LL')+'(차선)'
                    out.append((.5,'7',f"MTR {nm[-s]}: {'고점' if s>0 else '저점'} {abs(H)}에서 {rd/a:.1f}배 반응한 뒤 {z*100:.0f}% 재시험, {t} — 추세선을 먼저 깼는지는 그림에서 확인"))
    if box:
        w=box[1]-box[0];z=(now-box[0])/w*100;hb=[(1 if x[4]>box[1] else -1 if x[4]<box[0] else 0) for x in c[-11:]];ot=next((v for v in reversed(hb[:-1]) if v),0)
        if hb[-1]==0 and ot and any(hb[-6:-1]) and (z>=50 if ot>0 else z<=50): out.append((.8,'6',f"범위 돌파 실패 {nm[-ot]}: {box[2]} {'위' if ot>0 else '아래'}로 나갔다가 안에서 마감"))
        if 0<=z<=33 or 67<=z<=100: out.append((5,'5',f"범위 끝 반전 {'롱' if z<50 else '숏'}: {box[2]} {box[0]}~{box[1]}의 {z:.0f}%"))
        elif 33<z<67:
            if any(o[1] in '12F78' for o in out): notes.append(f'{box[2]} {box[0]}~{box[1]}의 {z:.0f}% 자리라는 것도 같이 말할 것')
            else: out.append((-.5,'M',f'{box[2]} {box[0]}~{box[1]}의 {z:.0f}%'))
    zz_=[(i,d) for i,d in Z if i>=n-48][-6:];hv=[c[i][2] for i,d in zz_ if d>0];lv=[c[i][3] for i,d in zz_ if d<0]
    if len(zz_)>=5 and len(hv)>=2 and len(lv)>=2 and all(y<=x+.25*a for x,y in zip(hv,hv[1:])) and all(y>=x-.25*a for x,y in zip(lv,lv[1:])) and hv[-1]-lv[-1]<.8*(hv[0]-lv[0]) and lv[-1]-a<now<hv[-1]+a: out.append((-1,'△',f'좁아지는 횡보: 고점 {hv[0]}→{hv[-1]}, 저점 {lv[0]}→{lv[-1]}, 선이 {len(zz_)}번 꺾임'))
    if ab and 's' in ab and c[-1][0]-ab['t']<=108e5:
        y=[x for x in m15 if x[5]=='1'];rs=rsi15(m15);i=next((j for j,x in enumerate(y) if x[0]==ab['t']),None);s=-ab['s']
        if i is not None and rs[i] is not None and (rs[i]<=32 if s>0 else rs[i]>=68):
            f=next((x for x in y[i:] if s*(x[4]-x[1])>0),None)
            if f and y[-1][0]-f[0]<=18e5: out.append((.7,'8',f"크트키 {nm[s]}: {hm(ab['t'])[6:]} 빨간 선, RSI {rs[i]:.0f}, {hm(f[0])[6:]} 15분봉이 {'양봉' if s>0 else '음봉'}으로 확정 (앞 2시간 안에 빨간 선이 또 있었거나 8봉 넘게 한 방향이면 거름)"))
    NAME={'1':'셋업 1번','2':'셋업 2번','3':'셋업 3번','4':'셋업 4번','5':'셋업 5번','6':'셋업 6번','7':'셋업 7번','8':'셋업 8번','△':'삼각형','F':'MTR 묶음','M':'가운데'}
    print('0 셋업 후보 (여기서 이름부터 정함, 캡처로 확인. 규칙은 1-setup-talk.md)'+('' if out else ': 잰 값으로는 없음 — 없다고 말하고 기다릴 자리를 줄 것'))
    for _,k,t in sorted(out,key=lambda o:o[0])[:5]: print(f'   ▸ {NAME[k]} {t} → {SAY[k]}')
    for t in notes: print('   ·',t)
    for s,no in tight.items():
        if no: print(f"   ✗ 「좁은 채널 깃발」 {nm[s]}은 아님: {', '.join(no)}")
def frame(I,c,m15,h,h4,now,ab,cut,m5):   # 틀 (형 12/31 08:44 "조언해 준 틀이 있어야 돼, 항상 그게 나와야 돼"). 레이더 안내문(index.html GKN)과 같은 여섯 줄·같은 순서. 답은 이 순서로 씀
    f15=[x for x in m15 if x[5]=='1'];H={}
    for x in f15: k=x[0]//3600000;y=H.get(k);H[k]=(k,y[1],max(y[2],x[2]),min(y[3],x[3]),x[4],y[5]+1) if y else (k,*x[1:5],1)
    h1=[x for x in H.values() if x[5]==4];a=sum(x[2]-x[3] for x in c[-50:])/50;E=dict(zip(('4시간','1시간','15분','5분'),(emas(v)[-1] for v in(h,h1,f15,c))));sd={k:now>v for k,v in E.items()};up=sum(sd[k] for k in('4시간','1시간','15분'))
    Ec=emas(c);sl=(Ec[-1]-Ec[-11])/a;w=c[-144:];hi,lo=max(x[2] for x in w),min(x[3] for x in w);z=(now-lo)/(hi-lo)*100;q48=c[-50:-2]
    bo=1 if all(x[4]>max(y[2] for y in q48) for x in c[-2:]) else -1 if all(x[4]<min(y[3] for y in q48) for x in c[-2:]) else 0
    t=c[-20:];nar=max(x[2] for x in t)-min(x[3] for x in t)<=3*a;box=ab if ab and ab.get('ok') and abs(ab['out'])<5 else None
    cy=('위' if bo>0 else '아래')+'로 막 돌파' if bo else '좁은 거래범위' if nar else '방향 없음(거래범위 쪽)' if abs(sl)<1 else ('위' if sl>0 else '아래')+'로 가는 중'
    n0=lambda v:f'{v:.0f}' if now>=1000 else f'{v:g}';F=lambda V:' · '.join(n0(v) for v in V)
    B={g:bigs(c,h,now,g)[:2] for g in(1,-1)};tp={1:max(x[2] for x in m5[-60:]),-1:min(x[3] for x in m5[-60:])};M={g:sorted({v for v in walls(c,now,g)+([tp[g]] if g*(tp[g]-now)>0 else []) if v not in bigs(c,h,now,g)},reverse=g<0)[:2] for g in(1,-1)};x=c[-1];r=max(x[2]-x[3],1e-9);cp=(x[4]-x[3])/r*100
    pt=[f"{'위' if g>0 else '아래'}로 {n}번 밀림({'웻지 '+('천장' if g>0 else '바닥')+' 의심' if n<5 else '오래된 추세, 끝 의심'})" for g in(1,-1) for _,ago,n in[pushes(c,g)] if n>=3 and ago<=30];bx=boxes(c)
    if bx: pt.append(f"좁은 상자 {n0(bx['B'])}~{n0(bx['T'])} {bx['d']}로 깨짐"+(', 다시 안으로(돌파 실패)' if bx['back'] else ''))
    pt+=[f"옆으로 가는 깃발({f['d']}, {f['n']}봉)" for f in cand(c,E['4시간'])];L=[]
    for o in legs(c,(box['lo'],box['hi']) if box else None):
        n=len(o['E']);nm='H' if o['s']>0 else 'L';L.append(f"{nm}{n}{'(가는 중)' if o['run'] else ''}" if 0<n<5 else f'{nm} 없음' if not n else f'{nm} 5개 넘음')
    left=max(0,int((c[-1][0]+6e5-(cut or d_now()))/1000))
    print(f"━━ 틀 (답도 이 순서로) ━━ {hm(c[-1][0]+6e5)[6:]} 마감까지 {left//60}분 {left%60}초")
    try: setups(c,m15,ab,now)
    except Exception as e: print('0 셋업 후보: 코드 오류로 못 뽑음 — 캡처로 직접 정할 것',repr(e)[:80])
    print('1 큰 시간대:',' · '.join(f"{k} {'위' if sd[k] else '아래'}(EMA {n0(E[k])})" for k in('4시간','1시간','15분')),'→','셋 다 위, 롱 쪽' if up==3 else '셋 다 아래, 숏 쪽' if up==0 else '엇갈림')
    print(f"2 사이클: 5분 {cy} (EMA 기울기 {sl:+.1f}) · 12시간 {n0(lo)}~{n0(hi)}의 {z:.0f}%"+(f" · AR박스 {n0(box['lo'])}~{n0(box['hi'])}의 {(now-box['lo'])/(box['hi']-box['lo'])*100:.0f}% (형이 그린 AR이 있으면 그것 먼저)" if box else ''))
    print(f"3 지지·저항: 위 {F(B[1]) or '열림'} (중간 {F(M[1]) or '없음'}) / 아래 {F(B[-1]) or '열림'} (중간 {F(M[-1]) or '없음'})")
    print('4 패턴:',' · '.join(pt) or '뚜렷한 것 없음')
    print(f"5 신호봉: 방금 {hm(x[0])[6:]} {'양봉' if x[4]>=x[1] else '음봉'}, 아래에서 {cp:.0f}% 자리 마감, 길이 평소의 {r/a:.1f}배"+('' if cut else f" | 지금 봉 {m5[-1][1:5]}"))
    print('6 H1·H2 (선으로):',' / '.join(L))
    near=lambda V,g:' · '.join(f'{n} {n0(v)}' for v,n in sorted(V,reverse=g>0) if 0<(now-v)*g<8*a) or '가까운 것 없음'
    S0=[(E['5분'],'5분 EMA'),(E['15분'],'15분 EMA'),(E['1시간'],'1시간 EMA')]+([(box['lo'],'AR 바닥'),(box['hi'],'AR 꼭대기'),((box['lo']+box['hi'])/2,'AR 중심(여기선 안 함)')] if box else [])
    print('볼 자리 재료(가까운 순) 아래 롱:',near(S0+[(v,'중간 저점') for v in M[-1]]+[(v,'큰 벽') for v in B[-1]],1),'| 위 숏:',near(S0+[(v,'중간 고점') for v in M[1]]+[(v,'큰 벽') for v in B[1]],-1))
    print('→ 그림: python3 tools/plan.py 캡처.png -o 그림.png --long 구간 손절 익절 "글" --short … --fold 값 "글" | 답 마지막 줄: [값] BTC 롱 진입 / 손절 / 익절 · 25U · HH:MM\n━━ 아래는 자세한 재료 ━━')
d_now=lambda:d.datetime.now().timestamp()*1000
def main():
    global TK,ND,UN
    I=sys.argv[1];P=[float(x) for x in sys.argv[2:4]] if len(sys.argv)>3 else None;cut=int(sys.argv[-1]) if len(sys.argv) in(3,5) else 0
    def g(b):
        u=f'https://www.okx.com/api/v5/market/{"history-" if cut else ""}candles?instId={I}&bar={b}&limit=300'+(f'&after={cut}' if cut else '')
        r=json.loads(subprocess.run(['curl','-s','-m','8',u],capture_output=True,text=True).stdout)['data'][::-1]
        ms={'5m':3e5,'15m':9e5,'4H':144e5}[b];nd.append(max(len(v.partition('.')[2]) for x in r for v in x[1:5]));r=[(int(x[0]),*map(float,x[1:5]),x[8]) for x in r]
        return [(*x[:5],'1') for x in r if x[0]+ms<=cut] if cut else r
    nd=[]
    with T(3) as p: m5,m15,h4=p.map(g,['5m','15m','4H'])
    ND=max(1,*nd);TK=10**-ND;UN=I.split('-')[0]
    c=[x for x in m5 if x[5]=='1'];h=[x for x in h4 if x[5]=='1'];e4=emas(h)[-1];now=m5[-1][4]
    print('⛔ 절대 하지 말 것 (형 12/30): ① 수수료를 어떤 모양으로도 넣기(뺀 금액 포함, 금액은 OKX 화면 숫자) ② 손익비 맞추려고 진입가 당기기 — 안 나오면 패스 ③ 마감가 바로 위 한 값으로 빡빡하게 주기 — 구간으로 ④ 거래범위 중간·좁아지는 횡보 안에서 「들어가」 — 첫마디는 「하지 말자」 ⑤ 바로 위 고점(바로 아래 저점)까지의 거리로 손익비를 재거나 진입을 막기 — 되돌림·깃발은 그 고점을 뚫고 그 이상을 먹으려고 들어가는 것. 거기서 움직임이 안 좋으면 그때 정리 (형 12/31, 두 번 어김)')
    print('현재',now)
    ab=arbox(I,c,cut or d_now());frame(I,c,m15,h,h4,now,ab,cut,m5)
    for n,r in(('5분',m5),('15분',m15)):
        y=[x for x in r if x[5]=='1'];x=y[-1];q=(x[4]-x[3])/max(x[2]-x[3],1e-9)*100;av=sum(z[2]-z[3] for z in y[-20:])/20
        print(n,'마감봉',hm(x[0]),x[1:5],'양봉' if x[4]>x[1] else '음봉',f'종가 자리 {q:.0f}% 길이 {P1(x[2]-x[3])}(평균 {P1(av)}) | 20 EMA {P1(emas(r)[-1])}')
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
    gapline(c,P)
    pbline(c,h)
    legline(c,arline(ab,now),(emas(c)[-1],emas([x for x in m15 if x[5]=='1'])[-1]))
    B={g:bigs(c,h,now,g) for g in(1,-1)};top=lambda g:max(x[2] for x in c[-60:]) if g>0 else min(x[3] for x in c[-60:]);mid=lambda p,g:sorted({v for v in walls(c,p,g)+([top(g)] if g*(top(g)-p)>0 else []) if v not in bigs(c,h4b,p,g)},reverse=g<0)[:3];h4b=h
    print('큰 벽(목표·손익비는 여기까지) 위',B[1][:3] or '없음','아래',B[-1][:3] or '없음','| 중간 고점·저점(들어간 뒤 볼 곳, 막는 이유 아님) 위',mid(now,1),'아래',mid(now,-1))
    o=boxes(c)
    if o:
        sd='숏' if o['s']<0 else '롱';ed='하단' if o['s']<0 else '상단'
        h=f"□ 깨진 좁은 상자 {o['B']}~{o['T']} ({hm(o['a'])}~{hm(o['z'])[6:]}, {o['L']}봉), {hm(o['bt'])[6:]}에 {o['d']}로 깨짐"
        if o['back']: print(h,f"| {hm(o['back'])[6:]}에 상자 안으로 되돌아와 마감 — 돌파 실패(셋업 6번 범위 돌파 실패) 쪽 확인")
        elif not o['re']: print(h,f"| 아직 {ed} {o['lv']} 리테스트 없음 — 되돌아오면 {sd} 신호봉을 볼 자리")
        else: print(h,f"| {ed} {o['lv']} 리테스트 {', '.join(hm(t)[6:] for t in o['re'][-3:])}, 안으로 마감 못 함")
        if o.get('sig'):
            t,en,st,r=o['sig'];g=o['s'];print(f"   ↳ {hm(t)[6:]} {sd} 신호봉: 진입 {P1(en)} 손절 {P1(st)} (거리 {P1(r)}) 1배 {P1(en+g*r)} 2배 {P1(en+2*g*r)} | 큰 벽 {[(v,round(abs(v-en)/r,1)) for v in bigs(c,h4b,en,g)[:2]]}배 — 국면을 정한 채널선이 앞에 있는지만 더 볼 것")
    F=cand(c,e4)
    for f in F:
        print(('★ 유력 후보 「채널 안 반대 돌파 깃발」' if f['opp'] else '· 옆으로 가는 깃발(큰 방향과 같은 쪽 — 후보 아님)'),f"{f['d']} | 돌파봉 {hm(f['b'])} 몸통 {f['mult']:.1f}배, {f['n']}봉째, 돌파 지점 {f['bp']}",
              f"| 신호봉 나옴: 진입 {P1(f['e'])} 손절 {P1(f['st'])} 측정 이동 {PD(f['tp'])} = {f['rr']:.1f}배{' (1배 미만, 패스)' if f['rr']<1 else ''}" if f['ok'] else '| 아직 신호봉 없음 (두 번째 신호부터, 종가가 봉 끝 1/3)')
    if not F: print('유력 후보 없음')
    if P:
        E,S=P;up=E>S;s=1 if up else -1;b=c[-24:];hi=max(x[2] for x in b);lo=min(x[3] for x in b);z=(E-lo)/(hi-lo)*100;y=c[-60:]
        D_=abs(E-S);k_=D_/a50;q_,ago_,n_=pushes(c,s);late=n_>=3 and ago_<=30;far=k_>=2.5   # (형 01/01 14:58) 손절이 길거나 추세 후반이면 거의 스캘핑 — 진입할 때 꼭 말해야 욕심을 안 부림. 레이더 안내문 「얼마나 먹나」와 같은 기준
        print('🏷 '+(f"스캘핑! {' · '.join([f'손절이 평소 봉 {k_:.1f}배로 김']*far+[('위로' if up else '아래로')+f' {n_}번 밀린 뒤(추세 후반)']*late)} → {f'1배 {P1(E+s*D_)}에서 전량' if far else '앞 '+('고점' if up else '저점')+' 앞에서 전량'}. 첫 줄에 「스캘핑 자리야, 욕심내면 돌려줘」라고 꼭 말할 것" if far or late else f'손절 평소 봉 {k_:.1f}배로 짧음 → 2배 {P1(E+s*2*D_)}에서 절반(7·9번은 3분의 1), 나머지는 옮긴 손절'))
        print(f"[{'롱' if up else '숏'} {E}/{S}] 24봉 안 자리 {z:.0f}%",'⚠ 가운데 1/3' if 33<=z<=67 else '',f'손절 거리 {P1(abs(E-S))}')
        print('큰 벽까지(손익비는 이것만)',[(v,round(abs(v-E)/abs(E-S),1)) for v in bigs(c,h4b,E,s)[:3]] or '위로 열림' if up else [(v,round(abs(v-E)/abs(E-S),1)) for v in bigs(c,h4b,E,s)[:3]] or '아래로 열림','배')
        print('들어간 뒤 볼 곳(중간 고점·저점, 진입을 막는 이유로 쓰지 말 것)',mid(E,s) or '없음')
if __name__=='__main__': main()
