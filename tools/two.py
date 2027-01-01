# 15분봉(참조) + 5분봉(기준)을 한 장에. 같은 상자·선·알람을 두 봉에 똑같이 그린다. 자리와 말은 Claude와 형이 정하고 이 코드는 그리기만 한다
# python3 two.py BTC-USDT-SWAP -o out.png --box 48812.4 49487.7 "01/01 01:30" --line "01/01 07:20" 고 "01/01 12:00" 고 --line "01/01 01:50" 저 "01/01 13:40" 저 \
#   --up 49250 "위로 5분봉 2개 마감: 롱 쪽" --dn 49070 "아래로 5분봉 2개 마감: 숏 쪽" --top "15분봉 한마디" --bot "5분봉 한마디" --say "판정 한 줄" [--n15 64 --n5 84] [--at "01/01 14:05" 저 "글"]
import argparse,json,subprocess,datetime as d
from PIL import Image,ImageDraw,ImageFont
a=argparse.ArgumentParser();A=a.add_argument
A('inst');A('-o',default='two.png');A('--box',nargs=3);A('--line',nargs=4,action='append',default=[]);A('--up',nargs=2);A('--dn',nargs=2);A('--top',default='');A('--bot',default='');A('--say',default='')
A('--n15',type=int,default=64);A('--n5',type=int,default=84);A('--at',nargs=3,action='append',default=[])
g=a.parse_args();K=d.timezone(d.timedelta(hours=9));N=d.datetime.now(K)
def get(b):
    u=f'https://www.okx.com/api/v5/market/candles?instId={g.inst}&bar={b}&limit=300'
    r=json.loads(subprocess.run(['curl','-s','-m','10',u],capture_output=True,text=True).stdout)['data'][::-1]
    return [(d.datetime.fromtimestamp(int(x[0])/1000,K),*map(float,x[1:5]),x[8]=='1') for x in r]
def ts(s):
    t=d.datetime.strptime(f'{N.year}/{s}','%Y/%m/%d %H:%M').replace(tzinfo=K);return t if t<=N+d.timedelta(days=1) else t.replace(year=N.year-1)
def ema(r):
    e=r[0][4];o=[]
    for x in r: e+=(x[4]-e)*2/21;o.append(e)
    return o
S5,S15=get('5m'),get('15m');now=S5[-1][4];n0=lambda v:f'{v:,.0f}' if v>=1000 else f'{v:,.2f}'
def pt(s,k):                                            # 그 시각 5분봉의 고점·저점 = 선의 점
    t=ts(s);b=[x for x in S5 if x[0]==t] or [x for x in S15 if x[0]<=t][-1:];return t,b[0][2] if k=='고' else b[0][3]
