"""줄바꿈 다듬기: 마지막 줄에 몇 글자만 남는 '외톨이 줄'을 없앤다.

사용자 2026-11-25 "줄바꿈이 어색하게 안되게"(예: "… 개인의 표현도 / 듦"). 브라우저로 실제 줄을 재어
  1) 자간을 눈에 안 띄게 조금 줄여 앞줄에 올려붙이고,
  2) 안 되면 앞 낱말을 함께 내려 마지막 줄을 채운다(가운데 글은 줄 길이를 고르게).
  3) 양쪽 정렬로 낱말 사이가 크게 벌어지는 좁은 글은 왼쪽에 맞춘다.
원문처럼 글자 단위로 끊는 글(word-break: break-all)은 끝줄이 두 글자 이하일 때만 다듬는다.
"""
from __future__ import annotations

import re

import edge

MIN_SOURCE_TAIL = 3         # 원문(글자 단위)의 마지막 줄
LOOSE = 0.82                # 양쪽 정렬을 풀었을 때 줄이 이보다 짧으면 벌어진 줄
MIN_TAIL = 6                # 마지막 줄에 있어야 할 글자 수(문장 부호 빼고)
WIDE = 500                  # 이보다 넓은 글은 낱말 단위로 끊어도 낱말 사이가 벌어지지 않는다(px)
SQUEEZE = (0.1, 0.2, 0.3, 0.4, 0.5)          # 줄여 볼 자간(px). 13px 글자에서 많아야 4%

JS = r"""
([minTail, squeeze, wide, sourceTail, loose]) => {
  const letters = t => (t.match(/[\p{L}\p{N}]/gu) || []).length;
  const inline = e => getComputedStyle(e).display.startsWith('inline');
  const isText = el => {
    if (el.closest('svg') || el.closest('[data-lines]') || el.querySelector('math, [style*="position: absolute"]')) return false;
    const cs = getComputedStyle(el);
    if (cs.display === 'inline' || cs.display === 'contents' || cs.whiteSpace === 'nowrap') return false;
    if (cs.display.includes('flex') || cs.display.includes('grid')) return false;
    if (![...el.childNodes].some(n => n.nodeType === 3 && n.data.trim()) && ![...el.children].every(inline)) return false;
    return letters(el.textContent) > minTail && [...el.children].every(c => inline(c) || c.tagName === 'BR') && !el.querySelector('br');
  };
  // 줄 수와, 마지막 줄에서 줄바꿈 없는 꼬리표([1문단 2])를 뺀 글자 수
  const look = el => {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let count = 0, bottom = -1e9, tail = 0, left = 0, right = 0, words = ''; const widths = [];
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const host = n.parentElement;
      const tag = host !== el && getComputedStyle(host).whiteSpace === 'nowrap' && !host.closest('[data-tail]');
      for (let i = 0; i < n.length; i++) {
        const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1);
        const q = r.getBoundingClientRect();
        if (!n.data[i].trim()) { words += ' '; continue; }
        if (!q.width) continue;
        if (q.top >= bottom - 5) { if (count) widths.push(right - left); count++; tail = 0; words = ''; bottom = q.bottom; left = q.left; } else bottom = Math.max(bottom, q.bottom);
        right = q.right;
        words += n.data[i];
        if (!tag) tail += letters(n.data[i]);
      }
    }
    return {count, tail, widths, single: /^[A-Za-z'’.,;:!?"”-]+$/.test(words.trim())};          // widths: 마지막 줄을 뺀 줄 너비
  };
  const css = (el, more) => { const old = el.getAttribute('style') || ''; el.setAttribute('style', old ? old.replace(/;\s*$/, '') + '; ' + more : more); };
  const lastText = el => {           // 꼬리표를 뺀 마지막 글 마디
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let last = null;
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const tag = n.parentElement !== el && getComputedStyle(n.parentElement).whiteSpace === 'nowrap';
      if (n.data.trim() && !tag) last = n;
    }
    return last;
  };
  const report = {squeezed: 0, bound: 0, left: []};
  // 넓은 글은 낱말 단위로(줄이 늘지 않을 때만), 닫는 따옴표 뒤 조사('그' / 는)는 갈라지지 않게
  for (const el of document.querySelectorAll('.m *')) {
    if (!isText(el) || look(el).count < 2) continue;
    const cs = getComputedStyle(el);
    if (cs.textAlign === 'justify' && cs.wordBreak !== 'break-all' && el.clientWidth < wide) {
      const was = el.getAttribute('style');
      css(el, 'text-align: left');
      if (Math.min(...look(el).widths) >= loose * el.clientWidth) was === null ? el.removeAttribute('style') : el.setAttribute('style', was);
    }
    if (cs.textAlign === 'justify' && cs.wordBreak === 'normal' && el.clientWidth >= wide) {
      const was = el.getAttribute('style'), n = look(el).count;
      css(el, 'word-break: keep-all');
      if (look(el).count > n) was === null ? el.removeAttribute('style') : el.setAttribute('style', was);
    }
    if (getComputedStyle(el).wordBreak !== 'keep-all') continue;
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), nodes = [];
    for (let n = walker.nextNode(); n; n = walker.nextNode()) if (!n.parentElement.closest('[data-tail]')) nodes.push(n);
    const texts = nodes.map(n => n.data), rows = look(el).count;
    for (const n of nodes) n.data = n.data.replace(/([’”])(?=[가-힣])/g, '$1\u2060');          // 붙임표(보이지 않음)
    if (look(el).count > rows) nodes.forEach((n, k) => { n.data = texts[k]; });
  }
  for (const el of document.querySelectorAll('.m *')) {
    if (!isText(el)) continue;
    const source = getComputedStyle(el).wordBreak === 'break-all', least = source ? sourceTail : minTail;
    const lonely = s => s.count > 1 && (s.single || s.tail > 0 && s.tail < least);          // single: 영어 한 낱말만 남은 줄
    const before = look(el);
    if (!lonely(before)) continue;
    const style = el.getAttribute('style');
    const undo = () => style === null ? el.removeAttribute('style') : el.setAttribute('style', style);
    let done = false;
    for (const s of squeeze) {
      css(el, `letter-spacing: -${s}px`);
      const now = look(el);
      if (now.count < before.count && !lonely(now)) { done = true; report.squeezed++; break; }
      undo();
    }
    if (done) continue;
    if (['center', '-webkit-center'].includes(getComputedStyle(el).textAlign)) {
      css(el, 'text-wrap: balance');
      if (!lonely(look(el))) { report.bound++; continue; }
      undo();
    }
    const now0 = getComputedStyle(el);
    if (now0.textAlign === 'justify' && !source && el.clientWidth < wide) {          // 좁은 글에서 낱말을 내리면 앞줄이 벌어지므로 왼쪽에 맞춘다
      css(el, 'text-align: left; word-break: keep-all');
      const now = look(el);
      if (now.count > before.count) undo(); else if (!lonely(now)) { report.bound++; continue; }
    }
    const html = el.innerHTML, box = el.getBoundingClientRect().width;
    const inner = box - parseFloat(now0.paddingLeft) - parseFloat(now0.paddingRight);
    let best = null;                  // 글자 수를 다 채우지 못하면 가장 많이 채운 꼴
    for (let words = 1; words <= (source ? 1 : 4) && !done; words++) {
      const node = lastText(el); if (!node) break;
      const text = node.data.replace(/\s+$/, ''), gap = node.data.slice(text.length);
      let at = text.length; for (let k = 0; k < words; k++) at = text.lastIndexOf(' ', at - 1);
      if (at < -1) at = -1;
      const span = document.createElement('span');
      span.setAttribute('data-tail', '1'); span.setAttribute('style', 'white-space: nowrap'); span.textContent = text.slice(at + 1);
      node.replaceWith(document.createTextNode(text.slice(0, at + 1)), span, document.createTextNode(gap));
      const now = look(el);
      const fits = span.getBoundingClientRect().width <= inner + 0.5 && el.getBoundingClientRect().width <= box + 0.5 && now.count <= before.count;
      if (fits && !lonely(now)) { done = true; report.bound++; }
      else { if (fits && now.tail > (best ? best.tail : before.tail)) best = {tail: now.tail, html: el.innerHTML}; el.innerHTML = html; }
      if (at < 0) break;
    }
    if (!done && getComputedStyle(el).textAlign !== 'justify') {          // 꾸밈이 걸린 끝말 등 묶을 수 없으면 줄 길이를 고르게
      css(el, 'text-wrap: balance');
      const now = look(el);
      if (!lonely(now) && now.count <= before.count) { done = true; report.bound++; } else undo();
    }
    if (!done && best) { el.innerHTML = best.html; report.bound++; }
    else if (!done) report.left.push(el.textContent.trim().slice(0, 60));
  }
  return {html: [...document.querySelectorAll('.m')].map(e => e.innerHTML), report};
}
"""


