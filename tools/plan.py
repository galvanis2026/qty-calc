#!/usr/bin/env python3
"""형이 올린 캡처 위에 바로 계획을 그림 (12/31 08:44 형 "내가 차트를 올려주면 네가 거기에 그림을 그려주고 · 시간이 생명")
레이더 「캡처」는 맨 윗줄에 눈금이 적혀 있음(index.html capStrip). OKX 화면·옛 캡처는 눈금 글자를 읽어 맞춘 뒤 실제 봉과 대조(4px 넘게 어긋나면 안 그림, 4초쯤). BTC가 아니면 --inst, 화면에 시계가 없으면 --now HH:MM.
  python3 tools/plan.py 캡처.png                              눈금·형이 그린 것·진입/손절만 읽어서 찍음
  python3 tools/plan.py 캡처.png -o 그림.png --long 49720-49784 49440 50080 "둘째 선 끝 + 신호봉" --short 50050-50100 50220 49740 "위쪽 끝 두 번째 꼭대기"
      --fold 49440 "5분봉 마감이면 접기" --line 49738 "가운데: 여기선 안 함" --at 08:35 고 "세 번째 밀기" --path 08:50:49960,+4:49760,+10:50150 --thirds --u 25
  --long/--short  진입 구간, 손절, 익절(없으면 -), 글.  --at 시각, 고|저|값, 글.  --path 시각 또는 +봉수:값
  둘 다 안 될 때 손 눈금: --y 값1 y1 값2 y2 --x 08:00 x1 09:00 x2 --box 왼 위 오른 아래 (--bar 5)"""
import sys,json,argparse,re,io,time,subprocess,datetime as d
from PIL import Image,ImageDraw,ImageFont,ImageOps
import numpy as np
pv=lambda v:f'{v:,.0f}' if abs(v)>=1000 else f'{round(v,4):g}'   # 그림에 찍는 값: 천 이상은 정수, 그 아래(SOXL 33.82)는 소수까지
K=d.timezone(d.timedelta(hours=9));hm=lambda t:d.datetime.fromtimestamp(t,K).strftime('%H:%M')
GRN,RED,ORG,YL,W,GR=(60,210,140),(255,95,95),(255,160,60),(255,214,64),(240,240,245),(175,180,192)
def strip(im):
    v=np.asarray(im.convert('RGB'))[:6].reshape(-1)
    if len(v)<14 or v[:14].max()>15: return None
    B=lambda i,n:bytes((int(v[2*(i+j)])<<4|int(v[2*(i+j)+1]))&255 for j in range(n))
    h=B(0,7)
    if h[:3]!=b'QC1': return None
    n=h[3]<<8|h[4];J=B(7,n);c=0
    for x in J:c=(c*31+x)&65535
    return json.loads(J) if c==(h[5]<<8|h[6]) else None
def ocr(im,z=2,psm=11):   # 글자와 자리 (tesseract)
    b=ImageOps.invert(im.convert('L'));b=b.resize((b.width*z,b.height*z),Image.LANCZOS);f=io.BytesIO();b.save(f,'PNG')
    r=subprocess.run(['tesseract','-','-','--psm',str(psm),'tsv'],input=f.getvalue(),capture_output=True).stdout.decode('utf8','ignore').splitlines()[1:];o=[]
    for l in r:
        q=l.split('\t')
        if len(q)>11 and q[11].strip(): x,y,w,h=(int(v)/z for v in q[6:10]);o.append((q[11].strip(),x,y+h/2,w))
    return o
def fit(P,tol):   # (자리, 값) 여러 개에 맞는 곧은 눈금: 제일 많이 맞는 두 점을 찾고 그것들로 다시 맞춤
    best=[]
    for i in range(len(P)):
        for j in range(i+1,len(P)):
            if abs(P[i][0]-P[j][0])<20 or P[i][1]==P[j][1]: continue
            k=(P[j][1]-P[i][1])/(P[j][0]-P[i][0]);I=[q for q in P if abs((q[1]-P[i][1])/k-(q[0]-P[i][0]))<=tol]
            if len(I)>len(best) or len(I)==len(best) and I and I[-1][0]-I[0][0]>best[-1][0]-best[0][0]: best=I
    if len(best)<3: return None
    x=np.array([q[0] for q in best],float);y=np.array([q[1] for q in best],float);k,b=np.polyfit(x,y,1);return k,b,best
