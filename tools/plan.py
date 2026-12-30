#!/usr/bin/env python3
"""형이 올린 캡처 위에 바로 계획을 그림 (12/31 08:44 형 "내가 차트를 올려주면 네가 거기에 그림을 그려주고 · 시간이 생명")
레이더 「캡처」는 맨 윗줄에 눈금이 적혀 있어(index.html capStrip) 잴 것이 없음. OKX 화면·옛 캡처는 --y --x --box로 손으로 줌.
  python3 tools/plan.py 캡처.png                              눈금·형이 그린 것·진입/손절만 읽어서 찍음
  python3 tools/plan.py 캡처.png -o 그림.png --long 49720-49784 49440 50080 "둘째 선 끝 + 신호봉" --short 50050-50100 50220 49740 "위쪽 끝 두 번째 꼭대기"
      --fold 49440 "5분봉 마감이면 접기" --line 49738 "가운데: 여기선 안 함" --at 08:35 고 "세 번째 밀기" --path 08:50:49960,+4:49760,+10:50150 --thirds --u 25
  --long/--short  진입 구간, 손절, 익절(없으면 -), 글.  --at 시각, 고|저|값, 글.  --path 시각 또는 +봉수:값
  손 눈금: --y 값1 y1 값2 y2 --x 08:00 x1 09:00 x2 --box 왼 위 오른 아래 (--bar 5)"""
import sys,json,argparse,datetime as d
from PIL import Image,ImageDraw,ImageFont
import numpy as np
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
class Ax:   # 값·시각 ↔ 그림 좌표
    def __init__(s,S,L):
        k=S['k'];ox,oy=L['o'];p1,y1,p2,y2=L['p'];t1,x1,t2,x2=L['x'];b=L['b'];s.i,s.now=L['i'],L['c']
        s.Y=lambda p:(oy+y1+(p1-p)*(y2-y1)/(p1-p2))*k;s.X=lambda t:(ox+x1+(t-t1)*(x2-x1)/(t2-t1))*k
        s.box=[(ox+b[0])*k,(oy+b[1])*k,(ox+b[2])*k,(oy+b[3])*k];s.t2=t2;s.k=k;s.d=L.get('d',[]);s.e,s.s=L.get('e'),L.get('s')