def fit(blocks: list[str], width: float, fonts: str, flow: str) -> list[str]:
    """외톨이 줄을 없앤 새 조각들. width: 조각이 놓일 너비, flow: 쪽과 같은 정렬 꼴."""
    if not any(re.sub(r"<[^>]*>", "", b).strip() for b in blocks):
        return blocks                              # 글자가 없으면 글꼴을 기다릴 것도 없다
    body = "".join(f'<div class="m" style="width: {width:.0f}px; display: flow-root">{b}</div>' for b in blocks)
    tab = edge.open_doc(f'<!doctype html><html><head><meta charset="utf-8">{fonts}</head><body style="margin: 0; '
                        f"font-family: 'Noto Sans KR', 'Malgun Gothic', sans-serif; {flow}; overflow-wrap: break-word\">{body}</body></html>")
    edge.wait_fonts(tab)
    return tab.evaluate(JS, [MIN_TAIL, list(SQUEEZE), WIDE, MIN_SOURCE_TAIL, LOOSE])["html"]


if __name__ == "__main__":                       # 다 만든 쪽에 남은 외톨이 줄 찾기: python lines.py <쪽 파일…>
    import sys
    from pathlib import Path

    from playwright.sync_api import sync_playwright
    sys.stdout.reconfigure(encoding="utf-8")
    with sync_playwright() as pw:
        page = edge.serve_fonts(edge.launch(pw).new_page(viewport={"width": 794, "height": 1123}), disk=True)
        for name in sys.argv[1:]:
            page.goto(Path(name).resolve().as_uri())
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(200)
            page.evaluate("() => (document.querySelector('x-dc > div') || document.body.firstElementChild).classList.add('m')")
            got = page.evaluate(JS, [MIN_TAIL, list(SQUEEZE), WIDE, MIN_SOURCE_TAIL, LOOSE])["report"]
            if got["squeezed"] or got["bound"] or got["left"]:
                print(Path(name).name, "올려붙일 곳", got["squeezed"], "내릴 곳", got["bound"], "못 고침", got["left"])
