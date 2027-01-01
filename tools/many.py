#!/usr/bin/env python3
"""여러 종목(6개까지)을 한꺼번에 훑어 볼 순서대로 한 묶음씩 (형 2027-01-01 20:58). 재는 것은 모두 quick.py, 여기는 줄이고 줄 세우기만
  python3 many.py                     기본 목록 DEF
  python3 many.py 3                   기본 목록의 앞 3개
  python3 many.py 비트코인 앤트로픽 SOXL   이것만
  python3 many.py -엔비디아 +TSLA        기본에서 빼고 넣기
  뒤에 --at "12/29 15:05" 를 붙이면 그때로 돌려 봄(시험용)
기본 목록을 바꾸려면 아래 DEF 한 줄만. 레이더 알림 종목은 따로임"""
import sys, os, io, re, contextlib, datetime as d
from multiprocessing import get_context
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quick as Q
DEF = ['BTC', 'ANTHROPIC', 'SOXL', 'SNDK', 'NVDA', 'ZEC']
AL = {'비트코인': 'BTC', '비트': 'BTC', '앤트로픽': 'ANTHROPIC', '엔트로픽': 'ANTHROPIC', '엔트로피': 'ANTHROPIC', 'ANT': 'ANTHROPIC', '샌디스크': 'SNDK', '엔비디아': 'NVDA', '지캐시': 'ZEC', '제트캐시': 'ZEC',
      '이더': 'ETH', '이더리움': 'ETH', '솔라나': 'SOL', '테슬라': 'TSLA'}
nm = lambda s: AL.get(s, s.upper().replace('-USDT-SWAP', ''))
def sig(c, s):   # 방금 마감한 5분봉이 그 방향 신호봉인가: 0 아님 1 보통 2 강함 (quick.legs와 같은 기준)
    (_, o, h, l, k), y = c[-1][:5], c[-2]
    if s < 0: o, h, l, k, p = -o, -l, -h, -k, -y[4]
    else: p = y[4]
    r = h - l
    if not (r > 0 and k > o and (k - l) / r >= .65): return 0
    return 2 if k - o >= r / 3 and (k - l) / r >= 2 / 3 and (h - k) / r <= .25 and k > p else 1
def one(a):
    S, cut = a; box = {}; old = Q.setups
    def hook(c, m15, ab, now): box.update(c=c); return old(c, m15, ab, now)
    Q.setups = hook; sys.argv = ['quick.py', S + '-USDT-SWAP'] + ([str(cut)] if cut else []); b = io.StringIO()
    try:
        with contextlib.redirect_stdout(b): Q.main()
    except (Exception, SystemExit) as e: return dict(S=S, err=repr(e)[:80])
    t = b.getvalue().split('\n'); g = lambda p: next((x[len(p):].strip() for x in t if x.startswith(p)), ''); c = box['c']
    K = []
    for x in t:
        if x.startswith('   ▸ '):
            x = x[5:].split(' → ')[0]; n = re.search(r'셋업 (\d)번|삼각형|최종 깃발|가운데', x); h = re.search('롱|숏', x.split(':')[0]); K.append((n[1] or n[0] if n else '', 1 if h and h[0] == '롱' else -1 if h else 0, x))
    big = g('1 큰 시간대:'); s = K[0][1] if K else 0; k = K[0][0] if K else ''
    al = sum((('위(' in x) == (s > 0)) for x in big.split(' → ')[0].split(' · ')) if s else 0
    if k == '8': z = 2   # 크트키는 15분봉 확정이 이미 조건에 들어 있음
    else: z = sig(c, s) if s else 0
    G = 3 if not K or k in ('삼각형', '가운데') else 2 if k == '최종 깃발' else 0 if z >= (2 if k in ('4', '5', '6', '7') else 1) else 1
    return dict(S=S, now=g('현재'), K=K, big=big, al=al, s=s, z=z, G=G, cyc=g('2 사이클:'), bar=g('5 신호봉:').split(' | ')[0], spot=g('볼 자리 재료(가까운 순)'), pat=g('4 패턴:'),
                star=[x.strip() for x in t if x.startswith('★ 유력') or x.lstrip().startswith('◎') and '★' in x], flat=any(x.startswith('⏸') for x in t), thin=sum(x[2] <= x[3] for x in c[-20:]),
                mix=len({q[1] for q in K[:3] if q[1]}) > 1, left=next((x.split('━━')[-1].strip() for x in t if '마감까지' in x), ''), cl={x[0]: x[4] for x in c})