def main():
    A=argparse.ArgumentParser();A.add_argument('img');A.add_argument('-o');A.add_argument('--long',nargs=4,action='append',default=[]);A.add_argument('--short',nargs=4,action='append',default=[])
    A.add_argument('--fold',nargs=2,action='append',default=[]);A.add_argument('--line',nargs=2,action='append',default=[]);A.add_argument('--at',nargs=3,action='append',default=[]);A.add_argument('--path',action='append',default=[])
    A.add_argument('--thirds',action='store_true');A.add_argument('--u',type=float);A.add_argument('--pane',type=int,default=0);A.add_argument('--bar',type=float)
    A.add_argument('--y',nargs=4,type=float);A.add_argument('--x',nargs=4);A.add_argument('--box',nargs=4,type=float);a=A.parse_args()
    im=Image.open(a.img).convert('RGB');S=strip(im);T0=int(d.datetime.now(K).replace(hour=0,minute=0,second=0,microsecond=0).timestamp())
    def tt(s,lim=None):
        h,m=s.split(':');t=T0+int(h)*3600+int(m)*60;return t-86400 if lim and t>lim+3600 else t
    if a.y:
        if not(a.x and a.box): sys.exit('손 눈금은 --y --x --box 셋 다 필요')
        t1,x1,t2,x2=tt(a.x[0]),float(a.x[1]),tt(a.x[2]),float(a.x[3]);t1-=86400*(t1>t2);S={'k':1,'t':t2,'l':[{'i':'','b':a.box,'c':0,'o':[0,0],'p':a.y,'x':[t1,x1,t2,x2]}]}
    if not S: sys.exit('✗ 이 그림에는 눈금이 안 적혀 있음 (레이더 「캡처」가 아니거나 다시 압축됨) → --y --x --box로 손 눈금')
    L=S['l'][min(a.pane,len(S['l'])-1)];m=a.bar or {'1m':1,'3m':3,'5m':5,'15m':15,'30m':30,'1H':60,'4H':240,'1D':1440}.get(L.get('tf'),5);q=Ax(S,L);bs=m*60;Y,X=q.Y,q.X;x0,y0,x1,y1=q.box
    print(f"✓ 눈금 읽음: {q.i} {L.get('tf','')} · 캡처 {hm(S['t'])} · 가격 {q.now}"+(f" · 형이 찍은 값 진입 {q.e} 손절 {q.s}" if q.e else ''))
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
            dist=abs(far-sl);u=f' · {a.u/dist:.4f} BTC ({a.u:g}U)' if a.u else '';print(f"  {'롱' if s>0 else '숏'} 진입 {e1:g}~{e2:g} · 손절 {sl:g} (거리 {dist:.0f}){f' · 익절 {tp:g} ({abs(tp-far)/dist:.1f}배)' if tp else ' · 익절 없음'}{u}")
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
        nm=('롱 ' if s>0 else '숏 ') if len(P)>1 else '';D.line((zx,lp(sl),x1,lp(sl)),fill=ORG,width=lw);chip(sl,f'{nm}손절 {sl:,.0f}',ORG)
        if tp: dash([(zx,lp(tp)),(x1,lp(tp))],YL);chip(tp,f'{nm}익절 {tp:,.0f}',YL)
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
        nm='롱' if s>0 else '숏';tag([f"{nm} {e1:,.0f}~{e2:,.0f}" if e2>e1 else f"{nm} {e1:,.0f}",*[t for t in tx.split('|') if t]],c,(xl,ym),19,(xl,x1),[(lp(z[3])-2,lp(z[2])+2) for z in P if z[2:4]!=(e1,e2)])
    for v,t in a.fold: tag([f'접는 선 {float(v):,.0f}',*[u for u in t.split('|') if u]],W,(xl,lp(float(v))),17,(xl,x1))
    for v,t in a.line: tag([u for u in t.split('|')],GR,(xl,lp(float(v))),15,(x0,x1))
    for h,v,t in a.at:
        tm=tt(h,q.t2);xx=X(tm);sg={'고':-1,'저':1}.get(v,0)
        if sg:   # 봉의 위·아래 끝을 그림에서 찾음
            col=busy[int(y0):int(y1),int(max(x0,xx-1)):int(xx+2)].max(1);ys=np.where(col>0)[0];lo_,hi_=(ys[0],ys[-1]) if len(ys) else (0,int(y1-y0));yy=y0+(lo_ if sg<0 else hi_)
            try:
                import subprocess;J=json.loads(subprocess.run(['curl','-s','-m','6',f"https://www.okx.com/api/v5/market/history-candles?instId={q.i}&bar={int(m)}m&limit=2&after={(tm+bs)*1000}"],capture_output=True,text=True).stdout)['data'];b=[z for z in J if int(z[0])==tm*1000]
                if b: yy=lp(float(b[0][2] if sg<0 else b[0][3]))
            except Exception as e: pass
        else: yy=lp(float(v))
        r=7*R;D.ellipse((xx-r,yy-r,xx+r,yy+r),outline=W,width=lw);tag([u for u in t.split('|')],W,(xx,yy),16)
    for r,t,c,F in CH: D.rounded_rectangle(r,int(4*R),fill=(18,20,27),outline=c,width=max(1,lw-2));D.text((r[0]+6*R,r[1]-.5*R),t,font=F,fill=c)
    for xx,yy,w,h,ls,c,F,sz,p,at in LB: D.line([p,at],fill=c,width=max(2,lw-1))
    for xx,yy,w,h,ls,c,F,sz,p,at in LB:
        D.rounded_rectangle([xx,yy,xx+w,yy+h],int(7*R),fill=(18,20,27),outline=c,width=max(2,lw-1))
        for i,t in enumerate(ls): D.text((xx+9*R,yy+3*R+i*(sz+7)*R),t,font=F,fill=c if i==0 else W)
    im.save(a.o);print('그림:',a.o)
if __name__=='__main__': main()
