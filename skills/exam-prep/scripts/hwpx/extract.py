"""만들어진 쪽(.dc.html)을 화면 없는 브라우저로 열어 '보이는 꼴'을 나무로 읽는다.

나무의 칸(단위는 px, 자리는 쪽 왼쪽 위 기준):
  {k: 종류, x, y, w, h, pad[4], bd[4: 너비·꼴·색], bg, …}
  text   글: runs, align, lh(줄 높이), fs, indent
  gloss  영어 문장: lines → [{x, y, w, h, pieces: [{x, w, gloss, role, runs}]}]
  grid   표: cols[px], rows[px], gapx, gapy, kids(칸 번호 c·r·cs·rs)
  row    가로로 늘어놓은 것, stack 세로로 쌓은 것: kids
  pic    그래프(svg): shot(그림 번호)
  float  자리를 정해 놓은 도식: pic(선 그림), kids(글 상자)
  rule   가는 선
runs의 조각: {t 글, b 굵게, i 기울임, u 밑줄[색, 너비], s 글자 크기, c 색, f 글꼴, sh 바탕, bx 네모, v 위/아래 글자} 또는 {blank 너비} {tex 식} {ring 글자} {br 1}
"""
from __future__ import annotations

import atexit
import json
import re
from pathlib import Path
from typing import Any

