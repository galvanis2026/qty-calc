# 큰 그림 한 장 (주간 = 주봉+일봉, --day 면 일봉+4시간). 국면·자리는 Claude와 형이 정하고 이 코드는 그리기만 한다
# python3 bigpic.py BTC-USDT-SWAP -o out.png --from 12/04 --up 51724 53610 "12/4 고점" --dn 47650 44423 "지난주 저점" \
#   --open 49256 "이번 주 시가" --mark 12/31 "글" --top "주봉 한마디" --bot "일봉 한마디" [--day --near 위 아래 = 오늘 볼 자리]
import argparse,json,subprocess,datetime as d
from PIL import Image,ImageDraw,ImageFont
a=argparse.ArgumentParser();A=a.add_argument
A('inst');A('-o',default='big.png');A('--from',dest='fr',default='');A('--up',nargs=3);A('--dn',nargs=3);A('--open',nargs=2);A('--near',nargs=2)
A('--mark',nargs=2,action='append',default=[]);A('--top',default='');A('--bot',default='');A('--day',action='store_true');A('--lows',type=int,default=0)
g=a.parse_args();KST=d.timezone(d.timedelta(hours=9))
def get(b,n):
    u=f'https://www.okx.com/api/v5/market/candles?instId={g.inst}&bar={b}&limit={n}'
    r=json.loads(subprocess.run(['curl','-s','-m','10',u],capture_output=True,text=True).stdout)['data'][::-1]
    return [(d.datetime.fromtimestamp(int(x[0])/1000,KST),*map(float,x[1:5]),x[8]=='1') for x in r]
def ema(r):
    e=r[0][4];o=[]
    for x in r: e+=(x[4]-e)*2/21;o.append(e)
    return o
BG,PAN,INK,MUT,GRD=(18,20,27),(25,28,37),(236,239,245),(160,167,180),(44,48,60)
UPC,DNC,GRN,RED,YEL,BLU=(38,166,120),(226,84,84),(70,214,150),(255,112,112),(255,205,92),(120,175,255)
F=lambda s,b=1:ImageFont.truetype(f"/usr/share/fonts/opentype/noto/NotoSansCJK-{'Bold' if b else 'Regular'}.ttc",s,index=1)
W,H=1400,1800;im=Image.new('RGB',(W,H),BG);D=ImageDraw.Draw(im,'RGBA');n0=lambda v:f'{v:,.0f}' if v>=1000 else f'{v:,.2f}'
def dash(p,q,c,w=3,on=14,off=9):
    L=((q[0]-p[0])**2+(q[1]-p[1])**2)**.5;t=0
    while t<L:
        u,v=t/L,min(1,(t+on)/L);D.line([(p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u),(p[0]+(q[0]-p[0])*v,p[1]+(q[1]-p[1])*v)],fill=c,width=w);t+=on+off
def head(p,q,c):
    L=((q[0]-p[0])**2+(q[1]-p[1])**2)**.5;ux,uy=(q[0]-p[0])/L,(q[1]-p[1])/L
    D.polygon([(q[0]+ux*14,q[1]+uy*14),(q[0]-uy*11-ux*6,q[1]+ux*11-uy*6),(q[0]+uy*11-ux*6,q[1]-ux*11-uy*6)],fill=c)
def text(x,y,s,sz,c=INK,b=1,an='la',pad=6):
    f=F(sz,b);q=D.textbbox((x,y),s,font=f,anchor=an);D.rounded_rectangle([q[0]-pad,q[1]-pad,q[2]+pad,q[3]+pad],6,fill=PAN+(225,));D.text((x,y),s,font=f,fill=c,anchor=an);return q