def auto(im,inst,now=None):   # (12/31 09:24 형 "OKX 눈금을 왜 못 읽어?") OKX 화면·옛 캡처: 가격 눈금과 시간 눈금의 글자를 읽어 맞추고, 실제 봉의 고점·저점과 대조
    try: W_=ocr(im)
    except FileNotFoundError: return None,'글자 읽는 도구(tesseract)가 없음'
    N=[(x,y,float(t.replace(',',''))) for t,x,y,w in W_ if re.fullmatch(r'\d{1,3}(,\d{3})*\.\d+',t) and x>.3*im.width];best=None
    for x0 in {round(n[0]) for n in N}:   # 가격 눈금 = 왼쪽 끝이 나란하고 값이 위에서 아래로 고르게 줄어드는 기둥
        g=fit(sorted({(y,v) for x,y,v in N if abs(x-x0)<=4}),1.6)
        if g and g[0]<0 and g[2][-1][0]-g[2][0][0]>.15*im.height and (not best or len(g[2])>len(best[1][2])): best=(x0,g)
    if not best: return None,'가격 눈금 숫자를 못 읽음'
    ax,(k,b,PI)=best;st=min(abs(u[0]-v[0]) for u,v in zip(PI,PI[1:]));y0,y1=PI[0][0]-st/2,PI[-1][0]+st/2
    H=[(x+w/2,round(y),int(t[:2])*60+int(t[3:])) for t,x,y,w in W_ if re.fullmatch(r'[012]\d:[0-5]\d',t) and x<ax and y>y1];tb=None
    for yy in {h[1] for h in H}:
        R=sorted((x,m) for x,y,m in H if abs(y-yy)<=3)
        if len(R)<3: continue
        for dt,dx in {((v[1]-u[1])%1440,v[0]-u[0]) for u,v in zip(R,R[1:]) if v[0]-u[0]>20}:   # 자정을 넘는 눈금은 하루를 더해 폄
            if not dt: continue
            sl=dt/dx
            for a in R:
                Q=[(x,m+1440*round((a[1]+sl*(x-a[0])-m)/1440)) for x,m in R];g=fit(Q,2)
                if g and g[0]>0 and (not tb or len(g[2])>len(tb[2])): tb=g
    if not tb: return None,'시간 눈금을 못 읽음 (하루보다 긴 시간봉이면 손 눈금)'
    tk,t0,TI=tb;C_=[(t,x,y) for t,x,y,w in W_ if re.fullmatch(r'[012]\d:[0-5]\d:[0-5]\d',t)];ck=[t for t,x,y in C_ if any(u.startswith('UTC') and abs(v-y)<8 and 0<z-x<140 for u,z,v,_ in W_)] or [t for t,x,y in C_];D0=int(d.datetime.now(K).replace(hour=0,minute=0,second=0,microsecond=0).timestamp())
    dy=next((t for t,x,y,w in W_ if re.fullmatch(r'20\d\d-\d\d-\d\d',t)),None)
    if dy: D0=int(d.datetime.strptime(dy,'%Y-%m-%d').replace(tzinfo=K).timestamp())
    c=now or (ck[0] if ck else None);nt=time.time()
    if c: h=[int(v) for v in c.split(':')]+[0];T=D0+h[0]*3600+h[1]*60+h[2];T-=86400*(T>nt+600)
    else: T=nt
    m=(T-D0)/60;e=(m-t0)/tk;off=min(range(-6,7),key=lambda n:abs((m+1440*n-t0)/tk-.8*ax)+(1e6 if (m+1440*n-t0)/tk>ax or (m+1440*n-t0)/tk<0 else 0));B0=D0-off*1440*60   # 눈금의 분(0 = 어느 날 자정) → 진짜 시각
    tf=next((int(z[1]) for z in [re.search(r'[·\-•.] ?(\d{1,3}) ?[·\-•.] ?OKX',' '.join(w[0] for w in W_))] if z and int(z[1]) in(1,3,5,15,30,60,240)),None);xs=[q[0] for q in TI]
    S={'k':1,'t':int(T),'l':[{'i':inst,'tf':{1:'1m',3:'3m',5:'5m',15:'15m',30:'30m',60:'1H',240:'4H'}.get(tf),'c':0,'o':[0,0],'b':[0,y0,ax-6,y1],'p':[k*y0+b,y0,k*y1+b,y1],'x':[B0+(t0+tk*xs[0])*60,xs[0],B0+(t0+tk*xs[-1])*60,xs[-1]]}]}
    return S,f"눈금 글자로 맞춤: 가격 {len(PI)}개, 시간 {len(TI)}개, 화면 시계 {c or '못 읽음 → 지금 시각'}, 시간봉 {str(tf)+'분' if tf else '글자는 못 읽음'}"