SHOT_SCALE = 4
JS = r"""
() => {
  const root = document.querySelector('x-dc > div') || document.body.firstElementChild;
  const O = root.getBoundingClientRect();
  const hex = c => { const m = c.match(/[\d.]+/g); if (!m || (m.length > 3 && +m[3] === 0)) return null;
    return '#' + m.slice(0, 3).map(v => Math.round(+v).toString(16).padStart(2, '0')).join('').toUpperCase(); };
  const px = v => Math.round((parseFloat(v) || 0) * 100) / 100;
  const SIDES = ['Top', 'Right', 'Bottom', 'Left'];
  let shots = 0;
  const box = el => {
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    const out = cs.outlineStyle !== 'none' && px(cs.outlineWidth) > 0 ? [px(cs.outlineWidth), 'solid', hex(cs.outlineColor)] : null;
    return {x: px(r.left - O.left), y: px(r.top - O.top), w: px(r.width), h: px(r.height), pad: SIDES.map(s => px(cs['padding' + s])),
      bd: SIDES.map(s => out || (px(cs[`border${s}Width`]) > 0 && cs[`border${s}Style`] !== 'none' && hex(cs[`border${s}Color`])
        ? [px(cs[`border${s}Width`]), cs[`border${s}Style`], hex(cs[`border${s}Color`])] : null)), bg: hex(cs.backgroundColor)};
  };
  const shown = el => { const r = el.getBoundingClientRect(); return r.width > 0.5 && r.height > 0.5 && getComputedStyle(el).visibility !== 'hidden'; };
  const isInline = el => ['inline', 'inline-block', 'inline-flex', 'inline-grid'].includes(getComputedStyle(el).display) || el.tagName === 'BR' || el.tagName.toLowerCase() === 'math';
  const isAbs = el => getComputedStyle(el).position === 'absolute';
  const hasText = el => /\S/.test(el.textContent);
  const allInline = el => [...el.childNodes].every(n => n.nodeType !== 1 || isAbs(n) || n.tagName.toLowerCase() === 'math' || (isInline(n) && n.tagName.toLowerCase() !== 'svg' && allInline(n)));
  const inlineOnly = el => allInline(el) && (hasText(el) || !!el.querySelector('math'));
  const spaces = (w, fs) => ' '.repeat(Math.max(1, Math.round(w / (fs * 0.3))));          // 글 사이를 띄운 너비 → 빈칸
  // ---- 글 조각
  const look = (cs, ctx) => ({b: +cs.fontWeight >= 600, i: cs.fontStyle === 'italic', u: ctx.u, s: px(cs.fontSize), c: hex(cs.color), f: cs.fontFamily.split(',')[0].replace(/['"]/g, ''),
    sh: ctx.sh, bx: ctx.bx, v: ctx.v, ls: cs.letterSpacing === 'normal' ? 0 : px(cs.letterSpacing)});
  const runs = (el, ctx, out) => {
    for (const n of el.childNodes) {
      if (n.nodeType === 3) {
        const t = n.data.replace(/[⁠​]/g, '').replace(/[ \t\r\n]+/g, ' ');
        if (t) out.push({t, ...look(getComputedStyle(n.parentElement), ctx)});
        continue;
      }
      if (n.nodeType !== 1 || isAbs(n)) continue;
      const cs = getComputedStyle(n), tag = n.tagName.toLowerCase();
      if (tag === 'br') { out.push({br: 1}); continue; }
      if (tag === 'math') { const r = n.getBoundingClientRect(); out.push({tex: n.dataset.tex || '', w: px(r.width), h: px(r.height), ...look(cs, ctx)}); continue; }
      const r = n.getBoundingClientRect(), block = cs.display.startsWith('inline-');
      const bb = SIDES.map(s => px(cs[`border${s}Width`]) > 0 && cs[`border${s}Style`] !== 'none');
      if (block && !hasText(n) && !n.querySelector('math')) {
        const bg = hex(cs.backgroundColor);
        if (bb[2]) out.push({blank: px(r.width), ...look(cs, ctx)});
        else if (bg && bg !== '#FFFFFF') out.push({t: '■ ', ...look(cs, ctx), c: bg, s: px(r.height), b: false});
        else if (r.width > 3) out.push({t: spaces(r.width, px(cs.fontSize)), keep: 1, ...look(cs, ctx)});
        continue;
      }
      if (el.nodeType === 1 && n.previousSibling && getComputedStyle(el).display.includes('flex') && px(getComputedStyle(el).columnGap) > 3) out.push({t: spaces(px(getComputedStyle(el).columnGap), px(cs.fontSize)), keep: 1, ...look(cs, ctx)});
      const round = cs.borderRadius.includes('%') || parseFloat(cs.borderRadius) >= r.height / 2 - 1;
      if (block && round && n.textContent.trim().length <= 2 && r.width < 24) { out.push({ring: n.textContent.trim(), ...look(cs, ctx)}); continue; }
      const next = {...ctx};
      const bg = hex(cs.backgroundColor); if (bg && bg !== '#FFFFFF') next.sh = bg;
      if (bb.every(Boolean) && !bg) next.bx = true;
      if ((bb[2] && !bb[0] && !bb[1]) || cs.textDecorationLine.includes('underline'))
        next.u = [hex(bb[2] ? cs.borderBottomColor : cs.textDecorationColor), bb[2] ? px(cs.borderBottomWidth) : 1];
      if (tag === 'sup') next.v = 'sup'; if (tag === 'sub') next.v = 'sub';
      const room = [['Left', 1], ['Right', 1]].map(([s]) => px(cs['padding' + s]) + px(cs['margin' + s]));
      const pad = (w, c) => { if (w >= 3.5) out.push({t: spaces(w, px(cs.fontSize)), keep: 1, ...look(cs, c)}); };
      pad(room[0], next.sh ? next : ctx);
      runs(n, next, out);
      pad(room[1], next.sh ? next : ctx);
    }
    return out;
  };
  const trimmed = list => {
    const out = [];
    for (const r of list) {
      const last = out[out.length - 1];
      if (r.t !== undefined && !r.sh && (!last || last.br || (!r.keep && last.t !== undefined && / $/.test(last.t)))) { r.t = r.t.replace(/^ +/, ''); if (!r.t) continue; }
      if (r.br && last && last.t !== undefined) last.t = last.t.replace(/ +$/, '');
      out.push(r);
    }
    const last = out[out.length - 1]; if (last && last.t !== undefined && !last.sh) last.t = last.t.replace(/ +$/, '');
    return out.filter(r => r.t === undefined || r.t !== '');
  };
  const textNode = (el, list, extra) => {
    const cs = getComputedStyle(el), lh = cs.lineHeight === 'normal' ? px(cs.fontSize) * 1.4 : px(cs.lineHeight);
    const flex = cs.display.includes('flex') && cs.flexDirection === 'row';
    const align = flex && cs.justifyContent === 'center' ? 'center' : flex && cs.justifyContent === 'flex-end' ? 'right' : cs.textAlign;
    return {k: 'text', ...box(el), runs: trimmed(list), align, lh, fs: px(cs.fontSize), indent: px(cs.textIndent), brk: cs.wordBreak, fit: cs.whiteSpace === 'nowrap', mid: flex && cs.alignItems === 'center',
      round: cs.borderRadius.includes('%') && el.textContent.trim().length <= 2, ...extra};
  };
  // ---- 영어 문장(위 성분, 아래 뜻)
  const gloss = el => {
    const pieces = [...el.querySelectorAll('span[style*="position: relative"]')].map(p => {
      const r = p.getBoundingClientRect(), mid = r.top + r.height / 2;
      const labels = [...p.children].filter(isAbs).map(l => ({t: l.textContent, up: l.getBoundingClientRect().top < mid - 6, c: hex(getComputedStyle(l).color), s: px(getComputedStyle(l).fontSize), b: +getComputedStyle(l).fontWeight >= 600}));
      return {x: px(r.left - O.left), y: px(r.top - O.top), w: px(r.width), h: px(r.height), gloss: labels.find(l => l.up) || null, role: labels.find(l => !l.up) || null, runs: trimmed(runs(p, {}, []))};
    });
    const lines = [];
    for (const p of pieces) { const last = lines[lines.length - 1]; if (last && Math.abs(last[0].y - p.y) < 6) last.push(p); else lines.push([p]); }
    return {k: 'gloss', ...box(el), lines: lines.map(ps => ({pieces: ps})), lh: px(getComputedStyle(el).lineHeight), fs: px(getComputedStyle(el).fontSize)};
  };
  const shot = el => { el.setAttribute('data-shot', ++shots); return {k: 'pic', ...box(el), shot: shots, alt: el.getAttribute('aria-label') || ''}; };
  // ---- 나무
  const node = el => {
    const tag = el.tagName.toLowerCase(), cs = getComputedStyle(el), b = box(el);
    if (tag === 'svg' || tag === 'img') return shot(el);
    const kids = [...el.children].filter(c => shown(c));
    const flow = kids.filter(c => !isAbs(c)), abs = kids.filter(isAbs);
    if (!flow.length && abs.some(c => c.tagName.toLowerCase() === 'svg')) {
      const pic = shot(abs.find(c => c.tagName.toLowerCase() === 'svg'));
      return {k: 'float', ...b, pic, kids: abs.filter(c => c.tagName.toLowerCase() !== 'svg').map(node)};
    }
    const mixed = cs.display.includes('flex') && [...el.childNodes].some(n => n.nodeType === 3 && n.data.trim());          // 글과 조각이 섞인 가로줄은 한 줄 글
    if (mixed && cs.flexDirection.startsWith('column'))                                                                   // 세로로 놓인 것은 줄을 바꾼다
      return textNode(el, [...el.childNodes].filter(n => n.nodeType === 3 ? n.data.trim() : n.nodeType === 1 && !isAbs(n)).flatMap((n, k) => [...(k ? [{br: 1}] : []), ...runs({childNodes: [n]}, {}, [])]));
    if (mixed) return textNode(el, runs(el, {}, []));
    if (inlineOnly(el)) {
      if (el.querySelector('span[style*="position: relative"] > span[style*="position: absolute"]')) return gloss(el);
      return textNode(el, runs(el, {}, []));
    }
    if (!flow.length) return hasText(el) ? textNode(el, runs(el, {}, [])) : {k: 'rule', ...b};
    const rule = abs.find(c => !hasText(c) && c.getBoundingClientRect().height > 100 && px(getComputedStyle(c).borderLeftWidth) > 0);
    const extra = rule ? {vrule: [px(getComputedStyle(rule).borderLeftWidth), 'solid', hex(getComputedStyle(rule).borderLeftColor)]} : {};
    if (cs.display.includes('grid')) {
      const cols = cs.gridTemplateColumns.split(' ').map(px), rows = cs.gridTemplateRows.split(' ').map(px);
      const gapx = px(cs.columnGap), gapy = px(cs.rowGap);
      if (cols.length > 1) {
        const at = (list, gap, v) => { let p = 0; for (let k = 0; k < list.length; k++) { if (v < p + list[k] + gap / 2 + 0.5) return k; p += list[k] + gap; } return list.length - 1; };
        const x0 = b.x + b.pad[3] + (b.bd[3] ? b.bd[3][0] : 0), y0 = b.y + b.pad[0] + (b.bd[0] ? b.bd[0][0] : 0);
        const cells = flow.map(c => { const n = node(c), m = parseFloat(getComputedStyle(c).marginLeft) || 0; const L = n.x - Math.min(0, m) - x0;
          const c0 = at(cols, gapx, L + 1), c1 = Math.max(c0, at(cols, gapx, n.x + n.w - x0 - 1)), r0 = at(rows, gapy, n.y - y0 + 1), r1 = Math.max(r0, at(rows, gapy, n.y + n.h - y0 - 1));
          return {...n, c: c0, cs: c1 - c0 + 1, r: r0, rs: r1 - r0 + 1}; });
        return {k: 'grid', ...b, cols, rows, gapx, gapy, kids: cells, ...extra};
      }
    }
    if (cs.display.includes('flex') && cs.flexDirection.startsWith('row')) {
      const list = flow.map(node);
      const oneLine = list.every(n => n.y < list[0].y + Math.max(list[0].h, 8) - 1 || list[0].h < 3);
      if (oneLine) return {k: 'row', ...b, kids: list, ...extra};
      const lines = []; for (const n of list) { const last = lines[lines.length - 1]; if (last && n.y < last.y + last.h - 2) { last.kids.push(n); last.h = Math.max(last.h, n.y + n.h - last.y); } else lines.push({k: 'row', x: b.x, y: n.y, w: b.w, h: n.h, pad: [0, 0, 0, 0], bd: [null, null, null, null], bg: null, kids: [n]}); }
      return {k: 'stack', ...b, kids: lines};
    }
    // 세로로 쌓기: 글과 블록이 섞이면 이어진 글을 한 덩이로
    const out = []; let buf = [];
    const flush = () => {
      const list = trimmed(buf.flatMap(n => n.nodeType === 3 ? (n.data.trim() ? [{t: n.data.replace(/\s+/g, ' '), ...look(cs, {})}] : []) : (n.tagName === 'BR' ? [{br: 1}] : (() => { const h = document.createElement('span'); return runs({childNodes: [n]}, {}, []); })())));
      if (list.length) {
        const r = document.createRange(); r.setStartBefore(buf[0]); r.setEndAfter(buf[buf.length - 1]); const q = r.getBoundingClientRect();
        out.push({...textNode(el, list), x: b.x + b.pad[3], w: b.w - b.pad[1] - b.pad[3], y: px(q.top - O.top), h: px(q.height), pad: [0, 0, 0, 0], bd: [null, null, null, null], bg: null});
      }
      buf = [];
    };
    for (const n of el.childNodes) {
      if (n.nodeType === 3 || (n.nodeType === 1 && isInline(n) && !isAbs(n) && n.tagName.toLowerCase() !== 'svg' && inlineOnly(n) && (hasText(n) || n.querySelector('math') || n.tagName === 'BR') && shown(n) && !(flow.length === 1))) { buf.push(n); continue; }
      if (n.nodeType !== 1 || isAbs(n) || !shown(n)) continue;
      flush(); out.push(node(n));
    }
    flush();
    for (const c of abs) if (!rule || c !== rule) { const bg = box(c); if (!hasText(c) && (bg.bg || bg.bd.some(Boolean)) && c.getBoundingClientRect().height < 8 && c.closest('header')) out.push({k: 'rule', ...bg}); }
    return {k: 'stack', ...b, kids: out, ...extra};
  };
  const header = root.querySelector(':scope > header'), footer = root.querySelector(':scope > footer');
  const headNode = header ? node(header) : null;
  const band = header ? [...header.children].filter(c => isAbs(c)).map(box) : [];
  const body = [...root.children].filter(c => c !== header && c !== footer && shown(c) && !isAbs(c)).map(node);
  // ---- hwpx로 옮기지 못하는 꼴
  const odd = new Set();
  const ODD = {table: '표 태그(table)', ol: '목록(ol)', ul: '목록(ul)', input: '입력 칸', select: '입력 칸', textarea: '입력 칸', canvas: 'canvas', video: 'video', iframe: 'iframe'};
  for (const el of root.querySelectorAll('*')) {
    const tag = el.tagName.toLowerCase();
    if (el.closest('math') || (el.closest('svg') && tag !== 'svg') || !shown(el)) continue;
    if ((tag === 'svg' || tag === 'img') && !el.closest('[data-shot]') && !el.parentElement.closest('svg')) odd.add('글 사이의 그림(' + tag + ')');
    if (ODD[tag]) odd.add(ODD[tag]);
    const cs = getComputedStyle(el);
    if (cs.textDecorationLine.includes('line-through')) odd.add('취소선');
    if (cs.whiteSpace.startsWith('pre') && [...el.childNodes].some(n => n.nodeType === 3 && /\S\s*\n\s*\S/.test(n.data))) odd.add('줄바꿈을 지키는 글(pre)');
    for (const p of ['::before', '::after']) { const c = getComputedStyle(el, p).content; if (c !== 'none' && c !== 'normal' && c !== '""') odd.add('꾸밈 글자(' + p + ')'); }
  }
  const maths = [...root.querySelectorAll('math')].filter(m => !m.closest('footer') && shown(m)).length;
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let letters = '';
  for (let n = walk.nextNode(); n; n = walk.nextNode()) if (!n.parentElement.closest('svg, math, footer, script, style') && shown(n.parentElement)) letters += n.data + ' ';
  return {w: px(O.width), h: px(O.height), head: headNode, band, body, foot: footer ? node(footer) : null, letters, maths, odd: [...odd],
    headText: header ? header.textContent : '', headEnd: header ? px(header.getBoundingClientRect().bottom - O.top) : 0, footText: footer ? footer.textContent : ''};
}
"""