def panel(y0,y1,r,e,fut,lo,hi,fmt,every,tags=()):
    x0,x1=20,W-150;D.rounded_rectangle([x0,y0,W-20,y1],12,fill=PAN);st=(x1-x0-20-fut)/len(r)
    Y=lambda p:y1-48-(p-lo)/(hi-lo)*(y1-y0-64);X=lambda i:x0+14+st*(i+.5)
    k=10**(len(str(int(hi-lo)))-1);k=k if (hi-lo)/k>=4 else k/2 if (hi-lo)/k>=2 else k/4;v=(lo//k+1)*k
    while v<hi:
        D.line([(x0+8,Y(v)),(x1,Y(v))],fill=GRD,width=1);
        if all(abs(Y(v)-Y(q))>34 for q in tags): D.text((W-30,Y(v)),n0(v),font=F(22,0),fill=MUT,anchor='rm')
        v+=k
    for i in range(1,len(r)):
        if lo<e[i-1]<hi and lo<e[i]<hi: D.line([(X(i-1),Y(e[i-1])),(X(i),Y(e[i]))],fill=BLU,width=3)
    for i,(t,o,h,l,c,done) in enumerate(r):
        col=UPC if c>=o else DNC;w=max(3,st*.34);D.line([(X(i),Y(h)),(X(i),Y(l))],fill=col,width=3)
        D.rectangle([X(i)-w,min(Y(o),Y(c)),X(i)+w,max(Y(o),Y(c))+1],fill=col if done else PAN,outline=col,width=3)
        if i%every==0: D.text((X(i),y1-26),t.strftime(fmt).lstrip('0'),font=F(20,0),fill=MUT,anchor='mm')
    return X,Y,x0,x1,st
big,sml=('1Dutc','4H') if g.day else ('1Wutc','1Dutc');nb,ns=('일봉','4시간봉') if g.day else ('주봉','일봉')
R=get(big,120);E=ema(R);R,E=R[-34:],E[-34:];S=get(sml,200);ES=ema(S)
m=[i for i,x in enumerate(S) if x[0].strftime('%m/%d')==g.fr];i0=m[-1] if m and not g.day else m[0] if m else len(S)-(42 if g.day else 30);S,ES=S[i0:],ES[i0:]
now=S[-1][4];up=[float(v) for v in g.up[:2]] if g.up else [];dn=[float(v) for v in g.dn[:2]] if g.dn else []
D.text((28,22),f"{g.inst.split('-')[0]} {'일간' if g.day else '주간'} 큰 그림",font=F(44),fill=INK);D.text((W-28,50),f"{d.datetime.now(KST):%Y-%m-%d %H:%M} · 지금 {n0(now)}",font=F(28,0),fill=MUT,anchor='rm')
# 위: 큰 시간대
lo,hi=min(x[3] for x in R),max(x[2] for x in R);p=(hi-lo)*.06
X,Y,x0,x1,st=panel(94,620,R,E,40,lo-p*2,hi+p*6.5,'%m/%d',6)
if up and dn: D.rectangle([X(len(R)-5)-st/2,Y(up[0]),x1,Y(dn[0])],fill=YEL+(50,),outline=YEL,width=2)
ih=max(range(len(R)),key=lambda i:R[i][2]);il=min(range(len(R)),key=lambda i:R[i][3])
text(X(ih),Y(R[ih][2])-12,n0(R[ih][2]),24,an='md');text(X(il),Y(R[il][3])+12,n0(R[il][3]),24,an='ma')
text(40,112,f'{nb}  {g.top}',30);D.text((40,160),'파란 선 = 20 EMA · 속 빈 봉 = 아직 마감 전',font=F(22,0),fill=BLU)
if up and dn: D.text((462,160),'노란 상자 = 기본 그림',font=F(22,0),fill=YEL)
# 아래: 자리를 보는 시간대
v=[x[3] for x in S]+[x[2] for x in S]+up+dn;lo,hi=min(v),max(v);p=(hi-lo)*.05
X,Y,x0,x1,st=panel(640,1640,S,ES,330,lo-p*1.8,hi+p*3.2,'%m/%d',6 if g.day else 4,up+dn+[float(v) for v in g.near or []]);xn=X(len(S)-1);L=len(S)
text(40,658,f'{ns}  {g.bot}',30)
if up and dn:
    D.rectangle([xn+st,Y(up[0]),x1,Y(dn[0])],fill=YEL+(34,))
if g.open: o=float(g.open[0]);dash((X(max(0,L-5))-st/2,Y(o)),(x1,Y(o)),YEL,2,6,8)
def key(q,name,c,s):
    i=next((i for i,x in enumerate(S) if (x[2] if s>0 else x[3])==q[0]),0)
    D.line([(X(i),Y(q[0])),(x1,Y(q[0]))],fill=c,width=5);D.rounded_rectangle([x1+4,Y(q[0])-19,W-24,Y(q[0])+19],6,fill=c);D.text((W-30,Y(q[0])),n0(q[0]),font=F(25),fill=BG,anchor='rm')
    j=next((i for i,x in enumerate(S) if (x[2] if s>0 else x[3])==q[1]),0);dash((X(j),Y(q[1])),(x1,Y(q[1])),c,2,10,8)
    D.rounded_rectangle([x1+4,Y(q[1])-19,W-24,Y(q[1])+19],6,fill=PAN,outline=c,width=3);D.text((W-30,Y(q[1])),n0(q[1]),font=F(25),fill=c,anchor='rm')
    P=[(xn+st*1.1,Y(now)),(xn+110,Y(q[0]+(q[1]-q[0])*.45)),(xn+165,Y(q[0]+(q[1]-q[0])*.08)),(xn+255,Y(q[1])+ (18 if s>0 else -18))]
    for p1,p2 in zip(P,P[1:]): dash(p1,p2,c,5)
    head(P[-2],P[-1],c);D.ellipse([P[1][0]-10,P[1][1]-10,P[1][0]+10,P[1][1]+10],fill=BG,outline=c,width=4)
    if s>0: text(xn-st*1.6,Y(q[0])-12,f"{n0(q[0])} 위로 일봉 마감 → 그림이 바뀜",28,c,an='rd');text(xn-st*1.6,Y(q[1])+12,f'다음 갈 곳 {n0(q[1])} ({name})',26,c,0,an='ra')
    else: text(xn+50,Y(q[0])+34,f"{n0(q[0])} 아래로 일봉 마감",26,c,an='ra');text(xn+50,Y(q[0])+74,'→ 그림이 바뀜',26,c,an='ra');text(xn+50,Y(q[1])+14,f'다음 갈 곳 {n0(q[1])} ({name})',26,c,0,an='ra')
if up: key(up,g.up[2],GRN,1)
if dn: key(dn,g.dn[2],RED,-1)
if up and dn: text((xn+st+x1)/2+20,Y(up[0])+18,'기본 그림',28,YEL,an='ma');text((xn+st+x1)/2+20,Y(up[0])+62,'이 안에서 왔다 갔다',24,YEL,0,an='ma')
if g.open: text(x1-8,Y(float(g.open[0]))+14,f'{g.open[1]} {n0(float(g.open[0]))}',24,YEL,0,an='ra')
if g.near:                                          # 오늘 볼 자리 위·아래 (알람 걸 곳)
    for q,s0 in zip(map(float,g.near),(1,-1)):
        D.line([(xn-st*8,Y(q)),(x1,Y(q))],fill=INK,width=3);D.rounded_rectangle([x1+4,Y(q)-19,W-24,Y(q)+19],6,fill=INK);D.text((W-30,Y(q)),n0(q),font=F(25),fill=BG,anchor='rm')
        text(x1-8,Y(q)+(-12 if s0>0 else 12),f"오늘 볼 자리 {'위' if s0>0 else '아래'}",24,INK,an='rd' if s0>0 else 'ra')
if g.lows:                                          # 높아지는 저점(앞뒤 2봉 기준) 점
    z=[i for i in range(1,L-1) if S[i][3]==min(x[3] for x in S[max(0,i-2):i+3])][-g.lows:]
    for i in z: D.ellipse([X(i)-8,Y(S[i][3])+6,X(i)+8,Y(S[i][3])+22],fill=BG,outline=INK,width=3)
    for i in z:
        if S[i][3] not in dn: text(X(i),Y(S[i][3])+30,n0(S[i][3]),22,INK,0,an='ma',pad=3)
for k,(day,s) in enumerate(g.mark):
    i=[i for i,x in enumerate(S) if x[0].strftime('%m/%d')==day][-1];yy=718+k*52;hx,hy=X(i),Y(S[i][2]);q=text(min(X(i)+120,x1-10),yy,s,26,INK,an='ra')
    D.line([(hx,q[3]+8),(hx,hy-14)],fill=INK,width=3);D.ellipse([hx-11,hy-13,hx+11,hy+9],outline=INK,width=4)
y=1664
for s,c in ((f"바뀌는 기준은 일봉 마감(매일 09시). 봉 중간에 넘은 것은 안 친다. 점선은 예측이 아니라 \"이렇게 되면\"",INK),("쓰는 곳: 목표를 어디로 잡나 · 끌고 갈까 스캘핑할까",GRN),("안 쓰는 곳: 5분봉 진입 이유 · 손절 넓히기 · 꼬리 하나 보고 받기",RED)): D.text((28,y),s,font=F(28),fill=c);y+=42
im.save(g.o);print(g.o,n0(now))
