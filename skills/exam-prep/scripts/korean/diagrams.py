"""국어 분석의 도식: 인물 관계도, 이어지는 과정(구조도), 나무꼴 짜임. 색만으로 뜻을 나누지 않는다."""
from __future__ import annotations

from parts import ACC_SOFT, ACC_TEXT, ACC_TINT, FS_CAP, FS_TEXT, GRAY, INK, LINE, MAIN, MAIN_SOFT, MAIN_TINT, RADIUS, esc

WIDTH = 714                 # 쪽 안 너비
BOX_W, BOX_H = 148, 50      # 인물 칸
ROW_H = 124                 # 인물 칸 줄 간격
COLS = 4


def _center(col: float, row: float) -> tuple[float, float]:
    step = (WIDTH - BOX_W) / (COLS - 1)
    return col * step + BOX_W / 2, row * ROW_H + BOX_H / 2


def _edge(cx: float, cy: float, tx: float, ty: float) -> tuple[float, float]:
    """칸 가운데에서 상대 쪽으로 갈 때 칸 테두리와 만나는 점."""
    dx, dy = tx - cx, ty - cy
    scale = min((BOX_W / 2 + 3) / abs(dx) if dx else 9e9, (BOX_H / 2 + 3) / abs(dy) if dy else 9e9)
    return cx + dx * scale, cy + dy * scale


def relation(d: dict) -> str:
    """인물 관계도. d = {people: [{id, name, desc, col(0~3), row, main?}], links: [{a, b, label, both?}]}.
    칸은 4열 격자에 놓고, 화살표 가운데에 관계 말을 흰 바탕으로 얹는다."""
    people = {x["id"]: x for x in d["people"]}
    rows = max(x["row"] for x in d["people"])
    height = rows * ROW_H + BOX_H
    lines, labels = "", ""
    for k in d["links"]:
        (ax, ay), (bx, by) = (_center(people[k[s]]["col"], people[k[s]]["row"]) for s in ("a", "b"))
        x1, y1 = _edge(ax, ay, bx, by)
        x2, y2 = _edge(bx, by, ax, ay)
        start = 'marker-start="url(#arrow)"' if k.get("both") else ""
        lines += (f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{INK}" stroke-width="1.2" {start} '
                  f'marker-end="url(#arrow)"></line>')
        t = k.get("at", 0.5)
        labels += (f'<span style="position: absolute; left: {x1 + (x2 - x1) * t:.0f}px; top: {y1 + (y2 - y1) * t:.0f}px; '
                   f'transform: translate(-50%, -50%); background: #FFFFFF; padding: 0 5px; font-size: {FS_CAP}px; color: {ACC_TEXT}; '
                   f'font-weight: 700; white-space: nowrap; line-height: 1.4">{esc(k["label"])}</span>')
    boxes = ""
    for x in d["people"]:
        cx, cy = _center(x["col"], x["row"])
        fill, edge = (ACC_TINT, ACC_SOFT) if x.get("main") else (MAIN_TINT, MAIN_SOFT)
        boxes += (f'<div style="position: absolute; left: {cx - BOX_W / 2:.0f}px; top: {cy - BOX_H / 2:.0f}px; width: {BOX_W}px; '
                  f'height: {BOX_H}px; box-sizing: border-box; border: {2 if x.get("main") else 1}px solid {edge}; background: {fill}; '
                  f'border-radius: {RADIUS}px; display: flex; flex-direction: column; align-items: center; justify-content: center; '
                  f'line-height: 1.35; text-align: center"><b style="font-size: {FS_TEXT}px; color: {MAIN}">{esc(x["name"])}</b>'
                  f'<span style="font-size: {FS_CAP}px; color: {GRAY}">{esc(x["desc"])}</span></div>')
    marker = (f'<defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
              f'<path d="M0 0L8 4L0 8z" fill="{INK}"></path></marker></defs>')
    return (f'<div style="position: relative; height: {height}px; margin: 4px 0 8px"><svg width="{WIDTH}" height="{height}" '
            f'style="position: absolute; left: 0; top: 0" aria-hidden="true">{marker}{lines}</svg>{boxes}{labels}</div>')


def chain(d: dict) -> str:
    """이어지는 과정. d = {nodes: [{t, d}], arrows: [말(없으면 빈 글), …]} — 한 줄에 최대 4칸, 넘으면 다음 줄."""
    per = d.get("per", 4)
    out = ""
    for s in range(0, len(d["nodes"]), per):
        group = d["nodes"][s:s + per]
        cells = ""
        for k, n in enumerate(group):
            if k:
                cells += (f'<div style="flex: none; width: 58px; display: flex; flex-direction: column; align-items: center; '
                          f'justify-content: center; font-size: {FS_CAP}px; color: {ACC_TEXT}; font-weight: 700; line-height: 1.3; '
                          f'text-align: center"><span>{esc(d["arrows"][s + k - 1])}</span><span style="font-size: 16px; line-height: 1">→</span></div>')
            cells += (f'<div style="flex: 1; min-width: 0; border: 1px solid {MAIN_SOFT}; border-top: 2px solid {MAIN}; padding: 6px 8px; '
                      f'line-height: 1.45; word-break: keep-all"><b style="display: block; font-size: {FS_TEXT}px; color: {MAIN}; text-align: center">{esc(n["t"])}</b>'
                      f'<span style="display: block; font-size: {FS_TEXT}px; text-align: center">{esc(n["d"])}</span></div>')
        pad = "".join('<div style="flex: none; width: 58px"></div><div style="flex: 1"></div>' for _ in range(per - len(group)))
        out += f'<div style="display: flex; align-items: stretch; margin-bottom: 10px">{cells}{pad}</div>'
    return out


def tree(d: dict) -> str:
    """나무꼴 짜임. d = {root, branches: [{t, d, items: [..]}]} — 뿌리 아래 갈래를 나란히."""
    n = len(d["branches"])
    cols = "".join(
        f'<div style="border: 1px solid {MAIN_SOFT}; border-top: 2px solid {MAIN}"><div style="background: {MAIN_TINT}; padding: 5px 8px; '
        f'text-align: center; font-weight: 700; color: {MAIN}">{esc(b["t"])}</div>'
        + (f'<div style="padding: 5px 8px 0; text-align: center; color: {GRAY}; font-size: {FS_CAP}px">{esc(b["d"])}</div>' if b.get("d") else "")
        + '<div style="padding: 4px 0">' + "".join(f'<div style="padding: 3px 10px; text-align: center">{esc(x)}</div>' for x in b["items"])
        + "</div></div>" for b in d["branches"])
    half = 100 / n / 2
    return (f'<div style="font-size: {FS_TEXT}px; line-height: 1.5"><div style="width: 320px; margin: 0 auto; border: 2px solid {ACC_SOFT}; '
            f'background: {ACC_TINT}; border-radius: {RADIUS}px; padding: 6px 10px; text-align: center; font-weight: 700; color: {ACC_TEXT}">'
            f'{esc(d["root"])}</div><div style="width: 0; height: 12px; border-left: 1.5px solid {LINE}; margin: 0 auto"></div>'
            f'<div style="height: 10px; margin: 0 {half:.2f}%; border: 1.5px solid {LINE}; border-bottom: 0"></div>'
            f'<div style="display: grid; grid-template-columns: repeat({n}, 1fr); gap: 12px">{cols}</div></div>')


KINDS = {"relation": relation, "chain": chain, "tree": tree}