_DRIVER: dict[str, Any] = {}
DRIVER_DEAD = re.compile(r"Connection closed|driver")


def driver() -> Any:
    """프로그램 하나에 playwright 구동기는 하나만 켜고 모두 함께 쓴다(edge.py 포함). 둘째를 켜면
    'Sync API inside the asyncio loop'로 실패한다(리뷰 11-26). 프로그램이 끝날 때 끈다."""
    if "pw" not in _DRIVER:
        from playwright.sync_api import sync_playwright
        _DRIVER["pw"] = sync_playwright().start()
        if not _DRIVER.get("hooked"):
            atexit.register(stop_driver)
            _DRIVER["hooked"] = True
    return _DRIVER["pw"]


def stop_driver() -> None:
    pw = _DRIVER.pop("pw", None)
    _quiet(pw and pw.stop)


def _quiet(close: Any) -> None:
    """닫기만 한다. 이미 닫혔거나 죽은 것의 오류가 원래 오류를 가리지 않게 삼킨다."""
    try:
        if close:
            close()
    except Exception:  # noqa: BLE001 (이미 닫힌 브라우저·탭)
        pass


class Browser:
    """저장 내내 함께 쓰는 브라우저(11-26 시간 기록: 문서마다 두 번 켜고 끄고 글꼴을 새로 받느라 문서당 약 3.4초가 더 듦).
    처음 쓸 때 켜고, 문맥(context) 하나를 묶음 내내 쓴다. 문서마다 새 탭을 쓰고 닫는다.
    글꼴은 스킬 안 파일을 브라우저가 디스크에서 바로 읽는다(serve_fonts disk, 11-28 재 보니 문서당 0.46→0.34초).
    잠깐 실패면 reset(오류)로 브라우저를 끄고(구동기가 죽었으면 구동기도), 다음에 쓸 때 다시 켠다."""

    def __init__(self) -> None:
        self.browser: Any = None
        self.context: Any = None

    def __enter__(self) -> Browser:
        return self

    def __exit__(self, *_: object) -> None:
        self.reset()

    def tab(self) -> Any:
        if self.browser is None or not self.browser.is_connected():  # 밖에서 닫혔으면 한 번 실패하기 전에 새로 켠다
            self.reset()
            self.browser = launch(driver())
            self.context = self.browser.new_context(viewport={"width": 794, "height": 1123}, device_scale_factor=SHOT_SCALE)
            self.context.set_default_navigation_timeout(GOTO_MS)
            serve_fonts(self.context, disk=True)
        return self.context.new_page()

    def reset(self, error: BaseException | None = None) -> None:
        _quiet(self.context and self.context.close)
        _quiet(self.browser and self.browser.close)
        self.browser = self.context = None
        if error is not None and DRIVER_DEAD.search(str(error)):
            stop_driver()


