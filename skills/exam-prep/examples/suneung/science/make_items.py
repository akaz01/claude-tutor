"""통합과학 실전 모의고사 1회(자료 제시형 10문항)를 mock_1.json으로 쓴다. 그림은 SVG로 직접 그린다.

수치가 든 문항(4·5·9번)은 맨 아래 check()에서 답을 다시 계산해 맞는지 본다.
사용법: python examples/suneung/science/make_items.py [쓸 자리.json]   (주지 않으면 같은 폴더의 mock.json)
그림 숫자는 FACTS 한곳에만 적고 그림과 검산(verify_mock.py)이 함께 읽는다. 새 회도 이 방식으로 쓴다.
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "mock.json"
META = {"exam": "2028학년도 대비 실전 모의고사 통합과학", "grade": "고3", "copyright": "직접 만든 문항",
        "canvas_title": "통합과학 실전 모의고사 1회 (고3 샘플)", "canvas_note": "직접 만든 문항"}
FONT = "'Noto Serif KR', 'Batang', serif"
K = "#000000"

SET_A = ["ㄱ", "ㄷ", "ㄱ, ㄴ", "ㄴ, ㄷ", "ㄱ, ㄴ, ㄷ"]
SET_C = ["ㄱ", "ㄴ", "ㄱ, ㄷ", "ㄴ, ㄷ", "ㄱ, ㄴ, ㄷ"]
ASK = "이에 대한 설명으로 옳은 것만을 <보기>에서 있는 대로 고른 것은?"

# ---------------------------------------------------------------- 문항별 자료(그림을 그리는 값이자 verify_mock.py가 읽는 값)
# 그림 함수는 여기 값을 읽어 그린다. 그림을 바꾸려면 여기만 고친다. 각 문항 JSON의 "facts"에 그대로 실린다.

FACTS = {
    1: {"H": [410, 434, 486, 656], "He": [447, 471, 492, 502, 588, 668], "S": [410, 434, 486, 540, 656]},   # 선 위치(nm)
    2: {"atoms": {"A": [2, 1], "B": [2, 6], "C": [2, 8, 1], "D": [2, 8, 7]}},                              # 껍질별 전자 수
    3: {"rows": [["물질", "고체 상태", "액체 상태"], ["X", "×", "○"], ["Y", "×", "×"], ["Z", "○", "○"]]},
    4: {"mass_kg": 0.1, "A": [[0, 0], [0.005, 40], [0.01, 0]], "B": [[0, 0], [0.02, 10], [0.04, 0]]},     # (시간 s, 힘 N) 꼭짓점
    5: {"land_rain": 111, "land_evap": 71, "sea_rain": 385, "sea_evap": 425},                              # 10^3 km^3/년
    6: {"reactant_y": 100, "product_y": 140, "released": "E3",                                             # 그림 세로 좌표(아래로 갈수록 큼)
        "curves": {"(가)": {"peak_y": 28, "ea": "E2"}, "(나)": {"peak_y": 66, "ea": "E1"}}},               # ea: 그림에 적힌 활성화 에너지 이름표
    7: {"layers": [{"name": "A", "y": [6, 36], "fossil": "화폐석"}, {"name": "B", "y": [36, 70], "fossil": "암모나이트"},
                   {"name": "C", "y": [70, 108], "fossil": "삼엽충"}, {"name": "D", "y": [108, 150], "fossil": "삼엽충"}],   # 위쪽이 y 작음
        "unconformity": ["B", "C"],                                                                         # B와 C 사이 부정합(침식면)
        "intrusion": {"name": "E", "cuts": ["D", "C"], "cut_off_by": "unconformity"},                       # E는 D·C를 뚫고 부정합면에서 잘림
        "eras": ["고생대", "중생대", "신생대"], "fossil_era": {"삼엽충": "고생대", "암모나이트": "중생대", "화폐석": "신생대"}},
    8: {"t1_x": 90, "t2_x": 200,                                                                           # 그림 가로 위치(원점 기준)
        "non": {"pts": [[0, 104], [90, 104], [170, 8], [250, 7]], "ctrl": [[120, 100], [130, 14]]},         # [가로, 높이]
        "res": {"pts": [[0, 22], [90, 22], [200, 92], [250, 94]], "ctrl": [[130, 24], [150, 84]]}},
    9: {"Ⅰ": [["●", 22, 50], ["▲", 50, 44], ["■", 80, 52], ["▲", 102, 72], ["●", 32, 82], ["▲", 64, 76], ["■", 88, 88], ["▲", 18, 66]],
        "Ⅱ": [["■", 18, 46], ["▲", 44, 52], ["■", 72, 42], ["◇", 100, 50], ["▲", 26, 74], ["■", 54, 84], ["■", 82, 68],
              ["▲", 104, 84], ["◇", 40, 92], ["■", 92, 92], ["▲", 64, 62], ["■", 14, 90]]},                 # [도형, x, y]
    10: {"rows": [["실험", "코일의 감은 수", "막대자석", "놓는 높이", "최대 눈금"],
                  ["Ⅰ", "100", "A", "$h$", "2"], ["Ⅱ", "200", "A", "$h$", "3"],
                  ["Ⅲ", "100", "A", "$4h$", "㉠"], ["Ⅳ", "100", "B", "$h$", "3"]]},
}


# ---------------------------------------------------------------- 그림 도구

FIG_SCALE = 0.86          # 그림은 줄여 싣고(실제 과탐처럼 한 단에 두세 문항), 그림 속 글자는 TEXT_UP만큼 키워 읽히게 한다
TEXT_UP = 1.1


def svg(w: int, h: int, body: str, alt: str) -> str:
    return (f'<svg width="{w * FIG_SCALE:.0f}" height="{h * FIG_SCALE:.0f}" viewBox="0 0 {w} {h}" role="img" aria-label="{alt}" '
            f'style="display: block; margin: 0 auto">{body}</svg>')


def t(x: float, y: float, s: str, size: float = 11, anchor: str = "middle", italic: bool = False, bold: bool = False, fill: str = K) -> str:
    st = ("font-style: italic; " if italic else "") + ("font-weight: 700; " if bold else "")
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" text-anchor="{anchor}" dominant-baseline="central" '
            f'style="font-family: {FONT}; font-size: {size * TEXT_UP:.1f}px; {st}">{s}</text>')


def sub(base: str, n: str, italic: bool = True) -> str:
    """SVG 글 안의 아래 첨자(E₁ 같은 유니코드 첨자는 글꼴에 따라 깨진다)."""
    b = f'<tspan font-style="italic">{base}</tspan>' if italic else base
    return f'{b}<tspan dy="3" font-size="0.72em">{n}</tspan><tspan dy="-3"> </tspan>'


def ln(x1: float, y1: float, x2: float, y2: float, w: float = 1, dash: str = "") -> str:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{K}" stroke-width="{w}"{d}></line>'


def rect(x: float, y: float, w: float, h: float, fill: str = "none", sw: float = 1) -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{K}" stroke-width="{sw}"></rect>'


def circ(cx: float, cy: float, r: float, fill: str = "none", sw: float = 1) -> str:
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" stroke="{K}" stroke-width="{sw}"></circle>'


def path(d: str, w: float = 1.3, dash: str = "", fill: str = "none") -> str:
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{d}" fill="{fill}" stroke="{K}" stroke-width="{w}"{ds}></path>'


def arrow_defs() -> str:
    return ('<defs><marker id="ah" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0L8 4L0 8z" fill="{K}"></path></marker></defs>')


def arr(x1: float, y1: float, x2: float, y2: float, w: float = 1.2, both: bool = False) -> str:
    start = ' marker-start="url(#ah)"' if both else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{K}" stroke-width="{w}" marker-end="url(#ah)"{start}></line>'


def axes(ox: float, oy: float, w: float, h: float, xname: str, yname: str, xname_above: bool = False) -> str:
    """xname_above: 가로축 이름을 축 위 오른쪽 끝에(축 아래 눈금 글자와 겹치지 않게)."""
    xn = t(ox + w, oy - 9, xname, 10, "end") if xname_above else t(ox + w - 2, oy + 14, xname, 10, "end")
    return (arrow_defs() + arr(ox, oy, ox + w, oy, 1) + arr(ox, oy, ox, oy - h, 1)
            + t(ox - 6, oy + 8, "0", 10) + xn + t(ox + 4, oy - h - 6, yname, 10, "start"))


# ---------------------------------------------------------------- 1. 스펙트럼

def fig_spectra() -> str:
    x0, x1, lo, hi = 70, 300, 400, 700

    def px(nm: float) -> float:
        return x0 + (nm - lo) / (hi - lo) * (x1 - x0)

    def strip(y: float, lines: list[float], emit: bool) -> str:
        bg = rect(x0, y, x1 - x0, 18, K if emit else "#FFFFFF", 1)
        col = "#FFFFFF" if emit else K
        return bg + "".join(f'<line x1="{px(nm):.1f}" y1="{y + 1}" x2="{px(nm):.1f}" y2="{y + 17}" stroke="{col}" stroke-width="2"></line>' for nm in lines)

    H, HE, S = FACTS[1]["H"], FACTS[1]["He"], FACTS[1]["S"]
    body = (t(20, 16, "수소", 11, "start") + strip(7, H, True)
            + t(20, 44, "헬륨", 11, "start") + strip(35, HE, True)
            + t(20, 72, "별 S", 11, "start") + strip(63, S, False)
            + "".join(ln(px(v), 81, px(v), 85) + t(px(v), 94, str(v), 10) for v in (400, 500, 600, 700))
            + "".join(ln(px(v), 81, px(v), 83.5) for v in (450, 550, 650))
            + t(x1, 109, "파장(nm)", 10, "end"))
    return svg(310, 116, body, "수소와 헬륨의 방출 스펙트럼, 별 S의 흡수 스펙트럼")


# ---------------------------------------------------------------- 2. 전자 배치 모형

def fig_atoms() -> str:
    atoms = list(FACTS[2]["atoms"].items())
    radii = [11, 20, 29]
    body = ""
    for k, (name, shells) in enumerate(atoms):
        cx, cy = 40 + k * 76, 36
        body += circ(cx, cy, 4.5, K, 0)
        for s, n in enumerate(shells):
            r = radii[s]
            body += circ(cx, cy, r, "none", 0.8)
            for e in range(n):
                a = -math.pi / 2 + 2 * math.pi * e / n + (0.35 if s % 2 else 0)
                body += circ(cx + r * math.cos(a), cy + r * math.sin(a), 3.2, K, 0)
        body += t(cx, 78, name, 12)
    return svg(306, 88, body, "원자 A~D의 전자 배치 모형")


# ---------------------------------------------------------------- 4. 힘-시간 그래프

def fig_impulse() -> str:
    ox, oy, sx, sy = 40, 150, 5000, 3.0          # 0.01 s = 50 px, 10 N = 30 px

    def p(tt: float, f: float) -> str:
        return f"{ox + tt * sx:.1f},{oy - f * sy:.1f}"

    pa, pb = FACTS[4]["A"], FACTS[4]["B"]
    (_, _), (a_t, a_f), (a_end, _) = pa
    (_, _), (b_t, b_f), (b_end, _) = pb
    a = f'<polyline points="{" ".join(p(*q) for q in pa)}" fill="none" stroke="{K}" stroke-width="1.4"></polyline>'
    b = f'<polyline points="{" ".join(p(*q) for q in pb)}" fill="none" stroke="{K}" stroke-width="1.4" stroke-dasharray="5 3"></polyline>'
    guide = (ln(ox, oy - a_f * sy, ox + a_t * sx, oy - a_f * sy, 0.8, "2 2") + ln(ox, oy - b_f * sy, ox + b_t * sx, oy - b_f * sy, 0.8, "2 2")
             + t(ox - 9, oy - a_f * sy, str(a_f), 10, "end") + t(ox - 9, oy - b_f * sy, str(b_f), 10, "end")
             + t(ox + a_end * sx, oy + 11, str(a_end), 10) + t(ox + b_end * sx, oy + 11, str(b_end), 10)
             + t(ox + 34, oy - 122, "A", 12) + t(ox + 112, oy - 38, "B", 12))
    return svg(300, 172, axes(ox, oy, 250, 140, "시간(s)", "힘(N)", True) + a + b + guide, "A, B가 받은 힘의 크기를 시간에 따라 나타낸 그래프")


# ---------------------------------------------------------------- 5. 물의 순환

def fig_water() -> str:
    w = FACTS[5]
    body = arrow_defs()
    # 대기를 육지 상공과 해양 상공 두 칸으로 나누고(발문의 '각각 일정'과 맞춤), B는 두 칸의 경계를 건너는 화살표
    body += rect(8, 6, 292, 50, "#EFEFEF", 1) + ln(154, 6, 154, 56, 1, "4 3")
    body += t(76, 20, "육지 상공의 대기", 11, bold=True) + t(232, 20, "해양 상공의 대기", 11, bold=True)
    body += arr(190, 43, 118, 43) + t(172, 35, "B", 11, italic=True)
    body += rect(8, 128, 136, 38, "#FFFFFF", 1) + t(76, 147, "육지", 12, bold=True)
    body += rect(164, 128, 136, 38, "#E2E2E2", 1) + t(232, 147, "해양", 12, bold=True)
    body += arr(30, 58, 30, 126) + t(36, 86, "강수", 10, "start") + t(36, 101, str(w["land_rain"]), 10, "start")
    body += arr(120, 126, 120, 58) + t(114, 86, "증발산", 10, "end") + t(114, 101, str(w["land_evap"]), 10, "end")
    body += arr(188, 58, 188, 126) + t(194, 86, "강수", 10, "start") + t(194, 101, str(w["sea_rain"]), 10, "start")
    body += arr(280, 126, 280, 58) + t(274, 86, "증발", 10, "end") + t(274, 101, str(w["sea_evap"]), 10, "end")
    body += arr(96, 184, 212, 184) + t(154, 196, "A", 11, italic=True)
    return svg(308, 204, body, "물의 순환 모식도")


# ---------------------------------------------------------------- 6. 효소와 활성화 에너지

def fig_enzyme() -> str:
    ox, oy = 30, 170
    c6 = FACTS[6]
    r, pr = c6["reactant_y"], c6["product_y"]
    pk_hi, pk_lo = c6["curves"]["(가)"]["peak_y"], c6["curves"]["(나)"]["peak_y"]
    lab = {k: (v["ea"][0], v["ea"][1:]) for k, v in c6["curves"].items()}
    lab["rel"] = (c6["released"][0], c6["released"][1:])
    hi = path(f"M{ox + 8},{r} L{ox + 58},{r} C{ox + 92},{r} {ox + 104},{pk_hi} {ox + 130},{pk_hi} "
              f"C{ox + 156},{pk_hi} {ox + 168},{pr} {ox + 202},{pr} L{ox + 250},{pr}", 1.4, "5 3")
    lo = path(f"M{ox + 58},{r} C{ox + 92},{r} {ox + 104},{pk_lo} {ox + 130},{pk_lo} "
              f"C{ox + 156},{pk_lo} {ox + 168},{pr} {ox + 202},{pr}", 1.4)
    guides = ln(ox + 8, r, ox + 250, r, 0.7, "2 2") + ln(ox + 130, pk_hi, ox + 18, pk_hi, 0.7, "2 2") + ln(ox + 130, pk_lo, ox + 44, pk_lo, 0.7, "2 2")
    ea = (arr(ox + 22, r, ox + 22, pk_hi + 1, 1, True) + t(ox + 17, (r + pk_hi) / 2, sub(*lab["(가)"]), 11, "end")
          + arr(ox + 48, r, ox + 48, pk_lo + 1, 1, True) + t(ox + 53, (r + pk_lo) / 2, sub(*lab["(나)"]), 11, "start")
          + arr(ox + 232, r, ox + 232, pr - 1, 1, True) + t(ox + 238, (r + pr) / 2, sub(*lab["rel"]), 11, "start"))
    names = t(ox + 168, pk_hi + 2, "(가)", 10.5) + t(ox + 130, pk_lo + 13, "(나)", 10.5)
    return svg(300, 194, axes(ox, oy, 262, 150, "반응 경로", "에너지") + hi + lo + guides + ea + names,
               "효소 X가 있을 때와 없을 때의 에너지 변화")


# ---------------------------------------------------------------- 7. 지층 단면

def fig_strata() -> str:
    x, w = 4, 124
    f7 = FACTS[7]
    layers = [(L["name"], L["y"][0], L["y"][1], L["fossil"]) for L in f7["layers"]]
    u = next(L["y"][1] for L in f7["layers"] if L["name"] == f7["unconformity"][0])      # 부정합면의 높이(B의 아래 경계)
    bottom = max(L["y"][1] for L in f7["layers"])
    body = ""
    for name, y0, y1, fossil in layers:
        body += rect(x, y0, w, y1 - y0, "#FFFFFF", 1)
        body += t(x + 14, (y0 + y1) / 2, name, 12, bold=True) + t(x + 94, (y0 + y1) / 2, fossil, 9.5)
    intr = path(f"M{x + 30},{bottom} L{x + 34},122 L{x + 28},98 L{x + 38},80 L{x + 41},{u} L{x + 49},{u} L{x + 55},86 "
                f"L{x + 51},108 L{x + 58},130 L{x + 56},{bottom} Z", 1.2, "", "#C8C8C8")
    body += intr + t(x + 43, 112, "E", 12, bold=True)
    wav = f"M{x},{u}" + "".join(f" q3,-3 6,0 q3,3 6,0" for _ in range(int(w // 12)))   # B와 C 사이 부정합(침식면)
    body += rect(x + 0.6, u - 1.6, w - 1.2, 3.2, "#FFFFFF", 0) + path(wav, 1.2)
    return svg(132, 156, body, "지층 단면")


def fig_fossil() -> str:
    """(나) 화석의 생존 시기 표. 한글에서 표가 그림 옆 칸을 넘치지 않게 그림으로 그린다."""
    f7 = FACTS[7]
    cols, rh = [70, 44, 44, 44], 24
    rows = [["화석", *f7["eras"]]] + [[f, *[int(f7["fossil_era"][f] == e) for e in f7["eras"]]] for f in f7["fossil_era"]]
    xs = [2]
    for w in cols:
        xs.append(xs[-1] + w)
    body = rect(xs[0], 2, xs[-1] - xs[0], rh, "#E6E6E6", 0)
    for r, row in enumerate(rows):
        y = 2 + r * rh
        for c, cell in enumerate(row):
            cx = (xs[c] + xs[c + 1]) / 2
            if isinstance(cell, str):
                body += t(cx, y + rh / 2, cell, 10)
            elif cell:
                body += rect(cx - 5, y + rh / 2 - 5, 10, 10, K, 0)
    for x in xs:
        body += ln(x, 2, x, 2 + rh * len(rows), 1)
    for r in range(len(rows) + 1):
        body += ln(xs[0], 2 + r * rh, xs[-1], 2 + r * rh, 1)
    body += t(xs[-1], 2 + rh * len(rows) + 13, "(■: 생존 시기)", 10, "end")
    return svg(xs[-1] + 4, 2 + rh * len(rows) + 22, body, "화석의 생존 시기")


# ---------------------------------------------------------------- 8. 항생제와 세균 집단

def fig_bacteria() -> str:
    ox, oy = 30, 154
    f8 = FACTS[8]
    t1, t2 = ox + f8["t1_x"], ox + f8["t2_x"]

    def curve(c: dict) -> str:
        (p0, p1, p2, p3), (c1, c2) = c["pts"], c["ctrl"]
        q = lambda pt: f"{ox + pt[0]},{oy - pt[1]}"  # noqa: E731
        return f"M{q(p0)} L{q(p1)} C{q(c1)} {q(c2)} {q(p2)} L{q(p3)}"

    non = path(curve(f8["non"]), 1.4)
    res = path(curve(f8["res"]), 1.4, "5 3")
    marks = (ln(t1, oy, t1, oy - 128, 0.8, "2 2") + ln(t2, oy, t2, oy - 128, 0.8, "2 2")
             + t(t1, oy + 12, sub("t", "1"), 11) + t(t2, oy + 12, sub("t", "2"), 11)
             + t(t1, oy - 134, "항생제 처리", 9.5)
             + t(ox + 40, oy - 114, "비내성 세균", 9.5) + t(ox + 236, oy - 104, "내성 세균", 9.5, "end"))
    return svg(300, 176, axes(ox, oy, 262, 140, "시간", "개체 수") + non + res + marks, "항생제 처리 후 내성 세균과 비내성 세균의 개체 수 변화")


# ---------------------------------------------------------------- 9. 중화 반응 이온 모형

def ion(kind: str, x: float, y: float) -> str:
    if kind == "●":
        return circ(x, y, 5, K, 0)
    if kind == "▲":
        return f'<polygon points="{x:.1f},{y - 6:.1f} {x + 6:.1f},{y + 4.5:.1f} {x - 6:.1f},{y + 4.5:.1f}" fill="{K}"></polygon>'
    if kind == "■":
        return rect(x - 4.5, y - 4.5, 9, 9, K, 0)
    return f'<polygon points="{x:.1f},{y - 6:.1f} {x + 6:.1f},{y:.1f} {x:.1f},{y + 6:.1f} {x - 6:.1f},{y:.1f}" fill="#FFFFFF" stroke="{K}" stroke-width="1.3"></polygon>'


def beaker(x0: float, ions: list[tuple[str, float, float]], name: str) -> str:
    cup = path(f"M{x0},{8} L{x0 + 4},{96} Q{x0 + 5},{102} {x0 + 11},{102} L{x0 + 109},{102} Q{x0 + 115},{102} {x0 + 116},{96} L{x0 + 120},{8}", 1.2)
    water = ln(x0 + 2, 30, x0 + 118, 30, 0.8)
    return cup + water + "".join(ion(k, x0 + x, y) for k, x, y in ions) + t(x0 + 60, 116, name, 11, bold=True)


def fig_ions() -> str:
    return svg(296, 124, beaker(14, FACTS[9]["Ⅰ"], "Ⅰ") + beaker(162, FACTS[9]["Ⅱ"], "Ⅱ"), "혼합 용액 Ⅰ과 Ⅱ에 들어 있는 이온 모형")


# ---------------------------------------------------------------- 10. 전자기 유도 장치

def fig_coil() -> str:
    body = arrow_defs()
    cx, top, bot = 92, 70, 150
    body += rect(cx - 9, 6, 18, 40, "#FFFFFF", 1.2) + ln(cx - 9, 26, cx + 9, 26, 1) + t(cx, 16, "S", 10, bold=True) + t(cx, 36, "N", 10, bold=True)
    body += ln(cx + 9, 46, cx + 28, 46, 0.6, "2 2")                     # 높이는 자석 아랫면(N극)에서 코일 윗면까지
    body += f'<line x1="{cx + 22}" y1="47" x2="{cx + 22}" y2="{top - 1}" stroke="{K}" stroke-width="0.8" marker-end="url(#ah)" marker-start="url(#ah)"></line>'
    body += t(cx + 30, (46 + top) / 2, "높이", 9.5, "start")
    body += rect(cx - 26, top, 52, bot - top, "#FFFFFF", 0.8)
    for k in range(9):
        y = top + 6 + k * 8.4
        body += path(f"M{cx - 28},{y:.1f} Q{cx},{y + 5:.1f} {cx + 28},{y:.1f}", 1)
    body += ln(cx + 28, top + 6, 220, top + 6, 1) + ln(cx + 28, top + 6 + 8 * 8.4, 220, top + 6 + 8 * 8.4, 1)
    body += ln(220, top + 6, 220, 96, 1) + ln(220, top + 6 + 8 * 8.4, 220, 126, 1)
    body += circ(220, 111, 15, "#FFFFFF", 1.2) + t(220, 111, "G", 12, bold=True) + t(248, 111, "검류계", 9.5, "start")
    body += t(cx - 34, (top + bot) / 2, "코일", 9.5, "end")
    return svg(300, 160, body, "코일과 검류계, 막대자석")


# ---------------------------------------------------------------- 문항

def items() -> list[dict]:
    return [{**it, "facts": copy.deepcopy(FACTS[it["no"]])} for it in _items()]


def _items() -> list[dict]:
    return [
        {"no": 1, "score": 2, "type": "통합과학1 물질과 규칙성(원소의 생성 · 스펙트럼)",
         "stem": [{"t": "그림은 수소와 헬륨 기체의 방출 스펙트럼과 별 S의 흡수 스펙트럼을 파장에 따라 나타낸 것이다."},
                  {"fig": fig_spectra()},
                  {"t": ASK},
                  {"t": "ㄱ. 별 S의 대기에는 수소가 있다."},
                  {"t": "ㄴ. 별 S의 흡수 스펙트럼에는 헬륨에 의한 흡수선이 나타난다."},
                  {"t": "ㄷ. 별 S의 대기에는 수소와 헬륨 이외의 원소가 있다."}],
         "choices": SET_C, "answer": "③",
         "solution": ["ㄱ. 별 S의 흡수선 가운데 $410$, $434$, $486$, $656\\,\\mathrm{nm}$의 선은 수소의 방출선과 위치가 같다. 원소는 방출하는 빛과 같은 파장의 빛을 흡수하므로 S의 대기에는 수소가 있다. (옳음)",
                      "ㄴ. 헬륨의 방출선($447$, $471$, $492$, $502$, $588$, $668\\,\\mathrm{nm}$)과 같은 위치에 있는 흡수선이 S의 스펙트럼에 없다. (옳지 않음)",
                      "ㄷ. $540\\,\\mathrm{nm}$의 흡수선은 수소의 선도 헬륨의 선도 아니므로 다른 원소에 의한 것이다. (옳음)"],
         "why": ["① ㄷ의 $540\\,\\mathrm{nm}$ 흡수선이 수소·헬륨 어느 쪽과도 맞지 않는다는 것을 놓침",
                 "② 흡수선과 방출선의 위치를 견주지 않고 헬륨이 별의 주성분이라는 지식만으로 판단함",
                 "④ 흡수 스펙트럼의 검은 선을 '없는 원소'의 표시로 거꾸로 읽음",
                 "⑤ S의 $486\\,\\mathrm{nm}$ 흡수선을 헬륨의 방출선 $492\\,\\mathrm{nm}$와 같은 선으로 봄"]},

        {"no": 2, "score": 2, "type": "통합과학1 물질과 규칙성(주기율 · 화학 결합)",
         "stem": [{"t": "그림은 원자 A~D의 전자 배치를 모형으로 나타낸 것이다."},
                  {"fig": fig_atoms()},
                  {"t": ASK + " (단, A~D는 임의의 원소 기호이다.)"},
                  {"t": "ㄱ. A와 C는 같은 족 원소이다."},
                  {"t": "ㄴ. 원자가 전자 수는 D가 B보다 크다."},
                  {"t": "ㄷ. C와 D는 $1:1$의 개수 비로 결합하여 이온 결합 물질을 만든다."}],
         "choices": SET_A, "answer": "⑤",
         "solution": ["A는 전자 배치가 $2,1$, B는 $2,6$, C는 $2,8,1$, D는 $2,8,7$이다.",
                      "ㄱ. A와 C는 원자가 전자가 $1$개로 같으므로 같은 족(1족) 원소이다. (옳음)",
                      "ㄴ. 원자가 전자 수는 D가 $7$, B가 $6$이다. (옳음)",
                      "ㄷ. C는 전자 $1$개를 잃어 $\\mathrm{C}^{+}$, D는 전자 $1$개를 얻어 $\\mathrm{D}^{-}$이 되므로 $1:1$로 결합한 이온 결합 물질 CD를 만든다. (옳음)"],
         "why": ["① 바깥 껍질 전자 수가 원자가 전자 수라는 것은 알았으나 ㄴ에서 B와 D의 전자 수를 잘못 셈",
                 "② 같은 족을 같은 전자 껍질 수로 혼동해 ㄱ을 틀렸다고 봄",
                 "③ C와 D가 모두 3주기라 공유 결합을 한다고 봄",
                 "④ ㄱ에서 껍질 수가 다르면 족이 다르다고 혼동함"]},

        {"no": 3, "score": 2, "type": "통합과학1 물질과 규칙성(물질의 전기적 성질)",
         "stem": [{"t": "표는 물질 X~Z를 고체 상태와 액체 상태로 하여 전기 전도성을 조사한 결과이다. X~Z는 각각 염화 나트륨, 구리, 물 중 하나이다."},
                  {"grid": {"cols": [70, 92, 92], "head": 1, "rows": FACTS[3]["rows"]},
                   "note": "(○: 전류가 흐름, ×: 전류가 거의 흐르지 않음)"},
                  {"t": ASK + " (단, 물은 불순물이 없는 순수한 물이다.)"},
                  {"t": "ㄱ. X는 염화 나트륨이다."},
                  {"t": "ㄴ. Z는 외부에서 힘을 가하면 쉽게 부서진다."},
                  {"t": "ㄷ. Y에 X를 녹인 수용액은 전기 전도성이 없다."}],
         "choices": SET_A, "answer": "①",
         "solution": ["고체에서는 흐르지 않고 액체에서 흐르는 X는 이온 결합 물질인 염화 나트륨, 두 상태 모두 흐르는 Z는 금속인 구리, 두 상태 모두 흐르지 않는 Y는 공유 결합 물질인 물이다.",
                      "ㄱ. X는 염화 나트륨이다. (옳음)",
                      "ㄴ. 구리는 자유 전자가 있어 힘을 가하면 부서지지 않고 얇게 펴지거나 늘어난다. 쉽게 부서지는 것은 이온 결합 물질의 성질이다. (옳지 않음)",
                      "ㄷ. 염화 나트륨을 물에 녹이면 $\\mathrm{Na}^{+}$과 $\\mathrm{Cl}^{-}$으로 나누어져 자유롭게 움직이므로 수용액은 전기 전도성이 있다. (옳지 않음)"],
         "why": ["② 고체에서 전류가 흐르지 않는 X를 이온 결합 물질로 알아보지 못하고, 염화 나트륨 수용액에서도 이온이 움직이지 못한다고 봄",
                 "③ 쉽게 부서지는 이온 결합 물질의 성질을 금속인 Z에 붙임",
                 "④ ㄱ을 놓치고, 이온 결합 물질의 성질을 Z에 붙이며 염화 나트륨 수용액의 전기 전도성을 부정함",
                 "⑤ 세 보기를 모두 옳다고 봄: Z는 금속이라 펴지고, 염화 나트륨 수용액은 전류가 흐름"]},

        {"no": 4, "score": 3, "type": "통합과학1 시스템과 상호작용(역학 시스템 · 충격량)",
         "stem": [{"t": "그림은 질량이 $0.1\\,\\mathrm{kg}$으로 같은 공 A, B를 같은 높이에서 가만히 놓았을 때, A는 단단한 바닥에, B는 푹신한 방석에 충돌하여 정지하는 동안 A, B가 받은 힘의 크기를 시간에 따라 나타낸 것이다."},
                  {"fig": fig_impulse()},
                  {"t": ASK + " (단, 충돌하는 동안 중력과 공기 저항은 무시한다.) [3점]"},
                  {"t": "ㄱ. 충돌 직전 A의 속력은 $2\\,\\mathrm{m/s}$이다."},
                  {"t": "ㄴ. 충돌하는 동안 받은 충격량의 크기는 A와 B가 같다."},
                  {"t": "ㄷ. 충돌하는 동안 A가 받은 평균 힘의 크기는 $20\\,\\mathrm{N}$이다."}],
         "choices": SET_A, "answer": "⑤",
         "solution": ["충격량의 크기는 힘-시간 그래프 아래 넓이이다. A: $\\frac{1}{2}\\times0.01\\times40=0.2\\,\\mathrm{N·s}$, B: $\\frac{1}{2}\\times0.04\\times10=0.2\\,\\mathrm{N·s}$",
                      "ㄱ. 공이 정지하므로 충격량의 크기 $0.2$는 운동량의 변화량 $0.1\\times v$와 같다. $v=2\\,\\mathrm{m/s}$ (옳음)",
                      "ㄴ. 두 충격량은 모두 $0.2\\,\\mathrm{N·s}$이다. (옳음)",
                      "ㄷ. 평균 힘은 A가 $\\frac{0.2}{0.01}=20\\,\\mathrm{N}$, B가 $\\frac{0.2}{0.04}=5\\,\\mathrm{N}$이므로 A가 받은 평균 힘의 크기는 $20\\,\\mathrm{N}$이다. (옳음)"],
         "why": ["① 넓이 대신 최대 힘으로 충격량을 견줘 ㄴ을 버리고, 평균 힘을 최대 힘 $40\\,\\mathrm{N}$으로 봐 ㄷ도 버림",
                 "② 운동량 변화량과 충격량의 관계를 쓰지 못해 ㄱ을 버리고, 최대 힘의 차이만 보고 ㄴ을 버림",
                 "③ 평균 힘을 충격량÷시간으로 구하지 않고 최대 힘 $40\\,\\mathrm{N}$으로 봐 ㄷ을 버림",
                 "④ 삼각형 넓이에서 $\\frac{1}{2}$을 빼먹어 ㄱ에서 $4\\,\\mathrm{m/s}$를 얻음"]},

        {"no": 5, "score": 3, "type": "통합과학1 시스템과 상호작용(지구 시스템 · 물의 순환)",
         "stem": [{"t": "그림은 지구에서 일어나는 물의 순환을 나타낸 것이다. 숫자는 $1$년 동안 이동하는 물의 양(단위: $10^{3}\\,\\mathrm{km}^{3}$)이고, A는 육지에서 해양으로 흘러가는 물의 양, B는 해양 상공에서 육지 상공으로 이동하는 수증기의 양이다. 육지, 해양, 육지 상공의 대기, 해양 상공의 대기에 있는 물의 양은 각각 일정하게 유지된다."},
                  {"fig": fig_water()},
                  {"t": ASK + " [3점]"},
                  {"t": "ㄱ. A는 $50$이다."},
                  {"t": "ㄴ. 육지에서는 강수량이 증발산량보다 많다."},
                  {"t": "ㄷ. B는 A와 같다."}],
         "choices": SET_A, "answer": "④",
         "solution": ["육지의 물의 양이 일정하므로 들어오는 양(강수 $111$)과 나가는 양(증발산 $71$ + 유출 A)이 같다. A $=111-71=40$",
                      "해양 상공의 대기에서도 들어오는 양(증발 $425$)과 나가는 양(강수 $385$ + 수증기 이동 B)이 같다. B $=425-385=40$",
                      "ㄱ. A는 $40$이다. (옳지 않음)",
                      "ㄴ. 육지에서 강수량 $111$은 증발산량 $71$보다 많다. (옳음)",
                      "ㄷ. A와 B는 모두 $40$이다. (옳음)"],
         "why": ["① 해양 쪽 수치($425-385$)와 육지 쪽 수치를 섞어 A를 잘못 셈",
                 "② ㄴ의 강수량과 증발산량을 바꿔 읽음",
                 "③ 해양에서 '증발 − 강수'와 육지의 유출이 같아야 한다는 균형을 쓰지 않아 ㄷ을 버림",
                 "⑤ A를 해양의 강수와 증발의 차를 반올림한 값으로 어림함"]},

        {"no": 6, "score": 2, "type": "통합과학1 시스템과 상호작용(생명 시스템 · 효소)",
         "stem": [{"t": "그림은 어떤 물질대사에서 효소 X가 있을 때와 없을 때 반응의 진행에 따른 에너지 변화를 나타낸 것이다. (가)와 (나)는 각각 효소 X가 있을 때와 없을 때 중 하나이다."},
                  {"fig": fig_enzyme()},
                  {"t": ASK},
                  {"t": "ㄱ. (가)는 효소 X가 있을 때이다."},
                  {"t": "ㄴ. 효소 X가 있을 때 이 반응의 활성화 에너지는 $E_2-E_1$이다."},
                  {"t": "ㄷ. 이 반응이 일어날 때 에너지가 방출된다."}],
         "choices": SET_A, "answer": "②",
         "solution": ["효소는 활성화 에너지를 낮추므로 꼭대기가 낮은 (나)가 효소 X가 있을 때, (가)가 없을 때이다.",
                      "ㄱ. (가)는 효소 X가 없을 때이다. (옳지 않음)",
                      "ㄴ. 효소 X가 있을 때의 활성화 에너지는 $E_1$이고, $E_2-E_1$은 효소가 낮춘 만큼이다. (옳지 않음)",
                      "ㄷ. 생성물의 에너지가 반응물보다 $E_3$만큼 낮으므로 반응이 일어날 때 에너지가 방출된다. (옳음)"],
         "why": ["① 꼭대기가 높은 곡선을 효소가 있을 때로 거꾸로 봄",
                 "③ (가)를 효소가 있을 때로 보고, 효소가 낮춘 양을 활성화 에너지로 봄",
                 "④ 효소가 낮춘 에너지 $E_2-E_1$을 효소가 있을 때의 활성화 에너지로 혼동함",
                 "⑤ 효소가 반응열까지 바꾼다고 봄"]},

        {"no": 7, "score": 3, "type": "통합과학2 변화와 다양성(지질 시대)",
         "stem": [{"t": "그림 (가)는 어느 지역의 지층 단면을, (나)는 (가)의 지층에서 산출되는 화석의 생존 시기를 나타낸 것이다. A~D는 퇴적층이고, E는 화성암이다."},
                  {"pair": [[{"fig": fig_strata()}], [{"fig": fig_fossil()}]], "caps": ["(가)", "(나)"]},
                  {"t": ASK + " [3점]"},
                  {"t": "ㄱ. B는 중생대에 퇴적되었다."},
                  {"t": "ㄴ. C가 퇴적된 후 B가 퇴적되기 전까지의 기간에 생물의 대멸종이 있었다."},
                  {"t": "ㄷ. E는 C보다 먼저 형성되었다."}],
         "choices": SET_A, "answer": "③",
         "solution": ["(나)에서 삼엽충은 고생대, 암모나이트는 중생대, 화폐석은 신생대에만 살았다.",
                      "ㄱ. B에서 암모나이트 화석이 나오므로 B는 중생대에 퇴적되었다. (옳음)",
                      "ㄴ. C는 고생대, B는 중생대 지층이므로 그 사이에 고생대 말의 대멸종이 있었다. (옳음)",
                      "ㄷ. E는 D와 C를 뚫고 들어간 화성암이므로 C가 퇴적된 뒤에 형성되었다. 또 B와 C 사이의 부정합면(침식면)에서 잘려 B에 덮여 있으므로 B가 퇴적되기 전에 형성되었다. (옳지 않음)"],
         "why": ["① 고생대에서 중생대로 넘어갈 때의 대멸종을 지층 경계와 잇지 못해 ㄴ을 버림",
                 "② 암모나이트의 생존 시기를 잘못 읽어 ㄱ을 버리고, 관입암이 뚫은 지층보다 먼저 생겼다고 거꾸로 봄",
                 "④ ㄱ의 화석과 시대를 잘못 짝짓고, 관입암이 뚫은 지층보다 먼저 생겼다고 거꾸로 봄",
                 "⑤ 아래에 있는 관입암 E가 C보다 먼저 생겼다고 봄(관입한 암석은 뚫은 지층보다 나중에 생김)"]},

        {"no": 8, "score": 2, "type": "통합과학2 변화와 다양성(진화와 생물 다양성 · 자연 선택)",
         "stem": [{"t": "그림은 어떤 세균 집단에 항생제를 처리하였을 때 시간에 따른 내성 세균과 비내성 세균의 개체 수를, 아래는 이에 대해 학생 A~C가 나눈 대화를 나타낸 것이다."},
                  {"fig": fig_bacteria()},
                  {"talk": [["학생 A", "항생제를 처리하기 전에도 집단에 내성 세균이 있었어."],
                            ["학생 B", "항생제가 비내성 세균을 내성 세균으로 변하게 했어."],
                            ["학생 C", "집단에서 내성 세균이 차지하는 비율은 $t_2$일 때가 $t_1$일 때보다 높아."]]},
                  {"t": "제시한 내용이 옳은 학생만을 있는 대로 고른 것은?"}],
         "choices": ["A", "B", "A, B", "A, C", "B, C"], "answer": "④",
         "solution": ["A: 항생제를 처리하기 전(0~$t_1$)에도 내성 세균의 개체 수가 0보다 크다. (옳음)",
                      "B: 항생제는 내성을 만들지 않는다. 이미 있던 내성 세균이 살아남아 번식하고 비내성 세균이 죽는 자연 선택이 일어났다. (옳지 않음)",
                      "C: $t_1$일 때는 비내성 세균이 대부분이고, $t_2$일 때는 내성 세균이 대부분이다. (옳음)"],
         "why": ["① 그래프에서 $t_2$ 이후 두 집단의 크기를 견주지 않음",
                 "② 항생제가 변이를 일으킨다는 오개념(용불용설식 설명)",
                 "③ B의 오개념을 받아들임",
                 "⑤ 처리 전 내성 세균의 개체 수가 작아 0으로 읽음"]},

        {"no": 9, "score": 3, "type": "통합과학2 변화와 다양성(화학 변화 · 산과 염기의 중화 반응)",
         "stem": [{"t": "다음은 $\\mathrm{HCl}(aq)$과 $\\mathrm{NaOH}(aq)$을 이용한 중화 반응 실험이다."},
                  {"box": [{"t": "[실험 과정]"},
                           {"t": "(가) $\\mathrm{HCl}(aq)$ $20\\,\\mathrm{mL}$에 $\\mathrm{NaOH}(aq)$ $10\\,\\mathrm{mL}$를 넣어 혼합 용액 Ⅰ을 만든다."},
                           {"t": "(나) $\\mathrm{HCl}(aq)$ $20\\,\\mathrm{mL}$에 $\\mathrm{NaOH}(aq)$ $30\\,\\mathrm{mL}$를 넣어 혼합 용액 Ⅱ를 만든다."},
                           {"t": "(다) Ⅰ과 Ⅱ에 들어 있는 이온을 모형으로 나타낸다."},
                           {"t": "[실험 결과]"},
                           {"fig": fig_ions()}]},
                  {"t": ASK + " (단, 혼합 전과 후 온도는 같고, 물의 자동 이온화는 무시한다.) [3점]"},
                  {"t": "ㄱ. Ⅰ은 산성이다."},
                  {"t": "ㄴ. 단위 부피당 전체 이온 수는 $\\mathrm{HCl}(aq)$이 $\\mathrm{NaOH}(aq)$의 $2$배이다."},
                  {"t": "ㄷ. Ⅰ과 Ⅱ를 모두 섞은 용액은 염기성이다."}],
         "choices": SET_A, "answer": "①",
         "solution": ["Ⅰ과 Ⅱ에서 $\\mathrm{HCl}(aq)$의 부피가 같으므로 수가 $4$개로 같은 ▲가 $\\mathrm{Cl}^{-}$이다. $\\mathrm{NaOH}(aq)$을 더 넣은 Ⅱ에서 $2$개 → $6$개로 늘어난 ■는 $\\mathrm{Na}^{+}$, Ⅰ에만 있는 ●는 $\\mathrm{H}^{+}$, Ⅱ에만 있는 ◇는 $\\mathrm{OH}^{-}$이다.",
                      "$\\mathrm{HCl}(aq)$ $20\\,\\mathrm{mL}$에는 $\\mathrm{H}^{+}$ $4$개, $\\mathrm{Cl}^{-}$ $4$개가, $\\mathrm{NaOH}(aq)$ $10\\,\\mathrm{mL}$에는 $\\mathrm{Na}^{+}$ $2$개, $\\mathrm{OH}^{-}$ $2$개가 들어 있다.",
                      "ㄱ. Ⅰ에는 반응하지 않은 $\\mathrm{H}^{+}$이 $2$개 남아 있으므로 산성이다. (옳음)",
                      "ㄴ. $10\\,\\mathrm{mL}$당 전체 이온 수는 $\\mathrm{HCl}(aq)$이 $4$개, $\\mathrm{NaOH}(aq)$이 $4$개로 같다. (옳지 않음)",
                      "ㄷ. 모두 섞으면 $\\mathrm{HCl}(aq)$ $40\\,\\mathrm{mL}$($\\mathrm{H}^{+}$ $8$개)와 $\\mathrm{NaOH}(aq)$ $40\\,\\mathrm{mL}$($\\mathrm{OH}^{-}$ $8$개)이므로 중성이다. (옳지 않음)"],
         "why": ["② ㄷ에서 $\\mathrm{NaOH}(aq)$을 더 많이 넣은 Ⅱ만 보고 섞은 용액도 염기성이라고 어림함",
                 "③ $\\mathrm{HCl}(aq)$ $20\\,\\mathrm{mL}$와 $\\mathrm{NaOH}(aq)$ $10\\,\\mathrm{mL}$의 부피 비만 보고 농도가 $2$배라고 봄",
                 "④ ●와 ◇를 바꿔 읽어 Ⅰ을 염기성으로 봄",
                 "⑤ 이온 모형의 기호를 하나도 정하지 않고 부피만으로 판단함"]},

        {"no": 10, "score": 2, "type": "통합과학2 환경과 에너지(발전과 전자기 유도)",
         "stem": [{"t": "다음은 전자기 유도에 대한 실험이다."},
                  {"box": [{"t": "[실험 과정]"},
                           {"t": "(가) 그림과 같이 코일에 검류계를 연결한다."},
                           {"fig": fig_coil()},
                           {"t": "(나) 막대자석을 코일 위의 높이 $h$에서 가만히 놓아 코일을 통과하게 하고, 검류계 바늘이 움직인 최대 눈금을 측정한다."},
                           {"t": "(다) 코일의 감은 수, 막대자석의 종류, 자석을 놓는 높이를 바꾸어 (나)를 반복한다."},
                           {"t": "[실험 결과]"},
                           {"grid": {"cols": [40, 66, 58, 54, 58], "head": 1, "rows": FACTS[10]["rows"]}}]},
                  {"t": ASK + " (단, 막대자석 A와 B는 세기만 다르고 모양과 크기, 질량은 같다.)"},
                  {"t": "ㄱ. ㉠은 $2$보다 작다."},
                  {"t": "ㄴ. Ⅰ과 Ⅳ의 결과를 비교하면 유도 전류의 세기와 코일의 감은 수의 관계를 알 수 있다."},
                  {"t": "ㄷ. 막대자석의 세기는 B가 A보다 세다."}],
         "choices": SET_A, "answer": "②",
         "solution": ["코일을 지나는 자기 선속이 빠르게 변할수록, 코일의 감은 수가 많을수록, 자석이 셀수록 유도 전류가 세다.",
                      "ㄱ. Ⅲ은 Ⅰ보다 높은 곳에서 놓아 자석이 더 빠르게 코일을 지나므로 자기 선속이 더 빠르게 변한다. ㉠은 $2$보다 크다. (옳지 않음)",
                      "ㄴ. Ⅰ과 Ⅳ는 감은 수가 같고 막대자석만 다르므로 감은 수와의 관계는 알 수 없다. 감은 수의 효과는 Ⅰ과 Ⅱ를 비교해야 한다. (옳지 않음)",
                      "ㄷ. 감은 수와 높이가 같은 Ⅰ과 Ⅳ에서 B를 쓴 Ⅳ의 최대 눈금이 더 크므로 B가 A보다 세다. (옳음)"],
         "why": ["① 높이를 바꿔도 자석이 같으면 전류가 같다고 봄",
                 "③ 바꾼 조건이 하나뿐인 실험끼리 비교해야 한다는 것(변인 통제)을 놓침",
                 "④ Ⅰ과 Ⅳ의 차이를 감은 수의 차이로 잘못 읽음",
                 "⑤ ㄱ, ㄴ을 모두 비교 대상 확인 없이 받아들임"]},
    ]


def check(data: list[dict]) -> None:
    """수치 문항 다시 계산, 정답 번호 고르기, 배점 표시."""
    ia, ib = 0.5 * 0.01 * 40, 0.5 * 0.04 * 10
    assert abs(ia - ib) < 1e-12 and abs(ia / 0.1 - 2) < 1e-12 and abs((ia / 0.01) / (ib / 0.04) - 4) < 1e-12     # 4번
    a, b = 111 - 71, 425 - 385
    assert a == 40 and b == 40 and 425 + 71 == 385 + 111                                                          # 5번(대기 전체도 균형)
    h_per, oh_per = 4 / 20, 2 / 10                                                                                # 9번: mL당 H+, OH-
    one = {"H": 20 * h_per - 10 * oh_per, "Cl": 20 * h_per, "Na": 10 * oh_per}
    two = {"OH": 30 * oh_per - 20 * h_per, "Cl": 20 * h_per, "Na": 30 * oh_per}
    assert one == {"H": 2, "Cl": 4, "Na": 2} and two == {"OH": 2, "Cl": 4, "Na": 6}
    assert 40 * h_per == 40 * oh_per                                                                             # 9번 ㄷ: 모두 섞으면 중성
    counts = {m: sum(it["answer"] == m for it in data) for m in "①②③④⑤"}
    assert set(counts.values()) == {2}, counts
    assert [it["no"] for it in data] == list(range(1, 11))
    for it in data:
        marks = sum("[3점]" in x.get("t", "") for x in it["stem"])
        assert marks == (1 if it["score"] == 3 else 0), it["no"]
    print("검산 통과, 정답 번호:", counts)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    data = items()
    check(data)
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    out.write_text(json.dumps({"meta": META, "items": data}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("씀:", out)


if __name__ == "__main__":
    main()