def check(im,q,m):   # 맞춘 눈금에 실제 봉을 얹어 고점·저점이 그림과 몇 px 어긋나는지 잼. 어긋나면 그리지 않음
    try:
        J=json.loads(subprocess.run(['curl','-s','-m','8',f"https://www.okx.com/api/v5/market/history-candles?instId={q.i}&bar={ {60:'1H',240:'4H'}.get(int(m),str(int(m))+'m')}&limit=100&after={int((q.t2+1)*1000)}"],capture_output=True,text=True).stdout)['data']
        v=np.asarray(im.convert('RGB')).astype(int);x0,y0,x1,y1=q.box;E=[];lw=abs(q.X(m*60)-q.X(0))
        sat=(v.max(2)-v.min(2))>70
        for z in J:
            x=q.X(int(z[0])/1000)
            if not x0+10<x<x1-10: continue
            a,b=q.Y(float(z[2])),q.Y(float(z[3]))
            if not y0<a<b<y1 or b-a<8: continue
            col=sat[int(y0):int(y1),int(round(x))-1:int(round(x))+2].any(1);f=lambda c:min((abs(i+y0-c) for i in np.where(col[1:]!=col[:-1])[0]+1),default=99)
            E.append((f(a)+f(b))/2)
        return (float(np.median(E)),len(E)) if len(E)>=5 else None
    except Exception as e: return None
class Ax:   # 값·시각 ↔ 그림 좌표
    def __init__(s,S,L):
        k=S['k'];ox,oy=L['o'];p1,y1,p2,y2=L['p'];t1,x1,t2,x2=L['x'];b=L['b'];s.i,s.now=L['i'],L['c']
        s.Y=lambda p:(oy+y1+(p1-p)*(y2-y1)/(p1-p2))*k;s.X=lambda t:(ox+x1+(t-t1)*(x2-x1)/(t2-t1))*k
        s.box=[(ox+b[0])*k,(oy+b[1])*k,(ox+b[2])*k,(oy+b[3])*k];s.t2=t2;s.k=k;s.d=L.get('d',[]);s.e,s.s=L.get('e'),L.get('s')