def close_tab(tab: Any) -> None:
    _quiet(tab and tab.close)


def open_page(tab: Any, project: Path, name: str) -> None:
    tab.goto((project / name).resolve().as_uri())
    wait_fonts(tab)


def read_open_page(tab: Any, n: int, name: str, shots: Path) -> dict[str, Any]:
    """열린 쪽의 나무를 읽고 그래프를 그림 파일로 뜬다. 쪽 모양을 바꾸므로(얹힌 글 상자를 숨김) PDF를 뽑은 뒤에 부른다."""
    page = tab.evaluate(JS)
    files = {}
    for el in tab.query_selector_all("[data-shot]"):
        key = el.get_attribute("data-shot")
        # 선 그림 위에 얹힌 글 상자는 빼고 뜬다(글 상자는 한글 글상자로 따로 놓인다)
        el.evaluate("e => [...e.parentElement.children].forEach(c => { if (c !== e && getComputedStyle(c).position === 'absolute') c.style.visibility = 'hidden'; })")
        files[key] = shots / f"p{n + 1}_{key}.png"
        el.screenshot(path=str(files[key]), omit_background=True)
    return {**page, "name": name, "files": {k: str(v) for k, v in files.items()}}


def read_pages(project: Path, names: list[str], shots: Path, browser: Browser | None = None) -> list[dict[str, Any]]:
    """쪽마다 나무를 읽고 그래프를 그림 파일로 뜬다(shots 폴더, 나무의 shot 번호 → file)."""
    shots.mkdir(parents=True, exist_ok=True)
    own = browser is None
    browser = browser or Browser()
    tab = None
    try:
        tab = browser.tab()
        out = []
        for n, name in enumerate(names):
            open_page(tab, project, name)
            out.append(read_open_page(tab, n, name, shots))
        return out
    finally:
        close_tab(tab)
        if own:
            browser.reset()


