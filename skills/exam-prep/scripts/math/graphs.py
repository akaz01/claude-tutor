"""함수 그래프를 SVG로 그린다(시험지 꼴 · 풀이 표시 꼴). 글자는 모두 SVG 글자라 흑백에서도 또렷하다."""
from __future__ import annotations

import math
import re
from typing import NamedTuple

from parts import ACC, ACC_TEXT, INK, MAIN, esc

FONT = "Tinos, 'Times New Roman', 'Noto Serif KR', serif"
SAMPLES = 240
PIECE = re.compile(r"_(?:\{([^{}]+)\}|([0-9]+|[A-Za-z]))|([A-Za-z]+)")          # 아래 글자(a_3, a_{n+1}) 또는 로마자
COLORS = {"main": MAIN, "acc": ACC_TEXT}


class View(NamedTuple):
    """그래프 창: 실제 좌표 범위와 그림 크기(px)."""
    x0: float
    x1: float
    y0: float
    y1: float
    w: int
    h: int

    def to_px(self, x: float, y: float) -> tuple[float, float]:
        return (x - self.x0) / (self.x1 - self.x0) * self.w, (self.y1 - y) / (self.y1 - self.y0) * self.h


FUNCS = {"log": lambda p: (lambda x: math.log(x - p["h"]) / math.log(p["a"]) + p["k"] if x > p["h"] else None),
         "line": lambda p: (lambda x: p["m"] * x + p["n"]),
         "exp": lambda p: (lambda x: p["a"] ** (x - p["h"]) + p["k"]),
         "poly": lambda p: (lambda x: sum(c * x ** k for k, c in enumerate(p["c"])))}           # c: 상수항부터 차례로


def text(px: float, py: float, t: str, color: str = INK, style: str = "", size: int = 14, lettered: bool = False) -> str:
    """lettered: 로마자만 기울임(괄호와 등호는 곧게)."""
    def slanted(s: str) -> str:
        """로마자는 기울이고 나머지는 글자 그대로(꼴을 먼저 나눈 뒤 조각마다 이스케이프)."""
        return "".join(f'<tspan font-style="italic">{esc(x)}</tspan>' if lettered and x.isascii() and x.isalpha() else esc(x) for x in re.split(r"([A-Za-z])", s) if x)

    body, at = "", 0
    t = t.replace("'", "′")
    for m in PIECE.finditer(t):
        low = m[1] or m[2]
        body += esc(t[at:m.start()]) + (f'<tspan dy="4" font-size="{size - 4}">{slanted(low)}</tspan><tspan dy="-4">\u200b</tspan>' if low else slanted(m[3]))
        at = m.end()
    body += esc(t[at:])
    return (f'<text x="{px:.1f}" y="{py:.1f}" style="font-family: {FONT}; font-size: {size}px; {style}" fill="{color}" '
            f'paint-order="stroke" stroke="#FFFFFF" stroke-width="3" stroke-linejoin="round" text-anchor="middle" dominant-baseline="central">{body}</text>')


def curve(v: View, spec: dict) -> str:
    """보이는 범위 안의 점만 이어 그린다."""
    f = FUNCS[spec["kind"]](spec)
    lo, hi = spec.get("from", v.x0), spec.get("to", v.x1)
    runs: list[list[str]] = [[]]
    for i in range(SAMPLES + 1):
        x = lo + (hi - lo) * (i / SAMPLES) ** spec.get("ease", 1)
        y = f(x)
        if y is None or not v.y0 <= y <= v.y1:
            runs = runs if not runs[-1] else [*runs, []]
            continue
        px, py = v.to_px(x, y)
        runs[-1].append(f"{px:.1f},{py:.1f}")
    dash = ' stroke-dasharray="5 4"' if spec.get("dash") else ""
    color = COLORS.get(spec.get("color", ""), INK)
    return "".join(f'<polyline points="{" ".join(r)}" fill="none" stroke="{color}" stroke-width="{spec.get("width", 1.3)}"{dash}>'
                   f'</polyline>' for r in runs if len(r) > 1)