LN=[(pt(*l[:2]),pt(*l[2:])) for l in g.line];LAT=lambda l,t:l[0][1]+(l[1][1]-l[0][1])*((t-l[0][0])/(l[1][0]-l[0][0]))
BG,PAN,INK,MUT,GRD=(18,20,27),(25,28,37),(236,239,245),(160,167,180),(44,48,60)
UPC,DNC,GR,RD,YE,PU,BL=(38,166,120),(226,84,84),(70,214,150),(255,112,112),(255,205,92),(190,160,255),(120,175,255)
F=lambda s,b=1:ImageFont.truetype(f"/usr/share/fonts/opentype/noto/NotoSansCJK-{'Bold' if b else 'Regular'}.ttc",s,index=1)
W,H=1400,1800;im=Image.new('RGB',(W,H),BG)
def panel(y0,y1,S,n,mn,name,every,big):
    L=Image.new('RGB',(W,H),BG);D=ImageDraw.Draw(L,'RGBA');D.rounded_rectangle([20,y0,W-20,y1],12,fill=PAN)
    r=S[-n:];e=ema(S)[-n:];x0,x1=34,W-150;st=(x1-x0-(250 if big else 190))/len(r);X=lambda t:x0+st*((t-r[0][0])/d.timedelta(minutes=mn)+.5)
    v=[x[2] for x in r]+[x[3] for x in r]+[float(q[0]) for q in (g.up,g.dn) if q];lo,hi=min(v),max(v);p=(hi-lo)*.05;lo-=p;hi+=p*3.4;Y=lambda q:y1-44-(q-lo)/(hi-lo)*(y1-y0-56)
    def T(x,y,s,z,c,an='la'):
        f=F(z);q=D.textbbox((x,y),s,font=f,anchor=an);D.rounded_rectangle([q[0]-7,q[1]-5,q[2]+7,q[3]+5],6,fill=PAN+(235,));D.text((x,y),s,font=f,fill=c,anchor=an)
    def tag(q,c,fill): D.rounded_rectangle([x1+6,Y(q)-19,W-26,Y(q)+19],6,fill=c if fill else PAN,outline=c,width=3);D.text((W-33,Y(q)),n0(q),font=F(25),fill=BG if fill else c,anchor='rm')
    if g.box:
        lo_,hi_=float(g.box[0]),float(g.box[1]);a_=max(x0,X(ts(g.box[2]))-st/2);m=(lo_+hi_)/2
        D.rectangle([a_,Y(hi_),x1,Y(lo_)],fill=PU+(16,),outline=PU,width=3)
        for x in range(int(a_),x1,24): D.line([(x,Y(m)),(x+13,Y(m))],fill=PU+(200,),width=2)
    en=N+d.timedelta(minutes=mn*(190/st if not big else 250/st)*.55)
    if len(LN)==2:
        t=max(l[0][0] for l in LN);s0=max(t,r[0][0]);te=en
        while LAT(LN[0],te)<LAT(LN[1],te) and te>N: te-=d.timedelta(minutes=2)
        D.polygon([(X(s0),Y(LAT(LN[0],s0))),(X(te),Y(LAT(LN[0],te))),(X(te),Y(LAT(LN[1],te))),(X(s0),Y(LAT(LN[1],s0)))],fill=MUT+(44,));en=te
    for i in range(1,len(r)): D.line([(X(r[i-1][0]),Y(e[i-1])),(X(r[i][0]),Y(e[i]))],fill=BL,width=3)
    for i,(t,o,h,l,c,ok) in enumerate(r):
        col=UPC if c>=o else DNC;w=max(2,st*.34);D.line([(X(t),Y(h)),(X(t),Y(l))],fill=col,width=3);D.rectangle([X(t)-w,min(Y(o),Y(c)),X(t)+w,max(Y(o),Y(c))+1],fill=col if ok else PAN,outline=col,width=2)
        if t.minute==0 and t.hour%every==0: D.text((X(t),y1-22),t.strftime('%H:%M'),font=F(21,0),fill=MUT,anchor='mm')
    for l in LN:
        s0=max(l[0][0],r[0][0]);D.line([(X(s0),Y(LAT(l,s0))),(X(en),Y(LAT(l,en)))],fill=YE,width=4)
        for q in l:
            if q[0]>=r[0][0]: D.ellipse([X(q[0])-8,Y(q[1])-8,X(q[0])+8,Y(q[1])+8],fill=BG,outline=YE,width=3)
    for q,c,s in ((g.up,GR,1),(g.dn,RD,-1)):
        if q:
            v=float(q[0]);D.line([(X(N)-st*(14 if big else 7),Y(v)),(x1,Y(v))],fill=c,width=4);tag(v,c,1)
            if big: T(x1-8,Y(v)-14*s,q[1],25,c,'rd' if s>0 else 'ra')
    if g.box: tag(hi_,PU,0);tag(lo_,PU,0) if lo<lo_ else 0
    for tt,k,s in g.at:
        q=pt(tt,k);y=Y(q[1]);u=-1 if k=='고' else 1;D.line([(X(q[0]),y+u*12),(X(q[0]),y+u*70)],fill=INK,width=3);D.ellipse([X(q[0])-10,y-10,X(q[0])+10,y+10],outline=INK,width=3);T(X(q[0]),y+u*74,s,23,INK,'md' if u<0 else 'ma')
    D.ellipse([X(r[-1][0])-12,Y(now)-12,X(r[-1][0])+12,Y(now)+12],outline=INK,width=4);T(40,y0+14,name,30,INK)
    im.paste(L.crop((20,y0,W-20,y1+1)),(20,y0))
D=ImageDraw.Draw(im);D.text((28,22),f"{g.inst.split('-')[0]} 15분봉과 5분봉",font=F(44),fill=INK);D.text((W-28,50),f'{N:%Y-%m-%d %H:%M} · 지금 {n0(now)}',font=F(28,0),fill=MUT,anchor='rm')
panel(94,800,S15,g.n15,15,f'15분봉 (참조)  {g.top}',3,0);panel(820,1640,S5,g.n5,5,f'5분봉 (기준)  {g.bot}',1,1)
D.text((28,1664),g.say,font=F(32),fill=YE);D.text((28,1712),'진입 · 손절 · 관리는 5분봉. 15분봉은 자리와 모양을 한 번 더 확인하는 용도',font=F(26),fill=INK)
D.text((28,1752),'파란 선 = 그 봉의 20 EMA · 보라 = 상자와 가운데 점선 · 노란 선 = 수렴 · 속 빈 봉 = 마감 전 · 흰 동그라미 = 지금 가격',font=F(22,0),fill=MUT)
im.save(g.o);print(g.o,N.strftime('%H:%M:%S'),now,*(f'{LAT(l,N):.0f}' for l in LN));print('15분',*[(x[0].strftime('%H:%M'),*x[1:]) for x in S15[-3:]],'EMA',round(ema(S15)[-1]));print('5분',*[(x[0].strftime('%H:%M'),*x[1:]) for x in S5[-4:]],'EMA',round(ema(S5)[-1]))