READY = """async () => {
  const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  for (let k = 0; k < 3; k++) { document.body.offsetHeight; await document.fonts.ready; await frame(); }
  return [...document.fonts].filter(f => f.status === 'loaded').length;
}"""


GOTO_MS = 90_000          # 쪽 하나를 여는 데 기다리는 시간(브라우저 기본 30초는 메모리가 빠듯하면 넘김, 11-26)
FAILED = "() => [...new Set([...document.fonts].filter(f => f.status === 'error').map(f => f.family))]"

# 쪽은 Google Fonts를 가리키지만(앱 화면에서 열어도 보이게), 쪽을 그리는 브라우저는 그 요청을 가로채 스킬 안의 글꼴을 준다.
# 인터넷이 막힌 곳(데스크톱 앱의 기본 허용 사이트)에서도 같은 모양이 나온다(사용자 11-28 "글꼴 스킬 안에 넣는 걸로 해").
FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"
FONT_HOST = "https://fonts.gstatic.com/exam-prep/"
FONT_FACES = (            # 글꼴 이름, 꼴, 굵기, 파일 (tools/make_fonts.py가 만듦)
    ("Noto Sans KR", "normal", "100 900", "NotoSansKR.woff2"),
    ("Noto Serif KR", "normal", "200 900", "NotoSerifKR.woff2"),
    ("STIX Two Math", "normal", "400", "STIXTwoMath.woff2"),
    ("Tinos", "normal", "400", "Tinos-Regular.woff2"),
    ("Tinos", "normal", "700", "Tinos-Bold.woff2"),
    ("Tinos", "italic", "400", "Tinos-Italic.woff2"),
)
OPEN_TO_PAGE = {"Access-Control-Allow-Origin": "*"}      # file:// 쪽(출처 없음)도 글꼴을 쓰게


