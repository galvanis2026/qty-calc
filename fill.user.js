// ==UserScript==
// @name         플래그 레이더 주문 채우기 (폰)
// @namespace    galvanis2026
// @version      1.2.0
// @description  링크에 담긴 진입·손절·익절·수량을 OKX·Breakout(프랍) 트리거 주문창에 채우고 다시 읽어 확인합니다. OKX 포지션·손절·주문을 글로 복사하는 「Claude에 보내기」 단추. 주문 버튼은 누르지 않습니다.
// @match        https://www.okx.com/trade-swap/*
// @match        https://www.okx.com/*/trade-swap/*
// @match        https://trade.breakoutprop.com/*
// @run-at       document-start
// @noframes
// @grant        none
// @downloadURL  none
// ==/UserScript==
// 폰 파이어폭스 + 탬퍼몽키용. 거래소 화면에서 도는 코드라 자동 업데이트를 꺼 둠(@downloadURL none) — 새 버전은 형이 직접 눌러 설치
// 하는 일: 주문 칸에 값 넣기·다시 읽기. 안 하는 일: 매수/매도 버튼 누르기, 로그인·계정 건드리기, 값을 밖으로 보내기
// (1.5) 낡은 ✅ 막기: 감시가 멈추면(20분·확장 새로 고침·다른 탭에 새로 채움) 회색 '검증 멈춤'으로 바뀜, 채운 시각을 늘 보여 줌
// (1.4) 검증 공통: 채운 뒤 주문창을 다시 읽은 결과를 안내판에 그리고 레이더로 보냄. 화면을 읽기만 하고 주문 버튼은 누르지 않음
(function () {
  if (window.__qcV) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const numOf = s => { const m = String(s == null ? '' : s).replace(/,/g, '').match(/[-+−]?\d+(?:\.\d+)?/); return m ? parseFloat(m[0].replace('−', '-')) : NaN };
  const same = (a, b) => isFinite(a) && isFinite(b) && Math.abs(a - b) <= Math.max(1e-9, Math.abs(b) * 1e-9);
  // 항목 하나 = {k 이름, s 상태(ok 맞음·bad 틀림·warn 주의·unk 못 읽음), got 화면 값, want 계산기 값, note 설명}
  const worst = I => !I.length ? 'unk' : I.some(x => x.s === 'bad') ? 'bad' : I.some(x => x.s === 'unk') ? 'unk' : I.some(x => x.s === 'warn') ? 'warn' : 'ok';
  const IC = { ok: '✅', bad: '❌', warn: '⚠️', unk: '❓' }, CO = { ok: '#26a69a', bad: '#ef5350', warn: '#f5c400', unk: '#f5c400' };
  const line = x => x.note || `${x.k} ${x.got == null || x.got === '' ? '비어 있음' : x.got}${x.want != null ? ` (계산기 ${x.want})` : ''}`;
  function head(stage, I, note) {
    const w = worst(I), n = I.filter(x => x.s === 'bad').length;
    if (stage === 'old') return ['⏹', '#8a93a0', note || '검증이 멈췄어요 — 다시 채우기를 누르세요'];
    if (stage === 'placing') return ['⏳', '#9cc4ff', '주문이 걸렸는지 확인하는 중…'];
    if (stage === 'placed') return [IC[w], CO[w], w === 'ok' ? '주문 걸림 · 손절 붙음' : w === 'bad' ? '주문은 걸렸는데 다른 곳이 있어요' : '주문은 걸렸어요 — 아래는 직접 확인'];
    return [IC[w], CO[w], w === 'ok' ? '전부 맞게 들어감' : w === 'bad' ? n + '곳이 달라요 — 주문하지 말고 확인' : w === 'warn' ? '값은 맞는데 주의할 점이 있어요' : '못 읽은 칸이 있어요 — 직접 확인'];
  }
  const hasExt = false;
  const ctx = () => false;
  const cut = () => hasExt && !ctx();
  let box = null, off = null;
  const hms = t => { const d = new Date(t), z = n => String(n).padStart(2, '0'); return z(d.getHours()) + ':' + z(d.getMinutes()) + ':' + z(d.getSeconds()) };
  function show(o) {   // o = {col, title, sub, stage, items, foot, onRe, onClose, note, at(채운 시각)}
    if (!box) { box = document.createElement('div'); box.id = 'qcVbox'; document.documentElement.appendChild(box) }
    const [ic, co, tx] = head(o.stage, o.items, o.note), pos = off ? `left:${off.x}px;top:${off.y}px;` : 'top:8px;left:50%;transform:translateX(-50%);';
    box.style.cssText = `position:fixed;z-index:2147483647;${pos}background:#111418f5;color:#e6e6e6;border:2px solid ${co};border-radius:10px;padding:10px 14px;font:13px/1.5 system-ui,sans-serif;box-shadow:0 6px 24px #000a;box-sizing:border-box;width:min(560px,calc(100vw - 16px))`;
    const B = 'background:#2a2f38;color:#ddd;border:1px solid #444;border-radius:8px;padding:6px 10px;font-size:13px;cursor:pointer';
    box.innerHTML = `<div data-a="mv" style="display:flex;flex-wrap:wrap;gap:2px 10px;align-items:center;cursor:move;touch-action:none"><b style="color:${o.col};font-size:16px;white-space:nowrap">${esc(o.title)}</b><span style="color:#ffd666;font-weight:700">${esc(o.sub || '')}</span>${o.at ? `<span style="color:#9aa;white-space:nowrap">${hms(o.at)}</span>` : ''}<span style="flex:1"></span><button data-a="re" style="${B};white-space:nowrap">다시 채우기</button><button data-a="x" style="background:none;color:#aaa;border:0;font-size:20px;padding:4px 8px;cursor:pointer">✕</button></div>
      <div style="font-size:16px;font-weight:700;color:${co};margin:4px 0">${ic} ${esc(tx)}</div>
      ${o.items.filter(x => x.s !== 'ok').map(x => `<div style="color:${CO[x.s]}">${IC[x.s]} ${esc(line(x))}</div>`).join('')}
      <div style="color:#b9c0ca">${o.items.filter(x => x.s === 'ok').map(x => `<span style="display:inline-block;margin-right:10px"><span style="color:#26a69a">✓</span> ${esc(x.k)}${x.got != null && x.got !== '' ? ' <b>' + esc(x.got) + '</b>' : ''}</span>`).join('')}</div>
      <div style="color:#9aa;margin-top:2px">${o.foot}</div>`;
    box.querySelector('[data-a=x]').onclick = () => { hide(); o.onClose && o.onClose() };
    box.querySelector('[data-a=re]').onclick = () => o.onRe && o.onRe();
    box.querySelector('[data-a=mv]').onpointerdown = e => { if (e.target.closest('button')) return; e.preventDefault(); const r = box.getBoundingClientRect(), dx = e.clientX - r.left, dy = e.clientY - r.top;
      const mv = m => { off = { x: Math.max(0, Math.min(innerWidth - r.width, m.clientX - dx)), y: Math.max(0, m.clientY - dy) }; box.style.transform = 'none'; box.style.left = off.x + 'px'; box.style.top = off.y + 'px' };
      const up = () => { removeEventListener('pointermove', mv, true); removeEventListener('pointerup', up, true) }; addEventListener('pointermove', mv, true); addEventListener('pointerup', up, true) };
  }
  function hide() { if (box) { box.remove(); box = null } }
  function report(r) {
    r = { ...r, st: r.stage === 'placing' ? 'wait' : r.stage === 'old' ? 'unk' : worst(r.items) };
    window.__qcLast = r;   // 마지막 검증 결과 (시험용)
  }
  window.__qcV = { esc, numOf, same, worst, show, hide, report, cut, mine: e => !!(box && box.contains(e)) };
})();
// OKX 화면 쪽: 링크에 담긴 값을 트리거 주문창에 채움. (PC 확장 1.5의 okx.js를 폰 화면에 맞게 고친 것 — 2027-01-01에 OKX 폰 화면을 직접 보고 맞춤)
// 하는 일: 개시(Open) 탭 · 주문 종류 '트리거' · TP/SL 체크 · 트리거 가격·수량·익절·손절 칸 채우기.
// (1.5) 낡은 ✅ 막기(감시가 멈추면 회색으로, 다른 탭에 새로 채우면 이 탭 안내판은 '옛 값'), 손절·익절 입력 방식이 '가격'인지 확인, 레이더가 물으면 감시 중인지 답함
// (1.4) 채운 뒤 화면을 다시 읽어 계산기 값과 비교(안내판이 떠 있는 동안 계속), 형이 주문한 뒤에는 미체결 주문 목록에서 손절까지 붙었는지 확인
// 하지 않는 일: 매수/매도(롱/숏) 주문 버튼 누르기, 안내 창 닫기, 로그인·계정 건드리기
(function () {
  if (location.hostname !== 'www.okx.com') return;
  if (window.__qcFillLoaded === '1.5') return; window.__qcFillLoaded = '1.5';
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const vis = e => !!(e && e.offsetParent);
  const $1 = s => [...document.querySelectorAll(s)].find(vis);
  function setV(el, v) {
    el.focus();
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, String(v));
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
    el.blur(); el.dispatchEvent(new Event('blur', { bubbles: true }));
  }
  const tabs = () => [...document.querySelectorAll('[role=tab]')].filter(vis);
  // 폰 화면: 주문 종류가 드롭다운이 아니라 단추(누르면 아래에서 목록이 올라옴)
  const TRG = /^(trigger|트리거|计划委托|計劃委託)$/i;
  const typeBtn = () => { const s = $1('button > [class*=triggerLabel]'); return s && s.parentElement };
  // 글자가 처음 나오는 데까지 올라가서 읽은 이름표
  function near(el, n) { let e = el; for (let k = 0; k < (n || 6) && e; k++) { e = e.parentElement; const t = ((e && e.innerText) || '').trim(); if (t) return t } return '' }
  const NOTRG = '주문 종류를 트리거로 못 바꿨어요 — 직접 골라 주세요';
  // 펼친 화면·PC: 'TP/SL ▾' 탭 안의 목록. 화면이 다시 그려지면 단추가 새로 생기므로 쓸 때마다 다시 찾음
  const advTab = () => tabs().find(t => t.querySelector('[role=combobox]')), advBox = () => { const a = advTab(); return a && a.querySelector('[role=combobox]') };
  // 지금 주문 종류가 정말 Trigger인지. TP/SL 주문에도 triggerPrice 칸이 똑같이 있어서 칸만 보고 판단하면 안 됨
  function isTrig() {
    const a = advTab(); if (a) return a.getAttribute('aria-selected') === 'true' && (/-trigger$/.test(advBox().getAttribute('aria-activedescendant') || '') || TRG.test(a.innerText.trim()));
    const b = typeBtn(); return !!b && TRG.test(b.innerText.trim());
  }
  let diag = '';
  const trgItem = () => document.querySelector('[role=option][id$="-trigger"]') || [...document.querySelectorAll('[role=option],[role=menuitem],[role=dialog] button,[class*=popup] li')].filter(vis).find(e => TRG.test((e.innerText || '').trim()));
  const key = (c, k, n) => { c.focus(); c.dispatchEvent(new KeyboardEvent('keydown', { key: k, code: k, keyCode: n, which: n, bubbles: true, cancelable: true })) };
  function fire(el, types) {
    const r = el.getBoundingClientRect(), o = { bubbles: true, cancelable: true, composed: true, clientX: r.x + r.width / 2, clientY: r.y + r.height / 2, button: 0 };
    for (const n of types) el.dispatchEvent(n.startsWith('pointer') ? new PointerEvent(n, { ...o, pointerId: 1, pointerType: /over|enter|move/.test(n) ? 'mouse' : 'touch', isPrimary: true }) : new MouseEvent(n, o));
  }
  // 목록 여는 방법 여러 가지 — 기기·브라우저마다 받는 것이 달라서 차례로 해 봄 (주문 종류 목록만 건드림)
  const OPEN = [['Enter', c => key(c, 'Enter', 13)], ['아래', c => key(c, 'ArrowDown', 40)], ['올림', c => fire(c, ['pointerover', 'pointerenter', 'mouseover', 'mouseenter', 'pointermove', 'mousemove'])],
    ['누름', c => fire(c, ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click'])], ['글자', c => c.firstElementChild && c.firstElementChild.click()]];
  async function toTrigger(stale) {
    const t0 = Date.now(), log = [];
    for (let n = 0; Date.now() - t0 < 9000 && !stale(); n++) {
      if (isTrig()) return true;
      const c = advBox(), b = !c && typeBtn(); if (!c && !b) { await sleep(300); continue }
      let it = trgItem(), how = '';
      if (!it) { if (c) { const o = OPEN[n % OPEN.length]; how = o[0]; o[1](c) } else { how = '단추'; b.click() }
        for (let k = 0; k < 12 && !it; k++) { await sleep(100); it = trgItem() } log.push(how + (it ? '○' : '×')) }
      if (it) { it.click(); for (let k = 0; k < 20; k++) { await sleep(100); if (isTrig()) { await sleep(300); diag = log.join(' '); return true } } log.push('고름×') }
    }
    diag = log.join(' ') + ` · 터치 ${navigator.maxTouchPoints} · 폭 ${innerWidth}`; return isTrig();
  }
  async function prepare(needTpSl, stale) {
    const notes = [];
    // 개시(Open) 탭 — 녹색 탭
    const open = tabs().find(t => /pane-green/.test(t.className)) || tabs().find(t => /-open$/.test(t.id));
    if (open && open.getAttribute('aria-selected') !== 'true') { open.click(); await sleep(400) }
    if (stale()) return notes;
    if (!isTrig() && !await toTrigger(stale) && !stale()) notes.push(NOTRG);
    if (stale()) return notes;
    // TP/SL 체크
    if (needTpSl && !$1('input[aria-label="Stop loss"]')) {
      const c = [...document.querySelectorAll('[class*=stopSelector] input[type=checkbox],[class*=stopLabel] input[type=checkbox]')].find(x => vis(x.closest('[class*=stop]')))
        || [...document.querySelectorAll('input[type=checkbox]')].find(x => { const t = near(x); return t.length < 20 && /^(TP ?\/ ?SL|익절 ?\/ ?손절)/i.test(t) });
      if (c && !c.checked) { c.click(); await sleep(500) }
    }
    return notes;
  }
  async function fillNow(p, stale) {
    const want = '/trade-swap/' + p.inst.toLowerCase();
    for (let k = 0; k < 160 && !(location.pathname.includes(want) && $1('input[name=size]')); k++) await sleep(250);   // 폰은 느릴 수 있어서 40초까지 기다림
    if (!location.pathname.includes(want)) return { ok: false, msgs: ['OKX 화면이 ' + p.inst + '가 아니에요'] };
    if (!$1('input[name=size]')) return { ok: false, msgs: ['주문창을 못 찾았어요 — 주문창이 보이게 해 주세요'] };
    let msgs = await prepare(true, stale);
    if (stale()) return { stale: true };
    if (!isTrig()) {
      V.show({ col: p.long ? '#26a69a' : '#ef5350', title: (p.long ? '롱' : '숏') + ' · ' + base(p), sub: '', at: fillAt, stage: 'old', note: 'Trigger를 한 번만 골라 주세요 — 고르면 나머지는 바로 채워요', items: [], foot: '주문 종류 TP/SL ▾ → Trigger<br>' + V.esc(diag), onRe: () => run(p), onClose: () => { seq++; stop() } });
      for (let k = 0; k < 400 && !isTrig(); k++) { await sleep(300); if (stale()) return { stale: true } }
      if (!isTrig()) return { ok: false, msgs: [NOTRG] };
      await sleep(400); msgs = await prepare(true, stale); if (stale()) return { stale: true };
    }
    const tr = $1('input[aria-label=triggerPrice]'), sz = $1('input[name=size]');
    if (!tr) return { ok: false, msgs: msgs.concat('트리거 가격 칸이 없어요 — 주문 종류를 트리거로 골라 주세요') };
    const u = unitOf(sz, p); let amt = '';
    if (u.t === 'usdt') amt = p.notional.toFixed(2); else if (u.t === 'ct') amt = String(p.ct); else if (u.t === 'coin') amt = String(+p.qty.toFixed(8));
    const f = v => Number(v).toFixed(p.dec);
    setV(tr, f(p.entry)); setV(sz, amt);   // 단위를 못 읽었으면(amt '') 수량은 비워 둠 — 계약과 코인을 바꿔 넣으면 크게 틀어짐
    const slI = $1('input[aria-label="Stop loss"]'), tpI = $1('input[aria-label="Take profit"]');
    if (slI) setV(slI, f(p.stop)); else msgs.push('손절 칸이 없어요 — TP/SL을 체크하고 간단(Advanced 아님) 모드로 해 주세요');
    if (p.tp != null) { if (tpI) setV(tpI, f(p.tp)); else msgs.push('익절 칸이 없어요') }
    else if (tpI && tpI.value) setV(tpI, '');
    // (폰) 페이지가 막 열릴 때 넣으면 OKX가 주문창을 다시 그리면서 칸을 비우는 일이 있음(2027-01-01 SOXL 시험에서 손절이 비워짐)
    // → 모든 칸이 1.5초 동안 그대로 있을 때까지 다시 읽고, 비워진 칸은 다시 넣음. 최대 12초. 형이 직접 만지면(진짜 입력) 바로 멈춤
    const F_ = [['input[aria-label=triggerPrice]', f(p.entry)], ['input[name=size]', amt], ['input[aria-label="Stop loss"]', f(p.stop)], ['input[aria-label="Take profit"]', p.tp != null ? f(p.tp) : '']].filter(x => x[0] !== 'input[name=size]' || amt);
    let calm = 0, hand = false; const onHand = e => { if (e.isTrusted && !V.mine(e.target)) hand = true }; document.addEventListener('beforeinput', onHand, true);
    for (let k = 0; k < 40 && calm < 5 && !hand; k++) {
      await sleep(300); if (stale()) { document.removeEventListener('beforeinput', onHand, true); return { stale: true } }
      if (!isTrig() || !$1('input[aria-label=triggerPrice]') || !$1('input[aria-label="Stop loss"]')) { calm = 0; await prepare(true, stale); continue }
      let ok = true; for (const [s, v] of F_) { const el = $1(s); if (!el) { if (v) ok = false; continue } if (v ? !V.same(V.numOf(el.value), Number(v)) : el.value.trim()) { ok = false; setV(el, v) } }
      calm = ok ? calm + 1 : 0;
    }
    document.removeEventListener('beforeinput', onHand, true);
    return { ok: true, msgs };
  }
  /* ---------- (1.4) 검증: 화면을 처음부터 다시 읽어 계산기 값과 비교 ---------- */
  const V = window.__qcV, { numOf, same } = V, base = p => p.inst.split('-')[0];
  // 수량 단위: 수량 칸 바로 앞의 단위 고르기 글자 — 'Amount (BTC)' / 'Amount (Contracts)' / 'Amount (USDT)'. 항목 id는 고른 단위에 따라 순서가 바뀌어서 못 씀(12/27 확인)
  function unitOf(sz, p) {
    let root = sz; while (root && !root.querySelector('[role=combobox]')) root = root.parentElement;
    const all = root ? [...root.querySelectorAll('[role=combobox],input')] : [], i = all.indexOf(sz);
    const cb = all.slice(0, i).reverse().find(e => e.getAttribute('role') === 'combobox'), t = ((cb && cb.innerText) || '').trim(), inn = (t.match(/[(（]([^()（）]+)[)）]/) || [, t])[1].trim();   // 폰 화면은 괄호 뒤에 숨은 글자가 더 있음
    if (/usdt/i.test(inn)) return { t: 'usdt', n: 'USDT' };
    if (/contract|cont\b|계약|张|張/i.test(inn)) return { t: 'ct', n: '계약' };
    if (inn && [p.ccy, base(p)].some(c => c && inn.toUpperCase() === String(c).toUpperCase())) return { t: 'coin', n: inn };
    if (/^[A-Z0-9]{3,}$/.test(inn) && base(p).startsWith(inn)) return { t: 'coin', n: inn };   // (폰) OKX가 ANTHROPIC을 ANT로 줄여 보여 줌
    return { t: '', n: inn };
  }
  const ctVal = p => p.ctVal > 0 ? p.ctVal : p.qty / p.ct;
  const F = (p, v) => Number(v).toLocaleString('en-US', { minimumFractionDigits: p.dec, maximumFractionDigits: p.dec });
  const trim = v => String(+Number(v).toFixed(8));
  // 손절·익절 칸 아래 OKX 설명 글의 예상 손익(마지막 'nn USDT') — 단위를 잘못 읽었는지 OKX 계산과 맞춰 봄
  function okxPnl(el) { let e = el; for (let k = 0; k < 8 && e; k++) { e = e.parentElement; const m = [...((e && e.innerText) || '').replace(/,/g, '').matchAll(/([-+−]\d+(?:\.\d+)?)\s*USDT/g)]; if (m.length) return m.length === 1 ? parseFloat(m[0][1].replace('−', '-')) : NaN } return NaN }
  function price(I, k, el, want, p, none) {
    if (!el) { I.push({ k, s: 'bad', note: k + ' 칸이 없어요 — ' + (k === '진입' ? '주문 종류를 트리거로' : 'TP/SL을 체크하고 Advanced가 아닌 기본 모드로') + ' 해 주세요' }); return NaN }
    const g = numOf(el.value);
    if (want == null) { I.push(el.value.trim() ? { k, s: 'bad', got: el.value, want: none } : { k, s: 'ok', got: '없음' }); return g }
    I.push({ k, s: same(g, want) ? 'ok' : 'bad', got: el.value.trim(), want: F(p, want) }); return g;
  }
  function check(p) {
    const I = [], here = (location.pathname.match(/\/trade-swap\/([^/?#]+)/) || [])[1] || '';
    if (here !== p.inst.toLowerCase()) { I.push({ k: '종목', s: 'bad', got: here.replace(/-swap$/, '').toUpperCase() || '다른 화면', want: p.inst.replace(/-SWAP$/, '') }); return I }
    I.push({ k: '종목', s: 'ok', got: base(p) });
    const sz = $1('input[name=size]'); if (!sz) { I.push({ k: '주문창', s: 'unk', note: '주문창을 못 찾았어요 — 주문창이 보이게 해 주세요' }); return I }
    const tr = $1('input[aria-label=triggerPrice]'), slI = $1('input[aria-label="Stop loss"]'), tpI = $1('input[aria-label="Take profit"]'), lim = $1('input[aria-label=triggerLimitPrice]');
    const close = tabs().find(t => /-close$/.test(t.id));
    if ([...document.querySelectorAll('a,button')].filter(vis).some(b => !V.mine(b) && /^(log ?in ?\/ ?sign ?up|로그인 ?\/ ?(회원)?가입)/i.test((b.innerText || '').trim()))) I.push({ k: '로그인', s: 'bad', note: 'OKX에 로그인이 안 돼 있어요 — 로그인한 뒤 다시 채우기' });
    if (close && close.getAttribute('aria-selected') === 'true') I.push({ k: '개시', s: 'bad', note: '닫기(Close) 탭이에요 — 개시(Open)로 바꿔 주세요' });
    I.push(isTrig() ? { k: '주문 종류', s: 'ok', got: 'Trigger' } : { k: '주문 종류', s: 'bad', note: '주문 종류가 Trigger가 아니에요 — Trigger로 바꾼 뒤 다시 채우기' });
    const en = price(I, '진입', tr, p.entry, p), sl = price(I, '손절', slI, p.stop, p);
    if (tpI || p.tp != null) price(I, '목표', tpI, p.tp, p, '익절 없음');
    if (tr) I.push(lim && lim.value.trim() ? { k: '주문 가격', s: 'bad', note: '주문 가격 칸에 ' + lim.value + '이(가) 있어요 — 시장가가 아니라 지정가로 걸려요' } : { k: '시장가', s: 'ok' });
    const ro = [...document.querySelectorAll('input[type=checkbox]')].find(c => { if (!c.checked) return false; let e = c; for (let k = 0; k < 6 && e; k++) { e = e.parentElement; const t = ((e && e.innerText) || '').trim(); if (t) return t.length < 40 && /reduce[- ]?only|감소 전용|只减仓/i.test(t) } return false });   // 진짜 화면은 체크박스 바로 위에 글자가 없어서 글자가 나올 때까지 올라감
    if (ro) I.push({ k: 'Reduce-only', s: 'bad', note: 'Reduce-only가 켜져 있어요 — 새로 들어가는 주문이 안 돼요' });
    // (1.5) 손절·익절 칸이 '가격'으로 받는 방식인지: OKX는 'SL price (USDT)' 단추로 가격·손익·비율을 고름. 가격이 아니면 넣은 숫자가 다른 뜻이 됨
    for (const [nm, re] of [['손절', /^(SL|Stop[- ]?loss|손절)\s/i], ['익절', /^(TP|Take[- ]?profit|익절)\s/i]]) {
      if (nm === '익절' && p.tp == null) continue;
      const b = [...document.querySelectorAll('button')].filter(vis).map(x => (x.innerText || '').replace(/\s+/g, ' ').trim()).find(t => t.length < 30 && re.test(t));
      if (b && !/price|가격|价格|價格/i.test(b)) I.push({ k: nm + ' 방식', s: 'bad', note: `${nm} 칸이 가격 방식이 아니에요 (${b}) — OKX에서 'price'로 바꾼 뒤 다시 채우기` });
    }
    if (tr) {   // 트리거 기준(Last / Mark / Index) — 폰은 트리거 가격 칸 앞에, PC는 뒤에 있음
      const t = [...document.querySelectorAll('[role=combobox]')].filter(vis).map(e => (e.innerText || '').trim()).find(x => /^(last|mark|index|최근|표시|지수)( price| ?가격)?$/i.test(x)) || '';
      if (t && !/^(last|최근)/i.test(t)) I.push({ k: '트리거 기준', s: 'warn', note: `트리거 기준이 Last가 아니에요 (${t}) — 차트 가격과 다르게 걸릴 수 있어요` });
    }
    // 수량은 단위를 코인으로 바꿔서 비교
    const u = unitOf(sz, p), g = numOf(sz.value), q = u.t === 'coin' ? g : u.t === 'ct' ? g * ctVal(p) : u.t === 'usdt' ? g / p.entry : NaN;
    if (!u.t) I.push({ k: '수량', s: 'bad', note: '수량 단위를 못 읽었어요' + (u.n ? ' (' + u.n + ')' : '') + ' — 수량은 직접 넣어 주세요 (계산기 ' + trim(p.qty) + ' ' + (p.ccy || '') + ')' });
    else {
      const ok = u.t === 'usdt' ? Math.abs(q - p.qty) <= p.qty * 0.01 : Math.abs(q - p.qty) <= p.qty * 1e-6, want = u.t === 'ct' ? p.ct + ' 계약' : u.t === 'usdt' ? p.notional.toFixed(2) + ' USDT' : trim(p.qty) + ' ' + u.n;
      I.push({ k: '수량', s: ok ? 'ok' : 'bad', got: sz.value.trim() ? sz.value.trim() + ' ' + u.n : '', want });
      if (u.t === 'usdt') I.push({ k: 'USDT 단위', s: 'warn', note: '수량 단위가 USDT예요 — 증거금 기준이면 수량이 레버리지만큼 커져요' });
      // 손절 때 금액: 화면에 있는 값으로 다시 계산
      if (q > 0 && isFinite(en) && isFinite(sl) && p.risk > 0) {
        const loss = q * (Math.abs(en - sl) + (p.feePer > 0 ? p.feePer : 0));
        I.push(loss <= p.risk * 1.02 ? { k: '손절 때', s: 'ok', got: loss.toFixed(1) + ' USDT' } : { k: '손절 때', s: 'bad', note: `손절되면 ${loss.toFixed(1)} USDT — 정한 ${p.risk}보다 커요` });
        const px = Math.abs(okxPnl(slI)), my = q * Math.abs(en - sl);
        if (isFinite(px) && my > 1 && Math.abs(px - my) > Math.max(0.5, my * 0.05)) I.push({ k: 'OKX 계산', s: 'bad', note: `OKX가 계산한 손절 금액 ${px.toFixed(1)}과 달라요 (계산기 ${my.toFixed(1)}) — 수량 단위를 확인하세요` });
      }
    }
    // 지금 가격: OKX 탭 제목 맨 앞이 현재가 ('49,323.7 BTC USDT Perpetual Swap | OKX')
    const last = /^[\d,.]+\s/.test(document.title) && document.title.toUpperCase().includes(base(p)) ? numOf(document.title) : NaN;
    if (last > 0 && Math.abs(last / p.entry - 1) < 0.3) {
      if (p.long ? last <= p.stop : last >= p.stop) I.push({ k: '지금 가격', s: 'warn', note: `지금 가격 ${F(p, last)}이 손절선 바깥이에요 — 미리 걸어두는 자리가 아니면 이미 깨진 자리예요` });   // (폰) 위쪽 돌파 자리에 미리 거는 경우가 있어서 주의만
      else if (p.long ? last >= p.entry : last <= p.entry) I.push({ k: '지금 가격', s: 'warn', note: `지금 가격 ${F(p, last)}이 이미 진입가를 지났어요 — 이대로 걸면 가격이 진입가로 되돌아올 때 체결돼요` });
    }
    return I;
  }
  /* ---------- (1.4) 주문 뒤 확인: 미체결 주문 (n) 개수가 늘면 '트리거' 목록에서 방금 넣은 줄을 찾아 비교 ---------- */
  const ooBtn = () => $1('button[data-component-tab-title=open_order]') || $1('[role=tab][id$="-open_order"]');
  const wide = () => !!$1('button[data-component-tab-title=open_order]');
  const ooCnt = () => { const m = ((ooBtn() || {}).innerText || '').match(/\((\d+)\)/); return m ? +m[1] : NaN };
  function ooPanel() { const b = ooBtn(), ts = b && b.closest('.flexlayout__tabset'); if (!ts) return null; const r = ts.getBoundingClientRect();
    return [...document.querySelectorAll('.flexlayout__tab')].filter(vis).find(x => { const q = x.getBoundingClientRect(); return Math.abs(q.left - r.left) < 8 && q.top >= r.top - 4 && q.bottom <= r.bottom + 8 && q.height > 10 }) || null }
  // 폰 화면: 목록이 표가 아님 → 종목·진입가가 같이 적힌 가장 작은 덩어리를 찾아 손절·익절 글자가 있는지 봄
  async function findCard(p) {
    const b = ooBtn(); if (b) b.click();
    const inc = (t, n) => n != null && t.replace(/,/g, '').includes(Number(n).toFixed(p.dec));
    for (let k = 0; k < 24; k++) {
      await sleep(300);
      const c = [...document.querySelectorAll('div,li,section')].filter(e => vis(e) && !V.mine(e) && e.innerText && e.innerText.length < 900 && e.innerText.length > 30)
        .filter(e => { const t = e.innerText; return inc(t, p.entry) && (t.toUpperCase().includes(base(p)) || t.toUpperCase().includes(base(p).slice(0, 3) + 'USDT')) && /trigger|트리거|amount|수량/i.test(t) && !e.querySelector('input[name=size]') }).sort((x, y) => x.innerText.length - y.innerText.length)[0];
      if (c) return c.innerText;
    }
    return null;
  }
  function cardItems(p, t) {
    if (!t) return rowItems(p, null);
    const has = n => t.replace(/,/g, '').includes(Number(n).toFixed(p.dec)), I = [{ k: '주문 걸림', s: 'ok' }, { k: '진입', s: 'ok', got: F(p, p.entry) }];
    I.push(has(p.stop) ? { k: '손절', s: 'ok', got: F(p, p.stop) } : { k: '손절', s: 'unk', note: '걸린 주문에서 손절가를 못 읽었어요 — Open orders에서 손절이 붙었는지 꼭 확인하세요' });
    if (p.tp != null) I.push(has(p.tp) ? { k: '목표', s: 'ok', got: F(p, p.tp) } : { k: '목표', s: 'unk', note: '걸린 주문에서 익절가를 못 읽었어요 — 직접 확인' });
    return I;
  }
  async function findRow(p) {
    let P = null, tab = null; const b = ooBtn(); if (b) { b.click(); await sleep(300) }
    for (let k = 0; k < 24; k++) {
      P = ooPanel(); tab = P && [...P.querySelectorAll('[role=tab]')].find(t => /-trigger$/.test(t.id));
      if (tab && tab.getAttribute('aria-selected') !== 'true') { tab.click(); await sleep(300); continue }
      const th = P ? [...P.querySelectorAll('th')].map(x => x.innerText.replace(/\s+/g, ' ').trim()) : [], at = re => th.findIndex(x => re.test(x));
      const c = { side: at(/^(side|방향|매수)/i), amt: at(/^(amount|수량)/i), tr: at(/trigger price|트리거 ?가격/i), ts: at(/TP ?\| ?SL|익절/i) };
      if (tab && c.tr >= 0) for (const r of P.querySelectorAll('tr.okui-table-row')) { const d = [...r.querySelectorAll('td')].map(x => x.innerText.trim()); if ((d[0] || '').toUpperCase().includes(base(p)) && same(numOf(d[c.tr]), p.entry)) return { d, c } }
      await sleep(250);
    }
    return null;
  }
  function rowItems(p, w) {
    if (!w) return [{ k: '주문', s: 'unk', note: '주문은 들어갔는데 목록에서 그 줄을 못 찾았어요 — 바로 체결됐을 수 있으니 포지션과 손절을 직접 확인하세요' }];
    const { d, c } = w, I = [{ k: '주문 걸림', s: 'ok' }], g = i => i >= 0 ? d[i] || '' : '';
    const sd = g(c.side), long = /buy|long|매수|롱/i.test(sd) ? true : /sell|short|매도|숏/i.test(sd) ? false : null;
    I.push(long == null ? { k: '방향', s: 'unk', note: '방향을 못 읽었어요 — 직접 확인' } : long === p.long ? { k: '방향', s: 'ok', got: long ? '롱' : '숏' } : { k: '방향', s: 'bad', note: `방향이 반대예요 — ${long ? '롱' : '숏'}으로 걸렸어요 (계산기 ${p.long ? '롱' : '숏'})` });
    I.push({ k: '진입', s: 'ok', got: F(p, p.entry) });
    const a = g(c.amt), an = numOf(a), q = /usdt/i.test(a) ? an / p.entry : /cont|계약/i.test(a) ? an * ctVal(p) : new RegExp('\\b' + base(p) + '\\b', 'i').test(a) ? an : NaN;
    I.push(!isFinite(q) ? { k: '수량', s: 'unk', note: '걸린 수량을 못 읽었어요 — 직접 확인' } : { k: '수량', s: Math.abs(q - p.qty) <= p.qty * (/usdt/i.test(a) ? 0.01 : 1e-6) ? 'ok' : 'bad', got: a.replace(/\s+/g, ' '), want: trim(p.qty) + ' ' + (p.ccy || '') });
    // TP | SL 칸: '44,636.8⏎45,447.1' (익절 먼저), 둘 다 없으면 '--'
    const t = g(c.ts), part = t.split(/[\n|/]+/).map(x => x.trim()).filter(Boolean), nums = part.map(numOf);
    if (/^-*$/.test(t.replace(/[\s|/—–]/g, ''))) I.push({ k: '손절', s: c.ts < 0 ? 'unk' : 'bad', note: c.ts < 0 ? '손절 칸을 못 찾았어요 — 직접 확인' : '손절이 안 붙은 주문이에요! — 취소하고 다시 넣거나 손절을 바로 거세요' });
    else if (nums.some(n => same(n, p.stop))) {
      I.push({ k: '손절', s: 'ok', got: F(p, p.stop) });
      if (p.tp != null) I.push(nums.some(n => same(n, p.tp)) ? { k: '목표', s: 'ok', got: F(p, p.tp) } : { k: '목표', s: 'bad', got: part.length > 1 ? part[0] : '', want: F(p, p.tp) });
    } else if (part.length > 1 && isFinite(nums[1])) I.push({ k: '손절', s: 'bad', got: part[1], want: F(p, p.stop) });
    else if (part.length > 1 && /^-+$/.test(part[1])) I.push({ k: '손절', s: 'bad', note: '손절이 안 붙은 주문이에요! — 취소하고 다시 넣거나 손절을 바로 거세요' });
    else I.push({ k: '손절', s: 'unk', note: '걸린 손절을 못 읽었어요 (' + t.replace(/\s+/g, ' ').slice(0, 30) + ') — 직접 확인' });
    return I;
  }
  /* ---------- 흐름: 채우기 → 검증(계속 지켜봄) → 형이 주문 → 걸렸는지 확인 ---------- */
  let lastP = null, seq = 0, timer = 0, W = null, fillAt = 0;   // seq: 새 값이 오면 하던 채우기는 그만둠
  const sideBtn = p => { const b = [...document.querySelectorAll('button')].filter(vis).find(x => !V.mine(x) && btnSide(x) === p.long); return b ? b.innerText.replace(/\s+/g, ' ').trim() : p.long ? '매수/롱' : '매도/숏' };
  function btnSide(b) { const t = (b.innerText || '').trim(); return t.length > 40 ? null : /crypto|암호화폐|코인/i.test(t) ? null : /^(buy|open long|매수|롱)/i.test(t) ? true : /^(sell|open short|매도|숏)/i.test(t) ? false : null }
  function paint(stage, I, rst) {   // rst: 레이더에 알릴 단계가 화면과 다를 때(채우기 실패 = 'fail')
    const p = lastP, col = p.long ? '#26a69a' : '#ef5350', sig = stage + JSON.stringify(I); if (W && W.sig === sig) return; if (W) W.sig = sig;
    V.show({ col, title: (p.long ? '롱' : '숏') + ' · ' + base(p), sub: '', at: fillAt, stage, items: I,
      foot: stage === 'placed' ? (V.worst(I) === 'ok' ? '확인 끝 — 이 창은 닫아도 돼요' : 'OKX 주문·포지션 칸에서 직접 확인하세요') : `누를 버튼: <b style="color:${col}">${V.esc(sideBtn(p))}</b> · 직접 누르세요`, onRe: () => run(p), onClose: stop });
    V.report({ site: 'okx', fid: p.fid || 0, inst: p.inst, stage: rst || stage, items: I });
  }
  // (1.5) 감시가 멈추면 ✅를 남기지 않음: 안내판을 회색 '검증 멈춤'으로 바꾸고 레이더에도 알림
  function end(note, quiet) {
    const p = lastP; clearInterval(timer); timer = 0; W = null; if (!p) return;
    V.show({ col: '#8a93a0', title: (p.long ? '롱' : '숏') + ' · ' + base(p), sub: '', at: fillAt, stage: 'old', note, items: [], foot: '이 화면의 값은 지금 확인되지 않은 값이에요', onRe: () => run(p), onClose: () => {} });
    if (!quiet) V.report({ site: 'okx', fid: p.fid || 0, inst: p.inst, stage: 'old', items: [{ k: '검증', s: 'unk', note }] });
  }
  function stop() {   // 안내판을 ✕로 닫음: 주문 확인까지 끝난 뒤가 아니면 레이더의 ✅도 내림
    const live = W && W.stage !== 'placed' && lastP; clearInterval(timer); timer = 0; W = null;
    if (live) V.report({ site: 'okx', fid: lastP.fid || 0, inst: lastP.inst, stage: 'old', items: [{ k: '검증', s: 'unk', note: 'OKX 안내판을 닫아서 검증이 멈췄어요 — 다시 채우기를 누르면 다시 봐요' }] });
  }
  function watch() {
    clearInterval(timer); W = { sig: '', n: ooCnt(), stage: 'form', t0: Date.now(), extra: [], cand: '', wait: 0 }; const my = seq;
    const tick = async () => {
      if (my !== seq || !W || W.stage === 'placed') return;
      if (V.cut()) { end('확장 프로그램을 새로 고쳐서 검증이 멈췄어요 — 이 탭을 새로 고친 뒤 다시 채우세요', true); return }
      const n = ooCnt();
      if (isFinite(n) && isFinite(W.n) && n > W.n) {   // 주문이 하나 늘었음 → 그 줄을 읽음
        W.stage = 'placed'; clearInterval(timer); const w0 = W; paint('placing', []); const big = wide(), r = big ? await findRow(lastP) : await findCard(lastP); if (my !== seq || W !== w0) return; paint('placed', big ? rowItems(lastP, r) : cardItems(lastP, r)); return }
      if (isFinite(n)) W.n = n;
      if (W.stage === 'placing' && !isFinite(n)) { W.stage = 'placed'; clearInterval(timer); paint('placed', [{ k: '주문', s: 'unk', note: '미체결 주문(Open orders) 칸이 화면에 없어서 확인을 못 했어요 — 직접 확인하세요' }]); return }
      if (W.stage === 'placing') { if (Date.now() - W.wait < 30000) return; W.stage = 'form'; W.extra = [{ k: '주문', s: 'warn', note: '주문 버튼을 눌렀는데 30초 동안 미체결 주문이 안 늘었어요 — 안 걸렸거나 바로 체결됐을 수 있어요' }] }
      const I = check(lastP).concat(W.extra), s = JSON.stringify(I);
      if (s !== W.cand && W.sig) { W.cand = s; return } W.cand = s;   // 글자를 치는 중에 깜빡이지 않게 두 번 연속 같을 때만 바꿈
      paint('form', I);
      if (Date.now() - W.t0 > 20 * 60000) end('20분이 지나 검증을 멈췄어요 — 값을 다시 확인하려면 다시 채우기를 누르세요');
    };
    tick(); timer = setInterval(() => { tick().catch(() => {}) }, 500);
  }
  document.addEventListener('click', e => {   // 형이 주문 버튼을 눌렀는지 보기만 함 (막지 않음)
    if (!e.isTrusted || !W || !lastP || W.stage !== 'form') return; const b = e.target.closest && e.target.closest('button'); if (!b || V.mine(b)) return; const s = btnSide(b); if (s == null) return;
    W.stage = 'placing'; W.wait = Date.now(); W.extra = [];
    paint('placing', s === lastP.long ? [] : [{ k: '방향', s: 'bad', note: `계산기는 ${lastP.long ? '롱' : '숏'}인데 반대 버튼을 눌렀어요 — 걸렸으면 바로 취소하세요` }]);
  }, true);
  async function run(p) {
    if (!p) return; lastP = p; clearInterval(timer); W = null; const my = ++seq, stale = () => my !== seq; let r;
    fillAt = Date.now();
    try { r = await fillNow(p, stale) } catch (e) { r = { ok: false, msgs: ['채우기 오류: ' + e.message] } }
    if (r.stale || stale()) return;
    if (!r.ok) { W = { sig: '' }; paint('form', r.msgs.map(m => ({ k: '채우기', s: 'bad', note: m })), 'fail'); return }
    // 주문 버튼이 바로 보이게 내려 줌 (누르지는 않음)
    const sl = $1('input[aria-label="Stop loss"]'); if (sl) { try { sl.scrollIntoView({ block: 'center' }) } catch (e) {} }
    watch();
  }
  /* ---------- 링크 읽기: https://www.okx.com/trade-swap/btc-usdt-swap#qcf=... (fill.html이 만듦) ---------- */
  const MAX_RISK = 100, MAX_MIN = 15;   // 손절 때 100 USDT가 넘거나 만든 지 15분이 지난 링크는 안 채움
  function parse(s) {
    const a = decodeURIComponent(s).split(','); if (a.length !== 9) return { err: '링크가 잘렸어요 — 새 링크를 받으세요' };
    const [inst, side, e, st, tp, ct, cv, risk, at] = a, n = x => /^\d+(\.\d+)?$/.test(x) ? +x : NaN;
    const p = { inst, long: side === 'L', entry: n(e), stop: n(st), tp: tp === '' ? null : n(tp), ct: n(ct), ctVal: n(cv), risk: n(risk), at: n(at) * 1000, ccy: inst.split('-')[0], dec: (e.split('.')[1] || '').length, fid: Date.now() };
    if (!/^[A-Z0-9]+-USDT-SWAP$/.test(inst) || !/^[LS]$/.test(side) || ![p.entry, p.stop, p.ct, p.ctVal, p.risk, p.at].every(x => x > 0) || (p.tp != null && !(p.tp > 0))) return { err: '링크 값이 올바르지 않아요' };
    if (p.long ? p.stop >= p.entry : p.stop <= p.entry) return { err: '손절이 진입의 반대쪽에 있지 않아요' };
    if (p.tp != null && (p.long ? p.tp <= p.entry : p.tp >= p.entry)) return { err: '익절이 진입의 이익 쪽에 있지 않아요' };
    p.qty = +(p.ct * p.ctVal).toFixed(8); p.notional = p.qty * p.entry; p.feePer = (p.entry + p.stop) * 0.00035;
    const loss = p.qty * (Math.abs(p.entry - p.stop) + p.feePer);
    if (p.risk > MAX_RISK || loss > p.risk * 1.02) return { err: `손절되면 ${loss.toFixed(1)} USDT예요 — 정한 금액보다 커서 안 채웠어요` };
    const min = (Date.now() - p.at) / 6e4; if (min > MAX_MIN || min < -2) return { err: `${Math.round(Math.abs(min))}분 전에 만든 링크예요 — 자리가 바뀌었을 수 있으니 새 링크를 받으세요` };
    return { p };
  }
  const K = 'qcf', grab = () => { const m = location.hash.match(/[#&]qcf=([^&]+)/); if (m) { try { sessionStorage.setItem(K, m[1]) } catch (e) {} history.replaceState(history.state, '', location.pathname + location.search); return m[1] } return null };
  function go() {
    let s = grab(); if (!s) { try { s = sessionStorage.getItem(K) } catch (e) {} } if (!s) return;
    try { sessionStorage.removeItem(K) } catch (e) {}   // 한 번만 채움 — 새로 고쳐도 다시 안 채움
    const r = parse(s);
    if (r.err) { V.show({ col: '#8a93a0', title: '주문 채우기', stage: 'old', note: r.err, items: [], foot: '주문창은 건드리지 않았어요', onRe: () => {}, onClose: () => {} }); return }
    run(r.p);
  }
  grab();   // 화면이 주소를 바꾸기 전에 먼저 챙김
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
  addEventListener('hashchange', () => { if (/[#&]qcf=/.test(location.hash)) go() });
  window.__qcParse = parse;   // 시험용
})();
// Breakout(프랍) 터미널 쪽: 링크에 담긴 값을 Trigger 주문창에 채움. 계좌마다 자기 손절 금액으로 수량 계산 (PC 확장 1.5의 breakout.js를 폰용으로 고친 것)
// 하는 일: Trigger · 매수/매도 고르기 · 트리거 가격 · 수량 · TP/SL 체크 · 익절·손절 칸
// (1.5) 낡은 ✅ 막기: 감시가 멈추면 회색 '검증 멈춤', 이번 채우기에서 빠진 계좌의 안내판은 '옛 값', 레이더가 물으면 감시 중인지 답함
// (1.4) 채운 뒤 화면을 다시 읽어 계산기 값과 비교 — 안내판이 떠 있는 동안 계속. 주문이 걸렸는지는 아직 확인하지 않음
// 하지 않는 일: 'Trigger buy/sell' 주문 버튼 누르기, 계좌·설정 건드리기
(function () {
  if (location.hostname !== 'trade.breakoutprop.com') return;
  if (window.__qcPropLoaded === '1.5') return; window.__qcPropLoaded = '1.5';
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const vis = e => !!(e && e.offsetParent);
  const V = window.__qcV, { numOf, same } = V;
  const tabs = () => [...document.querySelectorAll('[role=tab]')].filter(vis);
  const tabT = t => tabs().find(x => x.innerText.trim() === t);
  const byLabel = t => { const L = [...document.querySelectorAll('label,span,div,p')].filter(e => vis(e) && e.children.length === 0 && e.textContent.trim() === t);
    for (const l of L) { let p = l; for (let k = 0; k < 5 && p; k++) { p = p.parentElement; const i = p && [...p.querySelectorAll('input[type=text]')].find(vis); if (i) return i } } return null };
  function setV(el, v) { el.focus(); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, String(v));
    el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); el.blur() }
  const acctId = () => (location.pathname.match(/\/app\/account\/([^/]+)\//) || [])[1] || '';
  const acctName = () => (document.querySelector('[aria-label="User settings"]') || {}).innerText?.trim() || '';
  const balance = () => { const b = [...document.querySelectorAll('button')].filter(vis).map(x => x.innerText.trim()).find(t => /^Portfolio/.test(t)); return b ? numOf(b.split('\n')[1]) : NaN };
  async function fillNow(p, stale) {
    const want = '/trade/' + p.slug;
    for (let k = 0; k < 160 && !(location.pathname.endsWith(want) && byLabel('Quantity')); k++) await sleep(250);
    if (!location.pathname.endsWith(want)) return { ok: false, msgs: ['터미널 화면이 ' + p.slug.toUpperCase() + '가 아니에요 — Breakout에 없는 종목일 수 있어요'] };
    if (!byLabel('Quantity')) return { ok: false, msgs: ['주문창(Order form)을 못 찾았어요 — 주문창이 보이게 해 주세요'] };
    const msgs = [], id = acctId(), acc = (p.acc || {})[id] || {}, bal = balance();
    if (acc.on === false) return { ok: false, skip: true, msgs: ['이 계좌는 레이더 설정에서 꺼 둠'] };
    const risk = acc.risk > 0 ? acc.risk : (bal > 0 ? Math.round(bal * 0.005) : 0);   // 정한 값이 없으면 잔고의 0.5%
    if (bal > 0 && risk > bal * 0.01) return { ok: false, msgs: [`손절 ${risk}불은 이 계좌 잔고의 1%가 넘어요 — 안 채웠어요`] };
    if (!(risk > 0)) return { ok: false, msgs: ['손절 금액을 못 정했어요 — 레이더 프랍 설정에서 넣어 주세요'] };
    // 순서가 중요: 매수/매도를 바꾸면 트리거 가격이 초기화되므로 먼저 고름
    if (tabT('Trigger') && tabT('Trigger').getAttribute('aria-selected') !== 'true') { tabT('Trigger').click(); await sleep(400) }
    const side = p.long ? 'Buy' : 'Sell';
    if (tabT(side) && tabT(side).getAttribute('aria-selected') !== 'true') { tabT(side).click(); await sleep(400) }
    if (stale()) return { stale: true };
    const tr = byLabel('Trigger price'), q = byLabel('Quantity');
    if (!tr) return { ok: false, msgs: ['트리거 가격 칸이 없어요 — Trigger 탭을 골라 주세요'] };
    const unit = ((document.querySelector('[aria-label="Toggle quantity unit"]') || {}).innerText || '').trim();
    const dist = Math.abs(p.entry - p.stop), f = v => Number(v).toFixed(p.dec);
    // (1.3) 수수료 포함: 손절되면 진입 수수료 + 손절 청산 수수료까지 합쳐 손절 금액이 되게 (Breakout 0.04%/번, 미끄러짐은 못 넣음)
    const fee = typeof p.fee === 'number' && p.fee >= 0 && p.fee < 0.01 ? p.fee : 0, per = dist + fee * (p.entry + p.stop);
    let qty = risk / per, qs; if (/usd/i.test(unit)) { qs = (qty * p.entry).toFixed(2) } else qs = String(+qty.toFixed(8));
    setV(tr, f(p.entry)); setV(q, qs);
    if (!byLabel('Stop loss price')) {   // TP/SL 체크 (Reduce only는 건드리지 않음): 체크박스에서 위로 올라가 처음 글자가 있는 곳이 'TP/SL'인 것
      const c = [...document.querySelectorAll('input[type=checkbox]')].find(x => { if (/reduce/i.test(x.getAttribute('aria-label') || '')) return false; let e = x; for (let k = 0; k < 5 && e; k++) { e = e.parentElement; const t = e && e.innerText.trim(); if (t) return t === 'TP/SL' } return false });
      if (c && !c.checked) { c.click(); await sleep(500) } }
    const simple = tabT('Simple'); if (simple && simple.getAttribute('aria-selected') !== 'true') { simple.click(); await sleep(300) }
    const tpI = byLabel('Take profit price'), slI = byLabel('Stop loss price');
    if (slI) setV(slI, f(p.stop)); else msgs.push('손절 칸이 없어요 — TP/SL을 체크해 주세요');
    if (tpI) setV(tpI, p.tp != null ? f(p.tp) : '');
    // 화면이 다시 그려지며 칸이 비워지는 것 막기 (OKX에서 겪음): 모든 칸이 1.5초 그대로일 때까지 다시 넣음. 형이 직접 만지면 멈춤
    const F_ = [['Trigger price', f(p.entry)], ['Quantity', qs], ['Stop loss price', f(p.stop)], ['Take profit price', p.tp != null ? f(p.tp) : '']];
    let calm = 0, hand = false; const onHand = e => { if (e.isTrusted && !V.mine(e.target)) hand = true }; document.addEventListener('beforeinput', onHand, true);
    for (let k = 0; k < 40 && calm < 5 && !hand && !stale(); k++) {
      await sleep(300); let ok = true;
      for (const t of ['Trigger', side]) { const x = tabT(t); if (x && x.getAttribute('aria-selected') !== 'true') { x.click(); ok = false; await sleep(400) } }
      for (const [l, v] of F_) { const el = byLabel(l); if (!el) { if (v) ok = false; continue }
        const g = numOf(el.value), good = !v ? !el.value.trim() : l === 'Quantity' ? g > 0 && g <= Number(v) * 1.001 : same(g, Number(v)); if (!good) { ok = false; setV(el, v) } }
      calm = ok ? calm + 1 : 0;
    }
    document.removeEventListener('beforeinput', onHand, true); if (stale()) return { stale: true };
    if (slI) { try { (byLabel('Stop loss price') || slI).scrollIntoView({ block: 'center' }) } catch (e) {} }
    return { ok: true, msgs, id, name: acc.name ? acc.name + ' · ' + acctName() : acctName(), short: acc.name || '', bal, risk, qty: q.value, unit, per, fee };
  }
  /* ---------- (1.4) 검증: 화면을 처음부터 다시 읽어 계산기 값과 비교 ---------- */
  const F = (p, v) => Number(v).toLocaleString('en-US', { minimumFractionDigits: p.dec, maximumFractionDigits: p.dec });
  function price(I, k, el, want, p) {
    if (!el) { I.push({ k, s: 'bad', note: k + ' 칸이 없어요 — ' + (k === '진입' ? 'Trigger 탭을 골라' : 'TP/SL을 체크하고 Simple로 해') + ' 주세요' }); return NaN }
    const g = numOf(el.value);
    if (want == null) { I.push(el.value.trim() ? { k, s: 'bad', got: el.value, want: '익절 없음' } : { k, s: 'ok', got: '없음' }); return g }
    I.push({ k, s: same(g, want) ? 'ok' : 'bad', got: el.value.trim(), want: F(p, want) }); return g;
  }
  function check(p, R) {   // R = 채울 때 정한 값(계좌·손절 금액·1단위당 손실)
    const I = [], coin = p.slug.split('-')[0].toUpperCase(), here = (location.pathname.match(/\/trade\/([^/?#]+)/) || [])[1] || '';
    if (acctId() !== R.id) { I.push({ k: '계좌', s: 'bad', note: '채운 계좌와 다른 계좌 화면이에요 — 다시 채우기를 눌러 주세요' }); return I }
    if (here !== p.slug) { I.push({ k: '종목', s: 'bad', got: here.toUpperCase() || '다른 화면', want: p.slug.toUpperCase() }); return I }
    I.push({ k: '종목', s: 'ok', got: coin });
    const q = byLabel('Quantity'); if (!q) { I.push({ k: '주문창', s: 'unk', note: '주문창(Order form)을 못 찾았어요 — 주문창이 보이게 해 주세요' }); return I }
    const on = t => { const x = tabT(t); return x ? x.getAttribute('aria-selected') === 'true' : null }, side = p.long ? 'Buy' : 'Sell', sd = on(side);
    I.push(sd == null ? { k: '방향', s: 'unk', note: 'Buy/Sell 탭을 못 읽었어요 — 직접 확인' } : sd ? { k: '방향', s: 'ok', got: p.long ? '롱' : '숏' } : { k: '방향', s: 'bad', got: p.long ? '숏(Sell)' : '롱(Buy)', want: p.long ? '롱(Buy)' : '숏(Sell)' });
    if (on('Trigger') === false) I.push({ k: '주문 종류', s: 'bad', note: 'Trigger 탭이 아니에요 — 지금 누르면 바로 체결될 수 있어요' });
    const en = price(I, '진입', byLabel('Trigger price'), p.entry, p), sl = price(I, '손절', byLabel('Stop loss price'), p.stop, p), tpI = byLabel('Take profit price');
    if (tpI || p.tp != null) price(I, '목표', tpI, p.tp, p);
    const ro = [...document.querySelectorAll('input[type=checkbox]')].find(x => x.checked && /reduce/i.test(x.getAttribute('aria-label') || ''));
    if (ro) I.push({ k: 'Reduce only', s: 'bad', note: 'Reduce only가 켜져 있어요 — 새로 들어가는 주문이 안 돼요' });
    // 수량: 정한 손절 금액으로 다시 계산한 값과 비교. 터미널이 최소 단위로 내리므로 조금 작은 것은 맞음
    const unit = ((document.querySelector('[aria-label="Toggle quantity unit"]') || {}).innerText || '').trim(), usd = /usd/i.test(unit), g = numOf(q.value), qc = usd ? g / p.entry : g, want = R.risk / R.per;
    const show = x => usd ? (x * p.entry).toFixed(2) + ' USD' : String(+x.toFixed(6)) + ' ' + coin;
    if (!unit || !(usd || unit.toUpperCase().includes(coin))) I.push({ k: '수량', s: 'bad', note: '수량 단위를 못 읽었어요' + (unit ? ' (' + unit + ')' : '') + ' — 직접 확인 (계산 ' + show(want) + ')' });
    else if (!(g > 0)) I.push({ k: '수량', s: 'bad', note: '수량이 비었어요 — 최소 단위보다 작거나 지워졌어요 (계산 ' + show(want) + ')' });
    else if (qc > want * 1.001) I.push({ k: '수량', s: 'bad', got: q.value + ' ' + unit, want: show(want) });
    else if (qc < want * 0.95) I.push({ k: '수량', s: 'warn', note: `수량 ${q.value} ${unit} — 계산한 ${show(want)}보다 작아요 (최소 단위 때문이면 괜찮아요)` });
    else I.push({ k: '수량', s: 'ok', got: q.value + ' ' + unit });
    if (qc > 0 && isFinite(en) && isFinite(sl)) { const loss = qc * (Math.abs(en - sl) + R.fee * (en + sl)); I.push(loss <= R.risk * 1.01 ? { k: '손절 때', s: 'ok', got: loss.toFixed(1) + ' USD' } : { k: '손절 때', s: 'bad', note: `손절되면 ${loss.toFixed(1)} USD — 정한 ${R.risk}보다 커요` }) }
    return I;
  }
  let lastP = null, lastR = null, seq = 0, timer = 0, sig = '', live = false, fillAt = 0;
  const ttl = p => (p.long ? '롱' : '숏') + ' · ' + p.slug.split('-')[0].toUpperCase(), subT = () => { const R = lastR || {}; return (R.name || '') + (R.bal > 0 ? ' (' + Math.round(R.bal).toLocaleString() + ' USD)' : '') };
  // (1.5) 감시가 멈추면 ✅를 남기지 않음
  function end(note, quiet) {
    const p = lastP; clearInterval(timer); timer = 0; live = false; sig = ''; if (!p) return;
    V.show({ col: '#8a93a0', title: ttl(p), sub: subT(), at: fillAt, stage: 'old', note, items: [], foot: '이 화면의 값은 지금 확인되지 않은 값이에요', onRe: () => run(p), onClose: () => {} });
    if (!quiet) V.report({ site: 'prop', id: (lastR || {}).id || acctId(), name: (lastR || {}).short || '', fid: p.fid || 0, inst: p.slug, stage: 'old', items: [{ k: '검증', s: 'unk', note }] });
  }
  function closed() { const was = live; clearInterval(timer); timer = 0; live = false; if (was && lastP) V.report({ site: 'prop', id: (lastR || {}).id || acctId(), name: (lastR || {}).short || '', fid: lastP.fid || 0, inst: lastP.slug, stage: 'old', items: [{ k: '검증', s: 'unk', note: '터미널 안내판을 닫아서 검증이 멈췄어요 — 다시 채우기를 누르면 다시 봐요' }] }) }
  function paint(I, rst) {
    const p = lastP, R = lastR || {}, col = p.long ? '#26a69a' : '#ef5350', s = JSON.stringify(I); if (s === sig) return; sig = s;
    V.show({ col, title: ttl(p), sub: subT(), at: fillAt, stage: 'form', items: I,
      foot: rst === 'fail' ? '값이 안 들어갔어요 — 주문하지 마세요' : `누를 버튼: <b style="color:${col}">Trigger ${p.long ? 'buy' : 'sell'}</b> · 직접 누르세요. 걸린 뒤 손절은 주문 목록에서 직접 확인`, onRe: () => run(p), onClose: closed });
    V.report({ site: 'prop', id: R.id || acctId(), name: R.short || '', fid: p.fid || 0, inst: p.slug, stage: rst || 'form', items: I });
  }
  async function run(p) { if (!p) return null; lastP = p; lastR = null; sig = ''; clearInterval(timer); timer = 0; live = false; fillAt = Date.now(); const my = ++seq, stale = () => my !== seq; let r;
    try { r = await fillNow(p, stale) } catch (e) { r = { ok: false, msgs: ['채우기 오류: ' + e.message] } }
    if (r.stale || stale() || r.skip) return r;
    lastR = r;
    if (!r.ok) { paint(r.msgs.map(m => ({ k: '채우기', s: 'bad', note: m })), 'fail'); return r }
    let I = check(p, r), cand = ''; paint(I); r.ok = V.worst(I) !== 'bad'; r.msgs = I.filter(x => x.s === 'bad').map(x => x.note || x.k + ' 다름');
    const t0 = Date.now(); live = true; timer = setInterval(() => { if (stale()) return;
      if (V.cut()) { end('확장 프로그램을 새로 고쳐서 검증이 멈췄어요 — 이 탭을 새로 고친 뒤 다시 채우세요', true); return }
      const N = check(p, r), s = JSON.stringify(N); if (s === cand) paint(N); cand = s;
      if (Date.now() - t0 > 20 * 60000) end('20분이 지나 검증을 멈췄어요 — 값을 다시 확인하려면 다시 채우기를 누르세요') }, 500);
    return r }
  /* ---------- 링크 읽기: https://trade.breakoutprop.com/app/account/<계좌>/trade/btc-usd#qcp=... (fill.html이 만듦) ---------- */
  const MAX_RISK = 500, MAX_MIN = 15, K = 'qcp';
  function parse(s) {
    let a; try { a = decodeURIComponent(s).split(',') } catch (e) { a = [] } if (a.length !== 10) return { err: '링크가 잘렸어요 — 새 링크를 받으세요' };
    const [id, slug, side, e, st, tp, risk, fee, name, at] = a, n = x => /^\d+(\.\d+)?$/.test(x) ? +x : NaN;
    const p = { slug, long: side === 'L', entry: n(e), stop: n(st), tp: tp === '' ? null : n(tp), dec: (e.split('.')[1] || '').length, fee: n(fee) / 100, acc: { [id]: { on: true, risk: n(risk), name: name.slice(0, 20) } }, at: n(at) * 1000, fid: Date.now() };
    if (!/^[A-Z0-9-]{4,40}$/.test(id) || !/^[a-z0-9]+-usd$/.test(slug) || !/^[LS]$/.test(side) || ![p.entry, p.stop, n(risk), p.at].every(x => x > 0) || !(p.fee >= 0 && p.fee < 0.005) || (p.tp != null && !(p.tp > 0))) return { err: '링크 값이 올바르지 않아요' };
    if (p.long ? p.stop >= p.entry : p.stop <= p.entry) return { err: '손절이 진입의 반대쪽에 있지 않아요' };
    if (p.tp != null && (p.long ? p.tp <= p.entry : p.tp >= p.entry)) return { err: '익절이 진입의 이익 쪽에 있지 않아요' };
    if (n(risk) > MAX_RISK) return { err: `손절 ${risk}불은 너무 커서 안 채웠어요` };
    const min = (Date.now() - p.at) / 6e4; if (min > MAX_MIN || min < -2) return { err: `${Math.round(Math.abs(min))}분 전에 만든 링크예요 — 자리가 바뀌었을 수 있으니 새 링크를 받으세요` };
    return { p, id };
  }
  const say = (note, st) => V.show({ col: '#8a93a0', title: '프랍 채우기', stage: 'old', note, items: [], foot: st || '주문창은 건드리지 않았어요', onRe: () => {}, onClose: () => {} });
  const grab = () => { const m = location.hash.match(/[#&]qcp=([^&]+)/); if (m) { try { sessionStorage.setItem(K, m[1]); sessionStorage.removeItem(K + 'n') } catch (e) {} history.replaceState(history.state, '', location.pathname + location.search) } };
  // 로그인 때문에 다른 화면으로 갔다 와도 이어서 채움 (같은 탭, 15분 안). 로그인은 형이 직접
  async function go() {
    let s = null; try { s = sessionStorage.getItem(K) } catch (e) {} if (!s) return;
    const drop = () => { try { sessionStorage.removeItem(K) } catch (e) {} }, r = parse(s); if (r.err) { drop(); say(r.err); return }
    const url = '/app/account/' + r.id + '/trade/' + r.p.slug, here = () => location.pathname.endsWith(url.slice(4));
    let seen = 0;
    for (let k = 0; k < 2400; k++) {
      let cur = null; try { cur = sessionStorage.getItem(K) } catch (e) {} if (cur !== s) return;
      if (here() && byLabel('Quantity')) { const z = parse(s); drop(); if (z.err) say(z.err); else run(r.p); return }
      if (here() && ++seen === 40) say('주문창(Order form)이 보이면 바로 채워요 — 안 보이면 터미널에서 주문창을 열어 주세요', '아직 아무 값도 안 넣었어요');
      if (k === 24 && !here() && /^\/app(\/|$)/.test(location.pathname)) { let m = 0; try { m = +sessionStorage.getItem(K + 'n') || 0; sessionStorage.setItem(K + 'n', m + 1) } catch (e) {} if (m < 2) { location.assign(url); return } drop(); say('이 계좌 화면을 못 열었어요 — 터미널에서 계좌와 종목을 연 뒤 링크를 다시 누르세요'); return }
      await sleep(250);
    }
  }
  grab();
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
  addEventListener('hashchange', () => { if (/[#&]qcp=/.test(location.hash)) { grab(); go() } });
  window.__qcPropParse = parse; window.__qcPropRun = run;   // 시험용
})();
// 「Claude에 보내기」 단추 (2027-01-01 21:36 형 "그래 넣어줘"): OKX 선물 화면의 포지션 · TP/SL · 남은 주문을 읽어 글로 복사. 형이 Claude 대화에 붙여넣음
// 하는 일: 아래 칸의 탭(Open positions · Open orders와 그 안의 TP/SL · Trigger · Limit)을 차례로 눌러 읽고, 원래 보던 탭으로 되돌림 → 클립보드에 복사
// 하지 않는 일: 주문·취소·정리 단추 누르기, 잔고(Assets) 읽기, 값을 다른 곳으로 보내기
// 로그인한 포지션 줄의 실제 모양을 못 보고 만듦 → 칸 이름과 글자를 있는 그대로 옮기고, 손절은 '지금 가격의 불리한 쪽에 있는 TP/SL 값'으로 찾음. 못 찾으면 「안 보임」이라고만 하고 없다고 단정하지 않음
(function () {
  if (!/(^|\.)okx\.com$/.test(location.hostname) || window.__qcSend) return; window.__qcSend = 1;
  const sleep = ms => new Promise(r => setTimeout(r, ms)), vis = e => !!(e && e.offsetParent), K = 'qcSendPos';
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const clean = s => String(s || '').replace(/[\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, '').replace(/\s*\n\s*/g, ' / ').replace(/\s+/g, ' ').trim();
  const nums = s => [...String(s || '').replace(/,/g, '').matchAll(/(?<![\d.])\d+(?:\.\d+)?(?!\s*[%xX])/g)].map(m => +m[0]);
  const onPage = () => /\/trade-swap\//.test(location.pathname);
  const here = () => ((location.pathname.match(/\/trade-swap\/([^/?#]+)/) || [])[1] || '').toUpperCase();
  const last = () => { const m = document.title.match(/^\s*([\d,]+(?:\.\d+)?)\s/); return m ? +m[1].replace(/,/g, '') : NaN };
  /* ---------- 읽기 ---------- */
  const big = n => [...document.querySelectorAll(`button[data-component-tab-title="${n}"]`)].find(vis);   // PC·펼친 화면
  const tabOf = n => big(n) || [...document.querySelectorAll(`[role=tab][id$="-${n}"]`)].find(vis);          // 폰 화면
  const cnt = b => { const m = ((b && b.innerText) || '').match(/\((\d+)\)/); return m ? +m[1] : NaN };
  function panel(b) {
    const ts = b.closest('.flexlayout__tabset');
    if (ts) { const r = ts.getBoundingClientRect(); return [...document.querySelectorAll('.flexlayout__tab')].filter(vis).find(x => { const q = x.getBoundingClientRect(); return Math.abs(q.left - r.left) < 8 && q.top >= r.top - 4 && q.bottom <= r.bottom + 8 && q.height > 10 }) || null }
    // 폰: 탭 묶음에서 위로 올라가며 탭 글자 말고 내용이 처음 더 나오는 곳. 주문창(수량 칸)까지 들어오면 멈춤
    const tl = b.closest('[role=tablist]') || b.parentElement, t0 = tl.innerText.length; let e = tl;
    for (let k = 0; k < 8 && e.parentElement; k++) { const p = e.parentElement; if (p.querySelector('input[name=size]') || p === document.body) break; e = p; if (e.innerText.length > t0 + 12) return e }
    return null;
  }
  const LOGIN = /log ?in or sign ?up|로그인 ?(또는|하거나)/i, EMPTY = /no (records|data|open|positions|orders)|기록이 없|없습니다|暂无/i;
  function rows(P) {   // 표면 [{칸 이름: 값}], 표가 아니면 null
    const T = [...P.querySelectorAll('table')].filter(vis), th = [...P.querySelectorAll('th')].map(x => clean(x.innerText)); if (!T.length || !th.length) return null;
    return [...P.querySelectorAll('tr')].map(r => [...r.querySelectorAll('td')]).filter(d => d.length >= 3 && d.some(x => clean(x.innerText)))
      .map(d => d.map((x, i) => [th[i] || '', clean(x.innerText)]).filter(x => x[1] && !/^(close|cancel|edit|정리|취소|수정|market close|limit close|close all|cancel all)( ?\/ ?(close|cancel|edit|취소|수정))*$/i.test(x[1])));
  }
  async function read(P0, want) {   // 내용이 두 번 연속 같을 때까지 기다림
    let prev = null, t0 = Date.now();
    while (Date.now() - t0 < 4000) {
      await sleep(250); const P = P0(); if (!P) continue; const t = P.innerText, R = rows(P);
      if (LOGIN.test(t) && t.length < 200) return { login: true };
      const s = R && R.length ? JSON.stringify(R) : t, done = R && R.length ? true : EMPTY.test(t) || want === 0;
      if (s === prev && (done || Date.now() - t0 > 2500)) return R && R.length ? { R } : { R: [], text: done ? '' : clean(t).slice(0, 1200) };
      prev = s;
    }
    return { R: [], text: '', fail: true };
  }
  const SUB = [['TP/SL', /^(TP ?\/ ?SL|익절 ?\/ ?손절)/i], ['Trigger', /^(trigger|트리거)/i], ['Trailing', /^(trailing|추적)/i], ['Limit', /^(limit|지정가)/i]];
  const sel = t => t.getAttribute('aria-selected') === 'true';
  async function grab(say) {
    const o = { pos: [], ord: [], fail: [] }, pb = tabOf('positions'), ob = tabOf('open_order');
    if (!pb && !ob) { o.none = true; return o }
    const on = b => !!b && (sel(b) || !!b.closest('[class*="selected" i]')), back = ['open_order', 'positions', 'order_history', 'position_history', 'assets', 'bots'].map(n => [n, tabOf(n)]).find(x => on(x[1]));
    if (pb) { say('포지션 읽는 중…'); pb.click(); await sleep(300); const b = tabOf('positions') || pb, r = await read(() => panel(tabOf('positions') || b), cnt(b)); if (r.login) { o.login = true; return o } o.pos = r.R; o.posText = r.text; o.posN = cnt(tabOf('positions')); if (r.R.length || r.text) o.bones = bones(panel(tabOf('positions') || b)); if (r.fail) o.fail.push('포지션') } else o.fail.push('포지션 칸');
    if (ob) {
      say('주문 읽는 중…'); ob.click(); await sleep(300); const P = () => panel(tabOf('open_order') || ob); o.ordN = cnt(tabOf('open_order'));
      const subs = () => { const p = P(); return p ? [...p.querySelectorAll('[role=tab],button')].filter(vis) : [] }, find = re => subs().find(t => re.test(t.innerText.trim()) && t.innerText.trim().length < 24), first = subs().find(sel);
      const first0 = first && first.innerText.trim();
      if (o.ordN === 0 && !(o.pos.length || o.posText)) o.ordNone = true;
      else { let any = false;
        for (const [n, re] of SUB) { const t = find(re); if (!t) continue; any = true; if (!sel(t)) { t.click(); await sleep(350) } const r = await read(P, NaN); if (r.login) { o.login = true; return o } for (const x of r.R) o.ord.push([n, x]); if (r.text) o.ord.push([n, [['', r.text]]]); if (r.fail) o.fail.push(n); if (n === 'TP/SL' && !r.fail) o.tpslRead = true }
        if (!any) { const r = await read(P, o.ordN); for (const x of r.R) o.ord.push(['', x]); if (r.text) o.ord.push(['', [['', r.text]]]); if (r.fail) o.fail.push('주문') }
        if (first0) { const t = subs().find(x => x.innerText.trim() === first0); if (t && !sel(t)) t.click() } }
    } else o.fail.push('주문 칸');
    if (back) { const b = tabOf(back[0]); if (b && !on(b)) b.click() }
    return o;
  }
  // 거래 관리 채우기를 만들 때 쓸 화면 뼈대: 단추·칸 이름만 남기고 숫자는 전부 #
  function bones(P) {
    if (!P) return ''; let n = 0; const W = (e, d) => {
      if (n > 260 || d > 16 || !vis(e) && e.tagName !== 'TR') return ''; n++; const a = ['id', 'role', 'aria-label', 'aria-selected', 'name', 'type', 'data-testid'].map(k => e.getAttribute(k) ? k + '=' + e.getAttribute(k) : '').filter(Boolean).join(' '), t = [...e.childNodes].filter(x => x.nodeType === 3).map(x => x.nodeValue.trim()).join(' ').trim(), c = [...e.children].map(x => W(x, d + 1)).join('');
      if (!a && !t && !/^(BUTTON|INPUT|A|TR|TD|TH)$/.test(e.tagName)) return c; const k = String(e.className && e.className.baseVal == null ? e.className : '').split(' ').slice(0, 2).join('.').slice(0, 50);
      return `<${e.tagName.toLowerCase()}${k ? '.' + k : ''}${a ? ' ' + a : ''}>${t}${c}</>` };
    return W(P, 0).replace(/\d/g, '#').slice(0, 9000);
  }
  /* ---------- 글로 만들기 ---------- */
  const val = (r, re) => { const x = r.find(c => re.test(c[0])); return x ? x[1] : '' };
  const SYM = /symbol|instrument|contract|trading pair|종목|交易/i, TS = /TP.{0,4}SL|stop|trigger|익절|손절/i;
  const coin = r => { const t = (val(r, SYM) || (r[0] && r[0][1]) || '').toUpperCase(), m = t.match(/\b([A-Z0-9]{2,15}?)[-/ ]?USDT\b/); return m ? m[1] : '' };
  function side(r) {   // 롱 1 · 숏 -1 · 모름 0
    const t = r.map(c => c[1]).join(' | '); if (/\b(short|sell)\b|숏|매도/i.test(t) && !/\b(long|buy)\b|롱|매수/i.test(t)) return -1; if (/\b(long|buy)\b|롱|매수/i.test(t) && !/\b(short|sell)\b|숏|매도/i.test(t)) return 1;
    const q = val(r, /size|amount|qty|position|수량|규모/i); return /^\s*[-−]\s*\d/.test(q) ? -1 : /^\s*\+?\d/.test(q) ? 1 : 0;
  }
  function stops(o, r) {   // 이 포지션에 걸린 손절·익절 값
    const c = coin(r), s = side(r), mk = nums(val(r, /mark|표시/i))[0], L = here().startsWith(c + '-') && last() > 0 ? last() : mk > 0 ? mk : nums(val(r, /last|최근/i))[0]; if (!s || !(L > 0)) return null;
    const V = nums(val(r, /TP.{0,4}SL|익절.{0,4}손절/i)).concat(...o.ord.filter(x => x[0] === 'TP/SL' && (!coin(x[1]) || coin(x[1]) === c)).map(x => x[1].filter(y => TS.test(y[0]) || !y[0]).flatMap(y => nums(y[1]))));
    const near = [...new Set(V)].filter(v => Math.abs(v / L - 1) < .3 && v !== L); return { c, s, L, sl: near.filter(v => s * (L - v) > 0), tp: near.filter(v => s * (v - L) > 0) };
  }
  const row = (r, i) => `${i + 1}) ` + r.map(c => (c[0] ? c[0] + ': ' : '') + c[1]).join(' · ');
  const fmt = v => v.toLocaleString('en-US', { maximumFractionDigits: 8 });
  function text(o) {
    const d = new Date(), z = n => String(n).padStart(2, '0'), hasP = o.pos.length || o.posText, hasO = o.ord.length, W = [], B = [];
    const L = [`${hasP ? '들어갔어' : hasO ? '주문 걸어 놨어' : '포지션 없음'}`, `[OKX 화면 읽음] ${z(d.getMonth() + 1)}/${z(d.getDate())} ${z(d.getHours())}:${z(d.getMinutes())}:${z(d.getSeconds())} · 화면 ${here()} · 현재가 ${last() > 0 ? fmt(last()) : '못 읽음'}`];
    L.push(`■ 포지션 ${o.pos.length || (o.posText ? '(표로 못 읽어 글자 그대로)' : '없음')}`); o.pos.forEach((r, i) => L.push(row(r, i))); if (o.posText) L.push(o.posText);
    for (const r of o.pos) { const q = stops(o, r), nm = (coin(r) || '포지션') + (side(r) > 0 ? ' 롱' : side(r) < 0 ? ' 숏' : '');
      if (!q) W.push(`${nm}: 손절을 못 읽었어요 — 직접 확인하세요`); else if (q.sl.length) B.push(`${nm} 손절 ${q.sl.map(fmt).join(', ')}${q.tp.length ? ' · 익절 ' + q.tp.map(fmt).join(', ') : ' · 익절 안 보임'}`); else W.push(`${nm}: 손절이 안 보여요 — 지금 OKX에서 확인하세요`) }
    if (o.posText) W.push('포지션을 표로 못 읽었어요 — 손절은 직접 확인하세요');
    if (isFinite(o.posN) && o.posN > 0 && !hasP) W.push(`포지션이 ${o.posN}개라고 나오는데 못 읽었어요`);
    if (o.fail.length) W.push('못 읽은 칸: ' + o.fail.join(', '));
    if (W.length || B.length) L.push('■ 손절 확인', ...B, ...W.map(x => '⚠ ' + x));
    L.push(`■ 남은 주문 ${hasO ? o.ord.length : o.fail.some(x => /주문|TP|Trigger|Limit/.test(x)) ? '못 읽음' : '없음'}${isFinite(o.ordN) ? ` (화면 표시 ${o.ordN})` : ''}`); let k = 0; for (const [n, r] of o.ord) L.push((n ? `[${n}] ` : '') + row(r, k++));
    return { t: L.join('\n'), W, B, hasP, hasO, bones: o.bones };
  }
  async function copy(t) {
    try { await navigator.clipboard.writeText(t); return true } catch (e) {}
    const a = document.createElement('textarea'); a.value = t; a.style.cssText = 'position:fixed;opacity:0;top:0'; document.documentElement.appendChild(a); a.select(); let ok = false; try { ok = document.execCommand('copy') } catch (e) {} a.remove(); return ok;
  }
  /* ---------- 단추와 결과 창 ---------- */
  let btn = null, box = null, busy = false;
  const BX = 'position:fixed;z-index:2147483646;font:14px/1.5 system-ui,sans-serif;box-sizing:border-box;';
  function close() { if (box) { box.remove(); box = null } }
  function open(r, ok) {
    close(); box = document.createElement('div'); box.id = 'qcSendBox'; const bad = r.W.length, col = bad ? '#ef5350' : '#26a69a', B = 'border:0;border-radius:9px;padding:11px 14px;font:600 15px system-ui;cursor:pointer;';
    box.style.cssText = BX + `left:50%;top:50%;transform:translate(-50%,-50%);width:min(560px,calc(100vw - 20px));max-height:84vh;overflow:auto;background:#111418;color:#e6e6e6;border:2px solid ${col};border-radius:12px;padding:14px;box-shadow:0 8px 30px #000c`;
    box.innerHTML = `${r.W.map(x => `<div style="color:#ff6b6b;font-weight:700;font-size:16px">⚠ ${esc(x)}</div>`).join('')}${r.B.map(x => `<div style="color:#4cc9a6;font-weight:600">${esc(x)}</div>`).join('')}
      <div data-a="st" style="margin:6px 0;color:#cdd3dc">${ok === null ? '' : ok ? '복사했어요. Claude 대화에 붙여넣으세요.' : '아래 「복사」를 누른 뒤 Claude 대화에 붙여넣으세요.'}</div>
      ${ok === null ? '' : `<pre style="white-space:pre-wrap;word-break:break-word;background:#0b0d11;border:1px solid #2a2f38;border-radius:8px;padding:9px;margin:0 0 10px;font:12px/1.5 system-ui;color:#aeb6c2;max-height:38vh;overflow:auto">${esc(r.t)}</pre>`}
      <div style="display:flex;gap:8px">${ok === null ? '' : `<button data-a="cp" style="${B}flex:1;background:#3d7bff;color:#fff">복사</button>`}<button data-a="x" style="${B}background:#2a2f38;color:#ddd">닫기</button></div>${r.bones ? `<button data-a="bn" style="background:none;border:0;color:#8a93a0;font:13px system-ui;padding:10px 0 0;text-decoration:underline;cursor:pointer">화면 구조 복사 (Claude가 달라고 할 때만)</button>` : ''}`;
    document.documentElement.appendChild(box); box.querySelector('[data-a=x]').onclick = close; const bn = box.querySelector('[data-a=bn]'); if (bn) bn.onclick = async () => { bn.textContent = await copy('[OKX 화면 구조]\n' + r.bones) ? '화면 구조를 복사했어요' : '복사가 막혔어요' };
    if (ok !== null) box.querySelector('[data-a=cp]').onclick = async () => { const y = await copy(r.t); box.querySelector('[data-a=st]').textContent = y ? '복사했어요. Claude 대화에 붙여넣으세요.' : '복사가 막혔어요. 아래 글을 길게 눌러 직접 복사하세요.' };
  }
  const label = t => { if (btn) btn.textContent = t };
  async function press() {
    if (busy) return; busy = true; close();
    try { const o = await grab(label);
      if (o.login || o.none) { open({ t: o.login ? 'OKX 로그인이 안 돼 있어요' : '포지션·주문 칸을 못 찾았어요', W: [o.login ? 'OKX에 로그인한 뒤 다시 누르세요' : '포지션·주문 칸이 화면에 안 보여요 — 지금은 화면을 캡처해서 보내세요'], B: [] }, null); return }
      const r = text(o); open(r, await copy(r.t)) }
    catch (e) { open({ t: '오류: ' + e.message, W: ['읽다가 멈췄어요 — 지금은 화면을 캡처해서 보내세요'], B: [] }, null) }
    finally { busy = false; label('Claude에 보내기') }
  }
  function place() { let p = null; try { p = JSON.parse(localStorage.getItem(K)) } catch (e) {} const w = btn.offsetWidth, h = btn.offsetHeight, f = [...document.querySelectorAll('input[name=size]')].find(vis), q = f && f.getBoundingClientRect(),   // 처음 자리: 주문창 반대쪽 (주문창을 가리지 않게)
      x = p ? p.x * innerWidth : q && q.left + q.width / 2 < innerWidth / 2 ? innerWidth - w - 8 : 8, y = p ? p.y * innerHeight : innerHeight * .74; btn.style.left = Math.max(4, Math.min(innerWidth - w - 4, x)) + 'px'; btn.style.top = Math.max(4, Math.min(innerHeight - h - 4, y)) + 'px' }
  function mk() {
    btn = document.createElement('button'); btn.id = 'qcSendBtn'; btn.textContent = 'Claude에 보내기'; btn.title = '포지션 · 손절 · 익절 · 남은 주문을 글로 복사 (주문은 안 건드림). 끌면 옮겨짐';
    btn.style.cssText = BX + 'z-index:2147483645;background:#1b2230ee;color:#9cc4ff;border:1px solid #3d5a80;border-radius:20px;padding:9px 14px;font-weight:700;cursor:pointer;touch-action:none;box-shadow:0 3px 12px #0009;user-select:none';
    document.documentElement.appendChild(btn); place(); let d = null;
    btn.onpointerdown = e => { const r = btn.getBoundingClientRect(); btn.dataset.hold = '1'; d = { x: e.clientX, y: e.clientY, l: r.left, t: r.top, mv: false }; try { btn.setPointerCapture(e.pointerId) } catch (x) {} };
    btn.onpointermove = e => { if (!d) return; const a = e.clientX - d.x, b = e.clientY - d.y; if (!d.mv && Math.hypot(a, b) < 8) return; d.mv = true; btn.style.left = Math.max(4, Math.min(innerWidth - btn.offsetWidth - 4, d.l + a)) + 'px'; btn.style.top = Math.max(4, Math.min(innerHeight - btn.offsetHeight - 4, d.t + b)) + 'px' };
    btn.onpointerup = () => { const m = d && d.mv; d = null; delete btn.dataset.hold; if (m) { const r = btn.getBoundingClientRect(); btn.dataset.mv = '1'; try { localStorage.setItem(K, JSON.stringify({ x: r.left / innerWidth, y: r.top / innerHeight })) } catch (e) {} } }; btn.onpointercancel = () => { d = null; delete btn.dataset.hold };
    btn.onclick = () => { if (btn.dataset.mv) { delete btn.dataset.mv; return } press() };
  }
  const tick = () => { if (onPage()) { if (!btn || !btn.isConnected) mk(); else if (!btn.dataset.hold) place(); btn.style.display = '' } else if (btn) { btn.style.display = 'none'; close() } };
  const go = () => { tick(); setInterval(tick, 1000); addEventListener('resize', () => btn && place()) };
  if (document.body) go(); else document.addEventListener('DOMContentLoaded', go);
  window.__qcSendT = { rows, text, stops, grab };   // 시험용
})();
