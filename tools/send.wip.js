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
      <div data-a="st" style="margin:6px 0;color:#cdd3dc">${ok ? '복사했어요. Claude 대화에 붙여넣으세요.' : '아래 「복사」를 누른 뒤 Claude 대화에 붙여넣으세요.'}</div>
      <pre style="white-space:pre-wrap;word-break:break-word;background:#0b0d11;border:1px solid #2a2f38;border-radius:8px;padding:9px;margin:0 0 10px;font:12px/1.5 system-ui;color:#aeb6c2;max-height:38vh;overflow:auto">${esc(r.t)}</pre>
      <div style="display:flex;gap:8px"><button data-a="cp" style="${B}flex:1;background:#3d7bff;color:#fff">복사</button><button data-a="x" style="${B}background:#2a2f38;color:#ddd">닫기</button></div>${r.bones ? `<button data-a="bn" style="background:none;border:0;color:#8a93a0;font:13px system-ui;padding:10px 0 0;text-decoration:underline;cursor:pointer">화면 구조 복사 (Claude가 달라고 할 때만)</button>` : ''}`;
    document.documentElement.appendChild(box); box.querySelector('[data-a=x]').onclick = close; const bn = box.querySelector('[data-a=bn]'); if (bn) bn.onclick = async () => { bn.textContent = await copy('[OKX 화면 구조]\n' + r.bones) ? '화면 구조를 복사했어요' : '복사가 막혔어요' };
    box.querySelector('[data-a=cp]').onclick = async () => { const y = await copy(r.t); box.querySelector('[data-a=st]').textContent = y ? '복사했어요. Claude 대화에 붙여넣으세요.' : '복사가 막혔어요. 아래 글을 길게 눌러 직접 복사하세요.' };
  }
  const label = t => { if (btn) btn.textContent = t };
  async function press() {
    if (busy) return; busy = true; close();
    try { const o = await grab(label);
      if (o.login || o.none) { open({ t: o.login ? 'OKX 로그인이 안 돼 있어요' : '포지션·주문 칸을 못 찾았어요', W: [o.login ? 'OKX에 로그인한 뒤 다시 누르세요' : '포지션·주문 칸이 화면에 안 보여요 — 지금은 화면을 캡처해서 보내세요'], B: [] }, true); return }
      const r = text(o); open(r, await copy(r.t)) }
    catch (e) { open({ t: '오류: ' + e.message, W: ['읽다가 멈췄어요 — 지금은 화면을 캡처해서 보내세요'], B: [] }, false) }
    finally { busy = false; label('Claude에 보내기') }
  }
  function place() { let p = null; try { p = JSON.parse(localStorage.getItem(K)) } catch (e) {} const w = btn.offsetWidth, h = btn.offsetHeight, x = p ? p.x * innerWidth : 8, y = p ? p.y * innerHeight : innerHeight * .62; btn.style.left = Math.max(4, Math.min(innerWidth - w - 4, x)) + 'px'; btn.style.top = Math.max(4, Math.min(innerHeight - h - 4, y)) + 'px' }
  function mk() {
    btn = document.createElement('button'); btn.id = 'qcSendBtn'; btn.textContent = 'Claude에 보내기'; btn.title = '포지션 · 손절 · 익절 · 남은 주문을 글로 복사 (주문은 안 건드림). 끌면 옮겨짐';
    btn.style.cssText = BX + 'z-index:2147483645;background:#1b2230ee;color:#9cc4ff;border:1px solid #3d5a80;border-radius:20px;padding:9px 14px;font-weight:700;cursor:pointer;touch-action:none;box-shadow:0 3px 12px #0009;user-select:none';
    document.documentElement.appendChild(btn); place(); let d = null;
    btn.onpointerdown = e => { const r = btn.getBoundingClientRect(); d = { x: e.clientX, y: e.clientY, l: r.left, t: r.top, mv: false }; try { btn.setPointerCapture(e.pointerId) } catch (x) {} };
    btn.onpointermove = e => { if (!d) return; const a = e.clientX - d.x, b = e.clientY - d.y; if (!d.mv && Math.hypot(a, b) < 8) return; d.mv = true; btn.style.left = Math.max(4, Math.min(innerWidth - btn.offsetWidth - 4, d.l + a)) + 'px'; btn.style.top = Math.max(4, Math.min(innerHeight - btn.offsetHeight - 4, d.t + b)) + 'px' };
    btn.onpointerup = () => { const m = d && d.mv; d = null; if (m) { const r = btn.getBoundingClientRect(); btn.dataset.mv = '1'; try { localStorage.setItem(K, JSON.stringify({ x: r.left / innerWidth, y: r.top / innerHeight })) } catch (e) {} } }; btn.onpointercancel = () => { d = null };
    btn.onclick = () => { if (btn.dataset.mv) { delete btn.dataset.mv; return } press() };
  }
  const tick = () => { if (onPage()) { if (!btn || !btn.isConnected) mk(); btn.style.display = '' } else if (btn) { btn.style.display = 'none'; close() } };
  const go = () => { tick(); setInterval(tick, 1000); addEventListener('resize', () => btn && place()) };
  if (document.body) go(); else document.addEventListener('DOMContentLoaded', go);
  window.__qcSendT = { rows, text, stops, grab };   // 시험용
})();