def font_css(disk: bool = False) -> str:
    """disk: 글꼴 주소를 file:// 로(브라우저가 디스크에서 바로 읽어 빠름, file:// 로 연 쪽에서만 됨. set_content 탭은 막힘)."""
    where = (lambda file: (FONT_DIR / file).resolve().as_uri()) if disk else (lambda file: FONT_HOST + file)
    return "\n".join(f"@font-face{{font-family:'{family}';font-style:{style};font-weight:{weight};font-display:swap;"
                     f"src:url({where(file)}) format('woff2')}}" for family, style, weight, file in FONT_FACES)


def missing_fonts() -> list[str]:
    return [file for *_, file in FONT_FACES if not (FONT_DIR / file).is_file()]


def serve_fonts(target: Any, disk: bool = False) -> Any:
    """탭이나 문맥(context)의 Google Fonts 요청을 스킬 안 글꼴로 바꿔 준다. 인터넷에는 나가지 않는다.
    disk=True는 쪽을 file:// 로 여는 곳(저장, 쪽 검사)에 쓴다. 글을 바로 넣는 탭(edge.py의 set_content)은 기본값."""
    files = {file for *_, file in FONT_FACES}

    def css(route: Any) -> None:
        route.fulfill(status=200, content_type="text/css", body=font_css(disk), headers=OPEN_TO_PAGE)

    def font(route: Any) -> None:
        name = route.request.url.split("?")[0].rsplit("/", 1)[-1]
        if name in files and (FONT_DIR / name).is_file():
            route.fulfill(status=200, path=str(FONT_DIR / name), content_type="font/woff2", headers=OPEN_TO_PAGE)
        else:
            route.abort()

    target.route("https://fonts.googleapis.com/**", css)
    target.route("https://fonts.gstatic.com/**", font)
    return target