def axes(v: View, origin: tuple[float, float] = (9, 11), names: tuple[str, str] = ("x", "y")) -> str:
    """origin: 원점 글자 O의 자리(px), names: 가로축과 세로축 이름."""
    ox, oy = v.to_px(0, 0)
    x_end = f"{v.w - 8},{oy - 3.5:.1f} {v.w},{oy:.1f} {v.w - 8},{oy + 3.5:.1f}"
    y_end = f"{ox - 3.5:.1f},8 {ox:.1f},0 {ox + 3.5:.1f},8"
    return (f'<line x1="0" y1="{oy:.1f}" x2="{v.w}" y2="{oy:.1f}" stroke="{INK}" stroke-width="0.9"></line>'
            f'<line x1="{ox:.1f}" y1="{v.h}" x2="{ox:.1f}" y2="0" stroke="{INK}" stroke-width="0.9"></line>'
            f'<polygon points="{x_end}" fill="{INK}"></polygon><polygon points="{y_end}" fill="{INK}"></polygon>'
            + text(ox + origin[0], oy + origin[1], "O", size=13) + text(v.w - 6, oy + 13, names[0], lettered=True)
            + text(ox - 11, 8, names[1], lettered=True))


def arrow(v: View, a: dict) -> str:
    (x1, y1), (x2, y2) = v.to_px(*a["from"]), v.to_px(*a["to"])
    line = (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{MAIN}" stroke-width="2.2" '
            f'marker-end="url(#shift)"></line>')
    return line + (text(*v.to_px(a["lx"], a["ly"]), a["t"], MAIN, "font-weight: 700", 13) if a.get("t") else "")


def point(v: View, p: dict) -> str:
    cx, cy = v.to_px(p["x"], p["y"])
    color = COLORS.get(p.get("color", ""), INK)
    fill = f'fill="#FFFFFF" stroke="{color}" stroke-width="1.3"' if p.get("open") else f'fill="{color}"'          # open: 빠진 점
    dot = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3" {fill}></circle>' if p.get("dot", True) else ""
    return dot + (text(cx + p["dx"], cy + p["dy"], p["name"], color) if p.get("name") else "")


def graph(d: dict) -> str:
    """d = {alt, view:[x0,x1,y0,y1,w,h], curves:[…], points:[{x,y,name,dx,dy,color,open}], arrows:[{from,to,t,lx,ly}],
    polygons:[[[x,y]…]], labels:[{x,y,t,color}], origin:[dx,dy](원점 글자 자리), axes:[가로, 세로](축 이름)}. 글자의 a_3은 아래첨자"""
    v = View(*d["view"])
    shapes = "".join('<polygon points="' + " ".join("{:.1f},{:.1f}".format(*v.to_px(*pt)) for pt in poly)
                     + f'" fill="{ACC}" fill-opacity="0.14" stroke="{ACC_TEXT}" stroke-width="1"></polygon>' for poly in d.get("polygons", []))
    marks = "".join(text(*v.to_px(t["x"], t["y"]), t["t"], COLORS.get(t.get("color", ""), INK), lettered=True) for t in d.get("labels", []))
    defs = (f'<defs><marker id="shift" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto">'
            f'<path d="M0 0L8 4L0 8z" fill="{MAIN}"></path></marker></defs>')
    inner = (shapes + axes(v, tuple(d.get("origin", (9, 11))), tuple(d.get("axes", ("x", "y")))) + "".join(curve(v, c) for c in d["curves"]) + "".join(arrow(v, a) for a in d.get("arrows", []))
             + "".join(point(v, p) for p in d.get("points", [])) + marks)
    return (f'<svg width="{v.w}" height="{v.h}" viewBox="0 0 {v.w} {v.h}" role="img" aria-label="{esc(d["alt"])}" style="display: block; '
            f'margin: 0 auto">{defs}{inner}</svg>')