def corr(a, b):   # 최근 하루 5분봉 움직임이 얼마나 같이 가나
    T = sorted(set(a) & set(b)); x = [a[q] / a[p] - 1 for p, q in zip(T, T[1:])]; y = [b[q] / b[p] - 1 for p, q in zip(T, T[1:])]; n = len(x)
    if n < 50: return 0
    mx, my = sum(x) / n, sum(y) / n; v = (sum((i - mx) ** 2 for i in x) * sum((j - my) ** 2 for j in y)) ** .5
    return sum((i - mx) * (j - my) for i, j in zip(x, y)) / v if v else 0
def pick(a):
    add = [x for x in a if x[0] not in '+-']; L = list(DEF)
    if add: L = DEF[:int(add[0])] if add[0].isdigit() and len(add) == 1 else [nm(x) for x in add]
    for x in a:
        if x[0] == '-': L = [y for y in L if y != nm(x[1:])]
        if x[0] == '+': L.append(nm(x[1:]))
    return list(dict.fromkeys(L))
def main():
    a = sys.argv[1:]; cut = 0
    if '--at' in a: i = a.index('--at'); n = d.datetime.now(Q.K); q = d.datetime.strptime(f'{n.year}/{a[i+1]}', '%Y/%m/%d %H:%M').replace(tzinfo=Q.K); q = q if q <= n else q.replace(year=n.year - 1); cut = int(q.timestamp() * 1000); del a[i:i+2]
    L = pick(a)
    if not 1 <= len(L) <= 6: sys.exit(f'{len(L)}개 — 1개에서 6개까지: {" ".join(L)}')
    with get_context('spawn').Pool(len(L)) as p: R = p.map(one, [(s, cut) for s in L], 1)
    bad = [r for r in R if 'err' in r]; R = [r for r in R if 'err' not in r]
    R.sort(key=lambda r: (r['G'], r['mix'], r['flat'] and not (r['K'] and r['K'][0][0] in '56'), -r['al'], -r['z']))
    print('⛔ 순서는 볼 순서일 뿐 들어가라는 말이 아님. 답은 종목마다 한 줄, 볼 만한 1~2개만 고르고, 형이 고르면 그 종목만 quick.py로 틀 전체. 수수료는 안 넣음')
    if R: print(f"━━ {len(R)}종목 · {R[0]['left']} ━━")
    last = None
    for r in R:
        if r['G'] != last: last = r['G']; print(('● 먼저 볼 것 — 셋업 모양에 방금 봉이 신호봉', '○ 기다릴 것 — 모양은 있고 신호봉은 아직', '△ 최종 깃발 — 스캘핑만, 제일 조심할 자리', '✕ 하지 말자 — 이름 붙일 셋업이 없거나 가운데·수렴')[last])
        k = r['K'][0][2] if r['K'] else '셋업 모양 없음'; w = '롱' if r['s'] > 0 else '숏'
        print(f"{r['S']} {r['now']} | {k}")
        print(f"   큰 시간대 {r['big'].split(' → ')[-1]}" + (f" ({w} 쪽 {r['al']}/3)" if r['s'] else '') + f" | {r['cyc']} | 방금 봉 {r['bar'].replace('방금 ', '')}" + (f" → {w} 신호봉 {('아님', '보통', '강함')[r['z']]}" if r['s'] and r['K'][0][0] != '8' else ''))
        print(f"   자리 {r['spot']}")
        o = [x[2] for x in r['K'][1:3]]
        if o: print('   다른 이름:', ' / '.join(o))
        f = (['위아래 이름이 같이 나옴(엇갈림)'] if r['mix'] else []) + (['⏸ 5분 방향 없음'] if r['flat'] else []) + ([f"거래 얇음(20봉 중 {r['thin']}봉이 안 움직임)"] if r['thin'] >= 4 else []) + ([r['pat']] if '밀림' in r['pat'] else []) + r['star']
        if f: print('   ⚠', ' · '.join(f))
    P = [(x['S'], y['S'], corr(x['cl'], y['cl']), x['s'] == y['s'] != 0 and x['G'] < 3 and y['G'] < 3) for i, x in enumerate(R) for y in R[i+1:]]
    P = sorted((p for p in P if p[2] >= .6), key=lambda p: -p[2])
    if P: print('같이 움직임(최근 하루):', ' · '.join(f"{x}-{y} {v:.2f}{' ← 지금 같은 방향, 하나만' if z else ''}" for x, y, v, z in P))
    for r in bad: print(f"✗ {r['S']}: 못 받음 — OKX 무기한에 없는 이름이거나 연결 실패 ({r['err']})")
if __name__ == '__main__': main()