def wait_fonts(tab: Any) -> None:
    """글꼴을 다 불러올 때까지 기다린다. 못 불러온 글꼴이 있으면 높이와 모양이 틀리므로 멈춘다."""
    loaded, failed = tab.evaluate(READY), tab.evaluate(FAILED)
    if not loaded or failed:
        lost = missing_fonts()
        raise RuntimeError("글꼴을 불러오지 못함(" + (f"스킬의 assets/fonts에 없음: {', '.join(lost)}" if lost
                                                    else f"{', '.join(failed) or '쪽의 글꼴 연결'} 확인") + ")")


SYSTEM_BROWSERS = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "microsoft-edge")


def browser_kinds() -> list[dict[str, str]]:
    """열어 볼 브라우저 차례: 엣지, 크롬, playwright가 내려받은 크로미엄, 그다음 시스템에 깔린 것(claude.ai 같은 리눅스)."""
    import shutil
    kinds: list[dict[str, str]] = [{"channel": "msedge"}, {"channel": "chrome"}, {}]
    for name in SYSTEM_BROWSERS:
        exe = shutil.which(name)
        if exe and {"executable_path": exe} not in kinds:
            kinds.append({"executable_path": exe})
    return kinds


def launch(pw: Any) -> Any:
    """이 PC에 있는 브라우저(엣지, 크롬, 내려받은 크로미엄, 시스템 크로미엄) 가운데 먼저 열리는 것."""
    errors = []
    for kind in browser_kinds():
        try:
            return pw.chromium.launch(**kind)
        except Exception as e:  # noqa: BLE001 (브라우저마다 다른 오류)
            errors.append(f"{kind or '크로미엄'}: {type(e).__name__}")
    raise RuntimeError("브라우저를 열 수 없음(엣지나 크롬을 설치하거나 'playwright install chromium'): " + ", ".join(errors))


def board_rows(project: Path) -> list[list[str]]:
    """캔버스에 놓인 줄(지문·문항)마다 쪽 파일 이름."""
    boards = json.loads((project / "canvas.json").read_text(encoding="utf-8"))["boards"]
    return [sorted((n for n in boards if boards[n]["y"] == y), key=lambda n: boards[n]["x"]) for y in sorted({b["y"] for b in boards.values()})]
