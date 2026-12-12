"""두 단 흘리기: 왼쪽 단을 쪽 아래까지 먼저 채우고 다음 단으로 넘긴다(줄 단위로 자름).

CSS 자동 단 나눔은 두 단 길이를 고르게 맞춰 아래에 빈 자리가 생기므로 쓰지 않는다
(2026-11-25 사용자: "아래에 공간이 남았지만 옆으로 넘어가버림. 깔끔하게 영역을 사용해").
브라우저(Edge)로 실제 줄 위치를 재어 자른다.
"""
from __future__ import annotations

from typing import NamedTuple

import edge


class Piece(NamedTuple):
    html: str
    splittable: bool          # 줄 단위로 잘라도 되는 글(원문 문단)
    keep: bool = False        # 다음 조각과 붙여 둔다(세트 머리·(가) 표지가 단 끝에 혼자 남지 않게)


class Column(NamedTuple):
    htmls: list[str]
    used: float


MIN_SPLIT_LINES = 2           # 잘릴 때 앞 단에 남기고 뒤 단으로 넘길 최소 줄 수
MIN_AFTER_HEAD = 4            # 세트 머리·(가) 표지 바로 뒤 글이 잘릴 때 앞 단에 남길 최소 줄 수(머리 아래 두 줄만 남지 않게, 12-12 리뷰)

JS = r"""
([pieces, colH, minLines, plainBonus, tailBonus, minAfterHead]) => {
  const host = document.querySelector('#host');
  const fresh = () => { host.innerHTML = ''; };
  const place = html => { const d = document.createElement('div'); d.style.display = 'flow-root'; d.innerHTML = html; host.appendChild(d); return d; };
  const height = () => host.getBoundingClientRect().height;
  const cols = []; let cur = [], keeps = [];
  const close = () => { cols.push({htmls: cur, used: height()}); cur = []; keeps = []; fresh(); };
  // 글 요소 el을 limit(px) 아래로 넘는 줄에서 둘로 나눈다
  const split = (el, limit, need) => {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); const pos = [];
    for (let n = walker.nextNode(); n; n = walker.nextNode()) for (let i = 0; i < n.length; i++) pos.push([n, i]);
    const bottom = k => { const r = document.createRange(); r.setStart(pos[k][0], pos[k][1]); r.setEnd(pos[k][0], pos[k][1] + 1);
      const q = r.getClientRects(); return q.length ? q[q.length - 1].bottom : -1; };
    const tops = new Set(); let cut = -1;
    for (let k = 0; k < pos.length; k++) { const b = bottom(k); if (b < 0) continue; if (b > limit) break; tops.add(Math.round(b)); cut = k; }
    if (cut < 0 || tops.size < need || cut >= pos.length - 1) return null;
    const after = new Set(); for (let k = cut + 1; k < pos.length; k++) { const b = bottom(k); if (b >= 0) after.add(Math.round(b)); }
    if (after.size < minLines) {                       // 뒤 단에 한 줄만 넘어가면 앞 단에서 한 줄을 더 보낸다
      const last = Math.max(...tops); if (tops.size - 1 < need) return null;
      while (cut >= 0 && (bottom(cut) < 0 || Math.round(bottom(cut)) >= last)) cut--;
    }
    const a = document.createRange(); a.setStart(el, 0); a.setEnd(pos[cut][0], pos[cut][1] + 1);
    const z = document.createRange(); z.setStart(pos[cut][0], pos[cut][1] + 1); z.setEnd(el, el.childNodes.length);
    const one = el.cloneNode(false), two = el.cloneNode(false);
    one.appendChild(a.cloneContents()); two.appendChild(z.cloneContents());
    one.style.textAlignLast = 'justify'; two.style.textIndent = '0'; two.style.marginTop = '0';
    // 잘린 앞 조각은 단 끝, 뒤 조각은 단 머리: 그 사이의 여백·선은 없다. 표시(data-cut-a/b)로 열린 상자를 그린다
    one.style.marginBottom = '0'; one.style.paddingBottom = '0'; one.style.borderBottom = 'none'; one.setAttribute('data-cut-a', '');
    two.style.paddingTop = '0'; two.style.borderTop = 'none'; two.setAttribute('data-cut-b', '');
    return [one.outerHTML, two.outerHTML];
  };
  fresh();
  const queue = pieces.map(p => ({...p}));
  while (queue.length) {
    const p = queue.shift();
    const box = place(p.html);
    const isItem = p.html.startsWith('<section data-item');          // 문항: 아래 여백은 단 끝에서 보이지 않는다
    const onlyItems = isItem && cur.every(h => h.startsWith('<section data-item'));
    const room = colH + (onlyItems ? plainBonus : 0) + (isItem ? tailBonus : 0);
    if (height() <= room + 0.5) { cur.push(p.html); keeps.push(!!p.keep); continue; }
    if (p.splittable) {
      const el = box.querySelector('[data-flow]') || box.firstElementChild;
      const limit = host.getBoundingClientRect().top + colH + 0.5;
      const two = split(el, limit, keeps.length && keeps[keeps.length - 1] ? Math.max(minLines, minAfterHead) : minLines);
      if (two) { box.remove(); cur.push(two[0]); place(two[0]); close(); queue.unshift({html: two[1], splittable: true}); continue; }
    }
    box.remove();
    if (!cur.length) { cur.push(p.html); place(p.html); close(); continue; }
    const carried = [];                                // 붙여 둘 조각(keep)은 다음 단으로 함께 넘긴다
    while (cur.length > 1 && keeps[keeps.length - 1]) { carried.unshift({html: cur.pop(), splittable: false, keep: true}); keeps.pop(); host.lastChild.remove(); }
    close(); queue.unshift(p); queue.unshift(...carried);
  }
  if (cur.length) close();
  return cols;
}
"""


def flow(pieces: list[Piece], col_w: float, col_h: float, fonts: str, plain_bonus: float = 0, tail_bonus: float = 0) -> list[Column]:
    """조각들을 단에 차례로 채운다. splittable 조각은 줄에서 잘라 다음 단으로 잇는다.

    plain_bonus: 문항만 있는 단에서 더 쓸 수 있는 높이, tail_bonus: 단 끝 문항의 보이지 않는 아래 여백."""
    if not pieces:
        return []
    doc = (f'<!doctype html><html><head><meta charset="utf-8">{fonts}</head><body style="margin: 0; '
           f"font-family: 'Noto Sans KR', 'Malgun Gothic', sans-serif; word-break: keep-all; overflow-wrap: break-word\">"
           f'<div id="host" style="width: {col_w:.0f}px; display: flow-root"></div></body></html>')
    tab = edge.open_doc(doc)
    # 글꼴을 먼저 불러 두어야 줄 위치가 맞는다
    tab.evaluate("(h) => { document.querySelector('#host').innerHTML = h; }", "".join(p.html for p in pieces))
    edge.wait_fonts(tab)
    got = tab.evaluate(JS, [[p._asdict() for p in pieces], col_h, MIN_SPLIT_LINES, plain_bonus, tail_bonus, MIN_AFTER_HEAD])
    return [Column(c["htmls"], c["used"]) for c in got]