def main():
    A=argparse.ArgumentParser();A.add_argument('img');A.add_argument('-o');A.add_argument('--long',nargs=4,action='append',default=[]);A.add_argument('--short',nargs=4,action='append',default=[])
    A.add_argument('--fold',nargs=2,action='append',default=[]);A.add_argument('--line',nargs=2,action='append',default=[]);A.add_argument('--at',nargs=3,action='append',default=[]);A.add_argument('--path',action='append',default=[])
    A.add_argument('--thirds',action='store_true');A.add_argument('--u',type=float);A.add_argument('--pane',type=int,default=0);A.add_argument('--bar',type=float);A.add_argument('--inst',default='BTC-USDT-SWAP');A.add_argument('--now');A.add_argument('--force',action='store_true')
    A.add_argument('--y',nargs=4,type=float);A.add_argument('--x',nargs=4);A.add_argument('--box',nargs=4,type=float);a=A.parse_args()
    im=Image.open(a.img).convert('RGB');S=strip(im);T0=int(d.datetime.now(K).replace(hour=0,minute=0,second=0,microsecond=0).timestamp())
    def tt(s,lim=None):
        h,m=s.split(':');t=T0+int(h)*3600+int(m)*60;return t-86400 if lim and t>lim+3600 else t
    if a.y:
        if not(a.x and a.box): sys.exit('손 눈금은 --y --x --box 셋 다 필요')
        t1,x1,t2,x2=tt(a.x[0]),float(a.x[1]),tt(a.x[2]),float(a.x[3]);t1-=86400*(t1>t2);S={'k':1,'t':t2,'l':[{'i':'','b':a.box,'c':0,'o':[0,0],'p':a.y,'x':[t1,x1,t2,x2]}]}
    au=0
    if not S:
        S,w=auto(im,a.inst,a.now);au=1
        if not S: sys.exit('✗ '+w+' → --y --x --box로 손 눈금')
    L=S['l'][min(a.pane,len(S['l'])-1)];m=a.bar or {'1m':1,'3m':3,'5m':5,'15m':15,'30m':30,'1H':60,'4H':240,'1D':1440}.get(L.get('tf'),5);q=Ax(S,L);bs=m*60
    if au:
        R_=[]
        for u in ([m] if a.bar or L['tf'] else (5,1,15,3,60)):   # 시간봉 글자를 못 읽었으면 실제 봉과 제일 잘 맞는 것
            q.t2=S['t']//int(u*60)*int(u*60);z=check(im,q,u);R_.append((z[0] if z else 99,u,z))
            if z and z[0]<1.5: break
        _,m,ck=min(R_,key=lambda r:r[0]);bs=m*60;q.t2=S['t']//int(bs)*int(bs);L['tf']=f'{m:g}분';print('·',w+(f' · 실제 봉 {ck[1]}개와 어긋남 {ck[0]:.1f}px' if ck else ' · 봉 대조는 못 함'))
        if ck and ck[0]>4: sys.exit('✗ 눈금이 실제 봉과 안 맞음 (종목 --inst, 시간봉 --bar, 화면 시각 --now 확인) → 그래도 안 되면 --y --x --box')
    if au and not ck and a.o and not a.force: sys.exit('✗ 실제 봉과 대조를 못 해서 안 그림 (종목 --inst, 화면 시각 --now HH:MM, 시간봉 --bar를 주면 다시 대조. 그래도 그리려면 --force)')
    Y,X=q.Y,q.X;x0,y0,x1,y1=q.box
    print(f"✓ 눈금 읽음: {q.i} {L.get('tf','')} · 캡처 {hm(S['t'])}"+(f' · 가격 {q.now}' if q.now else '')+(f" · 형이 찍은 값 진입 {q.e} 손절 {q.s}" if q.e else ''))
    for z in q.d: print('  형이 그린 것:','수평선 %s'%z[1] if z[0]=='h' else f"{ {'AR':'AR박스','x':'상자','t':'추세선','c':'채널'}[z[0]]} {hm(z[1])} {z[2]} ~ {hm(z[3])} {z[4]}"+(f" (중심 {(z[2]+z[4])/2:.1f})" if z[0]=='AR' else ''))
    if len(S['l'])>1: print('  칸',len(S['l']),'개:',[(i,z['i'],z.get('tf')) for i,z in enumerate(S['l'])],'→ --pane 번호')
    if not a.o: return
    R=max(1.1,im.width/1500,S['k']*.72)
    if len(S['l'])==1 and x1-X(q.t2)<330*R:   # 오른쪽 빈 곳이 좁으면 가격 눈금만 옆으로 밀어 그릴 자리를 냄 (봉·선은 그대로)
        w=int(430*R-(x1-X(q.t2)));z=np.asarray(im);hd=int(L['o'][1]*S['k']);hg=int(im.width*.62);hg=hg if hd<9 or z[6:hd-2,hg-9:hg+9].std((0,1)).max()<2 else im.width-2;ins=lambda z,g:np.concatenate([z[:,:g],np.repeat(z[:,g:g+1],w,1),z[:,g:]],1);im=Image.fromarray(np.concatenate([ins(z[:hd],hg),ins(z[hd:],int(x1)-3)]) if hd else ins(z,int(x1)-3));x1+=w
    f=lambda s:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',int(s*R),index=1)
    raw=np.asarray(im).astype(int);busy=((raw.max(2)-raw.min(2))>70).astype(np.int32);I=np.pad(busy.cumsum(0).cumsum(1),((1,0),(1,0)));used=[]
    ov=Image.new('RGBA',im.size,(0,0,0,0));d1=ImageDraw.Draw(ov);xl=X(q.t2);lp=lambda v:max(y0,min(y1,Y(v)));zx=max(x0,xl-3*(X(q.t2)-X(q.t2-bs)));P=[]
    if a.thirds:
        for z in q.d:
            if z[0]!='AR': continue
            b,t=sorted((z[2],z[4]));w=(t-b)/3;xa=max(x0,X(min(z[1],z[3])))
            for i,c in enumerate(((60,210,140,60),(160,165,175,30),(255,95,95,46))): d1.rectangle((xa,lp(b+w*(i+1)),x1,lp(b+w*i)),fill=c)
    for s,Q in((1,a.long),(-1,a.short)):
        for en,sl,tp,tx in Q:
            e1,e2=sorted(float(v) for v in (en.split('-') if '-' in en else (en,en)));sl=float(sl);tp=None if tp in('-','') else float(tp);c=GRN if s>0 else RED;far=e2 if s>0 else e1
            if s*(e1-sl)<=0 or s*(e2-sl)<=0 or tp and s*(tp-far)<=0: sys.exit(f'✗ 값이 방향과 안 맞음: {"롱" if s>0 else "숏"} {en} / {sl} / {tp}')
            if e2-e1<1e-9: print('⛔③ 진입가가 한 값임 — 구간으로 줄 것')
            ya,yb=lp(e2),lp(e1);yb=max(yb,ya+4*R);d1.rectangle((zx,ya,x1,yb),fill=(*c,95));P.append(('p',s,e1,e2,sl,tp,tx,c,(ya+yb)/2))
            dist=abs(far-sl);u=f' · {a.u/dist:.4f} {a.inst.split("-")[0]} ({a.u:g}U)' if a.u else '';print(f"  {'롱' if s>0 else '숏'} 진입 {e1:g}~{e2:g} · 손절 {sl:g} (거리 {pv(dist) if far<1000 else f'{dist:.0f}'}){f' · 익절 {tp:g} ({abs(tp-far)/dist:.1f}배)' if tp else ' · 익절 없음'}{u}")
    im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB');D=ImageDraw.Draw(im);lw=max(2,int(3*R))
    def dash(P,c,w=lw,g=(12,8)):
        for p,r in zip(P,P[1:]):
            n=max(1e-6,((r[0]-p[0])**2+(r[1]-p[1])**2)**.5);t=0
            while t<n:
                u,v=t/n,min(1,(t+g[0]*R)/n);D.line([(p[0]+(r[0]-p[0])*u,p[1]+(r[1]-p[1])*u),(p[0]+(r[0]-p[0])*v,p[1]+(r[1]-p[1])*v)],fill=c,width=w);t+=(g[0]+g[1])*R
    def tag(ls,c,at,sz=17,band=None,ob=()):   # 이름표: 봉이 없고 다른 이름표와 안 겹치는 빈 곳에 두고 선으로 이음. band = 가로로 긴 구역·선의 이름표는 그 위에 바로 얹음, ob = 덮으면 안 되는 다른 자리의 구역
        F=f(sz);w=int(max(D.textlength(t,font=F) for t in ls)+18*R);h=int(len(ls)*(sz+7)*R+8*R);ax,ay=at;best=None;st=int(14*R)
        for yy in range(int(y0+4),int(max(y0+5,y1-h-2)),st):
            for xx in range(int(x0+6),int(max(x0+7,x1-w-4)),st):
                if any(xx<u[2]+6 and xx+w>u[0]-6 and yy<u[3]+6 and yy+h>u[1]-6 for u in used) or any(yy<u[1] and yy+h>u[0] for u in ob): continue
                n=I[yy+h,xx+w]-I[yy,xx+w]-I[yy+h,xx]+I[yy,xx];ax=min(max(xx+w/2,band[0]),band[1]) if band else at[0];cx=min(max(ax,xx),xx+w);cy=min(max(ay,yy),yy+h);dd=((cx-ax)**2+(cy-ay)**2)**.5
                if band: dd=abs(yy+h/2-ay)+abs(xx-(xl+30*R))*.15
                elif dd<12*R: dd+=60*R
                co=n/(w*h)*60000+dd+(0 if xx>xl else 60*R)
                if best is None or co<best[0]: best=(co,xx,yy,cx,cy,ax)
        if not best: return
        _,xx,yy,cx,cy,ax=best;used.append((xx,yy,xx+w,yy+h));LB.append((xx,yy,w,h,ls,c,F,sz,(cx,cy),(ax,ay)))
    LB=[]
    def chip(v,t,c):   # 선 오른쪽 끝에 붙는 작은 값
        F=f(15);w=D.textlength(t,font=F)+12*R;h=22*R;y=lp(v);yy=y-h/2;r=(x1-w-2,yy,x1-2,yy+h);used.append(r);CH.append((r,t,c,F))
    CH=[]
    for k,s,e1,e2,sl,tp,tx,c,ym in P:
        nm=('롱 ' if s>0 else '숏 ') if len(P)>1 else '';D.line((zx,lp(sl),x1,lp(sl)),fill=ORG,width=lw);chip(sl,f'{nm}손절 {pv(sl)}',ORG)
        if tp: dash([(zx,lp(tp)),(x1,lp(tp))],YL);chip(tp,f'{nm}익절 {pv(tp)}',YL)
    for v,_ in a.fold: dash([(zx,lp(float(v))),(x1,lp(float(v)))],W)
    for v,_ in a.line: dash([(x0,lp(float(v))),(x1,lp(float(v)))],GR,max(1,lw-1),(6,6))
    for z in a.path:
        pt=[]
        for s in z.split(','):
            h,v=s.rsplit(':',1);t=q.t2+int(h[1:])*bs if h[0]=='+' else tt(h,q.t2);pt.append((min(x1-4,X(t)),lp(float(v))))
        for p,r in zip(pt,pt[1:]):
            for i in range(12): cx,cy=p[0]+(r[0]-p[0])*i/12,p[1]+(r[1]-p[1])*i/12;used.append((cx-6*R,cy-6*R,cx+6*R,cy+6*R))
        dash(pt,W,lw+1);(ax,ay),(bx,by)=pt[-2:];n=max(1,((bx-ax)**2+(by-ay)**2)**.5);ux,uy=(bx-ax)/n,(by-ay)/n;r=13*R;D.polygon([(bx+ux*4,by+uy*4),(bx-ux*r-uy*r*.6,by-uy*r+ux*r*.6),(bx-ux*r+uy*r*.6,by-uy*r-ux*r*.6)],fill=W)
    for k,s,e1,e2,sl,tp,tx,c,ym in P:
        nm='롱' if s>0 else '숏';tag([f"{nm} {pv(e1)}~{pv(e2)}" if e2>e1 else f"{nm} {pv(e1)}",*[t for t in tx.split('|') if t]],c,(xl,ym),19,(xl,x1),[(lp(z[3])-2,lp(z[2])+2) for z in P if z[2:4]!=(e1,e2)])
    for v,t in a.fold: tag([f'접는 선 {pv(float(v))}',*[u for u in t.split('|') if u]],W,(xl,lp(float(v))),17,(xl,x1))
    for v,t in a.line: tag([u for u in t.split('|')],GR,(xl,lp(float(v))),15,(x0,x1))
    for h,v,t in a.at:
        tm=tt(h,q.t2);xx=X(tm);sg={'고':-1,'저':1}.get(v,0)
        if sg:   # 봉의 고점·저점은 OKX 봉 값으로만. 못 받으면 어림하지 않고 표시를 뺌 (12/31 09:36 이동평균선에 찍힌 적 있음)
            b=None
            for u in('history-candles','candles','history-candles'):
                try: b=next((z for z in json.loads(subprocess.run(['curl','-s','-m','6',f"https://www.okx.com/api/v5/market/{u}?instId={q.i}&bar={ {60:'1H',240:'4H',1440:'1Dutc'}.get(int(m),str(int(m))+'m')}&limit=3&after={int(tm+bs+bs)*1000}"],capture_output=True,text=True).stdout)['data'] if int(z[0])==tm*1000),None)
                except Exception: b=None
                if b: break
                time.sleep(.4)
            if not b: print(f'⚠ {h} 봉 값을 못 받아 「{t}」 표시를 뺐음 — 값을 직접 주면 됨: --at {h} 48663.5 "{t}"');continue
            yy=lp(float(b[2] if sg<0 else b[3]))
        else: yy=lp(float(v))
        r=7*R;D.ellipse((xx-r,yy-r,xx+r,yy+r),outline=W,width=lw);tag([u for u in t.split('|')],W,(xx,yy),16)
    for r,t,c,F in CH: D.rounded_rectangle(r,int(4*R),fill=(18,20,27),outline=c,width=max(1,lw-2));D.text((r[0]+6*R,r[1]-.5*R),t,font=F,fill=c)
    for xx,yy,w,h,ls,c,F,sz,p,at in LB: D.line([p,at],fill=c,width=max(2,lw-1))
    for xx,yy,w,h,ls,c,F,sz,p,at in LB:
        D.rounded_rectangle([xx,yy,xx+w,yy+h],int(7*R),fill=(18,20,27),outline=c,width=max(2,lw-1))
        for i,t in enumerate(ls): D.text((xx+9*R,yy+3*R+i*(sz+7)*R),t,font=F,fill=c if i==0 else W)
    im.save(a.o);print('그림:',a.o)
if __name__=='__main__': main()
