"""실제 수능·모의고사 문제지 꼴로 학생용 문제지를 조판한다(첫 쪽부터 머리 아래에 문항을 채움).

사용법: python scripts/suneung/suneung_sheet.py <수학|통합과학|영어> <자료.json> <출력폴더> [--title "맨 위 시험 이름"]
  수학·통합과학: 수학 꼴 자료(references/suneung.md, 본보기 examples/suneung/math·science), 영어: 영어 예상 자료(mock_<회>.json과 같은 폴더의 지문 자료).
결과: <출력폴더>/project (save.py가 읽는 캔버스), 쪽 제목 "문제지 n".
머리(시험 이름·교시 타원·영역·홀수형·성명·수험 번호 칸), 둘째 쪽부터 쪽 머리, 마지막 단의 '※ 확인 사항'을 그리고
문항을 차례대로 단에 채운다(한 단 문항 수는 수능 관례: 수학·영어 2, 과탐 3).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
SUNEUNG_PASSED = (11, 20)            # 이날부터 올해 수능은 끝난 것으로 본다(월, 일)


def default_title(today: datetime.date | None = None) -> str:
    """다음에 치를 수능의 학년도. 수능은 11월 셋째 주 무렵(12~19일)이므로 11월 20일부터는 그다음 해 수능.
    평가원 시험이 아니므로 '대비'를 붙인다."""
    today = today or datetime.date.today()
    year = today.year + (2 if (today.month, today.day) >= SUNEUNG_PASSED else 1)
    return f"{year}학년도 대학수학능력시험 대비 실전 모의고사 문제지"


TITLE = default_title()
SUBJECTS = {  # 교시, 영역 제목, 영역 아래 과목, 둘째 쪽부터 머리 글
    "수학": ("제2교시", "수학 영역", "", "수학 영역"),
    "영어": ("제3교시", "영어 영역", "", "영어 영역"),
    "통합과학": ("제4교시", "과학탐구 영역", "통합과학", "통합과학"),
}

A4_W, A4_H = 794, 1123
TOP, BOTTOM, PAD_X = 30, 50, 40
COL_GAP = 28
COL_W = (A4_W - 2 * PAD_X - COL_GAP) / 2
COL_PAD = 12                         # 단 위 여백
RUN_H = 44                           # 둘째 쪽부터 머리 높이
INNER_H = A4_H - TOP - BOTTOM
HWP_SAFE = 40                        # 한글에서 머리가 조금 커져도 두 단 표가 첫 쪽에 남게(두 단 표는 쪽에서 나뉘지 않음)
MATH_SPACE = 110                     # 수학 문항 아래 최소 풀이 자리
SCI_SPACE = 24                       # 과탐 문항 아래 최소 여백(실제 과탐처럼 단마다 두 문항)
EN_GAP = 16                          # 영어 문항 사이 최소 간격
SERIF = "'Noto Serif KR', 'Batang', serif"
INK = "#000000"


def first_head_h(subject: str) -> int:
    return 166 if SUBJECTS[subject][2] else 146


# ---------------------------------------------------------------- 쪽 틀

SANS = "'Noto Sans KR', 'Malgun Gothic', sans-serif"


def label_svg(text: str, w: int, h: int, fs: float, line: float, oval: bool = False, bold: int = 700) -> str:
    """테두리 안 글자(교시 타원, 홀수형, 쪽 번호). hwpx에서 글 상자는 둥근 모양·안쪽 여백이 빠지므로 그림으로 그린다."""
    half = line / 2
    edge = (f'<ellipse cx="{w / 2}" cy="{h / 2}" rx="{w / 2 - half}" ry="{h / 2 - half}"' if oval else
            f'<rect x="{half}" y="{half}" width="{w - line}" height="{h - line}"')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-label="{text}" style="display: block">'
            f'{edge} fill="none" stroke="{INK}" stroke-width="{line}"></{"ellipse" if oval else "rect"}>'
            f'<text x="{w / 2}" y="{h / 2}" text-anchor="middle" dominant-baseline="central" fill="{INK}" '
            f'style="font-family: {SANS}; font-size: {fs}px; font-weight: {bold}">{text}</text></svg>')


def page_box(no: int) -> str:
    return label_svg(str(no), 34 if no < 10 else 42, 30, 20, 2, bold=800)


def id_row() -> str:
    """성명·수험 번호 줄. 격자로 짜야 hwpx에서 표가 되어 칸 선이 한글에서도 빠짐없이 그려진다."""
    line = f"1px solid {INK}"
    label = "font-size: 13px; font-weight: 700; padding-right: 8px; white-space: nowrap"
    digit = f"height: 24px; border-top: {line}; border-bottom: {line}; border-left: {line}"
    cells = [f'<span style="{label}">성명</span>', f'<span style="height: 24px; border: {line}"></span>', "<span></span>",
             f'<span style="{label}">수험 번호</span>']
    for count in (5, 3):
        cells += [f'<span style="{digit}{"; border-right: " + line if k == count - 1 else ""}"></span>' for k in range(count)]
        if count == 5:
            cells.append('<span style="text-align: center; font-size: 13px">-</span>')
    cols = "auto 130px 36px auto repeat(5, 20px) 18px repeat(3, 20px)"
    return (f'<div style="display: grid; grid-template-columns: {cols}; align-items: center; width: fit-content; '
            f'margin: auto auto 0">{"".join(cells)}</div><div style="height: 10px; flex: none"></div>')   # 표 아래 여백은 hwpx로 옮겨지지 않아 빈 줄로 둔다


def first_head(subject: str, title: str) -> str:
    period, area, sub, _ = SUBJECTS[subject]
    oval = label_svg(period, 104, 38, 16, 1.5, oval=True)
    odd = label_svg("홀수형", 72, 32, 16, 2)
    sub_html = (f'<div style="font-size: 18px; font-weight: 700; letter-spacing: 4px; margin-top: 2px">{sub}</div>' if sub else "")
    return (f'<header style="height: {first_head_h(subject)}px; box-sizing: border-box; display: flex; flex-direction: column">'
            f'<div style="display: grid; grid-template-columns: 60px 1fr 60px; align-items: center; height: 30px">'
            f'<span></span><span style="text-align: center; font-size: 12px; letter-spacing: 1px">{title}</span>'
            f'<div style="display: flex; justify-content: flex-end">{page_box(1)}</div></div>'
            f'<div style="display: grid; grid-template-columns: 150px 1fr 150px; align-items: center; margin-top: 6px">'
            f'<div>{oval}</div><div style="text-align: center; font-family: {SERIF}">'
            f'<div style="font-size: 38px; font-weight: 900; letter-spacing: 10px; line-height: 1.15">{area}</div>{sub_html}</div>'
            f'<div style="display: flex; justify-content: flex-end">{odd}</div></div>'
            f'{id_row()}'
            f'<div style="border-top: 4px double {INK}"></div></header>')


def run_head(subject: str, no: int) -> str:
    box, odd = page_box(no), '<span style="font-size: 11px">홀수형</span>'
    left, right = (box, odd) if no % 2 == 0 else (odd, box)
    return (f'<header style="height: {RUN_H}px; box-sizing: border-box; display: grid; grid-template-columns: 1fr auto 1fr; '
            f'align-items: center; border-bottom: 2px solid {INK}">'
            f'<div style="display: flex">{left}</div><b style="font-family: {SERIF}; font-size: 21px; letter-spacing: 6px">{SUBJECTS[subject][3]}</b>'
            f'<div style="display: flex; justify-content: flex-end">{right}</div></header>')


def column(blocks: list[str], extra: str) -> str:
    return f'<div style="display: flex; flex-direction: column; min-width: 0; {extra}">{"".join(blocks)}</div>'


def sheet_page(title: str, head: str, left: str, right: str, body_h: float) -> str:
    from sheet_page import page
    grid = (f'<div style="height: {body_h}px; box-sizing: border-box; flex: none; display: grid; grid-template-columns: {COL_W}px 1px {COL_W}px; column-gap: {(COL_GAP - 1) / 2}px; '
            f'padding-top: {COL_PAD}px; min-height: 0">{left}<div style="background: {INK}"></div>{right}</div>')
    style = f"padding: {TOP}px {PAD_X}px {BOTTOM}px; display: flex; flex-direction: column; color: {INK}"
    return page(title, A4_W, A4_H, style, head + grid)


CHECK_BOX = (f'<div style="border: 1px solid {INK}; padding: 6px 10px; font-size: 12px; line-height: 1.6; margin-top: auto">'
             f'<b>※ 확인 사항</b><div>◦ 답안지의 해당란에 필요한 내용을 정확히 기입(표기)했는지 확인하시오.</div></div>')


# ---------------------------------------------------------------- 수학·과탐 문항

BOGI = re.compile(r"^[ㄱ-ㅎ]\.\s")
FS = 13.5


HEX = re.compile(r"#([0-9A-Fa-f]{6})\b")
LIGHT = 0.7                          # 이보다 밝은 색은 같은 밝기의 회색으로(칠한 면·머리 칸), 어두운 색은 검정으로(선·글자)


def gray_color(m: re.Match) -> str:
    r, g, b = (int(m[1][k:k + 2], 16) for k in (0, 2, 4))
    if r == g == b:                  # 흰색·회색·검정은 그대로: 흰 속(○)이 ●가 되거나 옅은 칠 위 글자가 가려지지 않게
        return m[0]
    level = round(0.299 * r + 0.587 * g + 0.114 * b)
    return f"#{level:02X}{level:02X}{level:02X}" if level >= LIGHT * 255 else INK


def gray_svg(svg: str) -> str:
    """그림 색을 흑백 인쇄용으로. 밝은 색은 같은 밝기의 회색, 어두운 색은 검정, 이미 회색인 색은 그대로 둔다
    (옅은 칠을 검게 바꾸면 그 위 글자가 가려지고, 흰색을 바꾸면 빈 점 ○가 ●로 바뀌어 뜻이 달라진다)."""
    return HEX.sub(gray_color, svg)


def choice_cols(choices: list[str]) -> int:
    longest = max(len(re.sub(r"\\[a-zA-Z]+|\\.|[{}$^_ ]", "", c)) for c in choices)
    return 5 if longest <= 6 else 3 if longest <= 13 else 1


def bogi_box(rows: list[str]) -> str:
    """윗변 가운데에 <보 기>: 글자를 겹쳐 놓지 않고 '선 - 글자 - 선' 줄로 상자 윗변을 만든다(hwpx에 글자가 빠지지 않게)."""
    side = f"flex: 1; height: 8px; border-top: 1px solid {INK}"
    head = (f'<div style="display: flex; align-items: flex-end; height: 16px">'
            f'<span style="{side}; border-left: 1px solid {INK}"></span>'
            f'<span style="padding: 0 6px; font-size: 12.5px; line-height: 16px">&lt;보 기&gt;</span>'
            f'<span style="{side}; border-right: 1px solid {INK}"></span></div>')
    return (f'<div style="margin: 6px 0 4px">{head}<div style="border: 1px solid {INK}; border-top: none; padding: 4px 12px 6px">'
            f'{"".join(rows)}</div></div>')


STEP = re.compile(r"^\([가-하]\)\s")
TABLE_PX = 12


def grid_html(g: dict, note: str = "") -> str:
    """자료 표: hwpx 변환기가 table 태그를 옮기지 못하므로 격자로 짠다. head 줄은 옅은 바탕의 머리 칸."""
    from mathtext import mixed
    cell = f"border-right: 1px solid {INK}; border-bottom: 1px solid {INK}; padding: 2px 3px; text-align: center; line-height: 1.5"
    body = "".join(f'<span style="{cell}{"; background: #EDEDED" if r < g.get("head", 0) else ""}">{"&nbsp;" if c in ("", None) else mixed(str(c))}</span>'
                   for r, row in enumerate(g["rows"]) for c in row)
    cols = " ".join(f"{w}px" for w in g["cols"])
    out = (f'<div style="display: grid; grid-template-columns: {cols}; font-size: {g.get("px", TABLE_PX)}px; '
           f'border-top: 1px solid {INK}; border-left: 1px solid {INK}; width: fit-content; margin: 0 auto">{body}</div>')
    if note:
        out += f'<div style="font-size: 11.5px; text-align: right; padding-top: 2px">{mixed(note)}</div>'
    return out


def talk_html(rows: list[list[str]]) -> str:
    """학생 대화: 말 상자를 나란히, 이름은 상자 아래."""
    from mathtext import mixed
    box = f"border: 1px solid {INK}; border-radius: 8px; padding: 4px 6px; font-size: 12px; line-height: 1.55; text-align: left; flex: 1"
    cols = "".join(f'<div style="display: flex; flex-direction: column; gap: 3px"><div style="{box}">{mixed(s)}</div>'
                   f'<div style="text-align: center; font-size: 12px">{who}</div></div>' for who, s in rows)
    return f'<div style="display: grid; grid-template-columns: repeat({len(rows)}, minmax(0, 1fr)); column-gap: 6px; padding: 6px 0">{cols}</div>'


def part_html(x: dict) -> str:
    """발문 조각 하나: fig(SVG), grid(표), box(실험 상자), pair((가)(나) 나란히), talk(학생 대화)."""
    if "fig" in x:
        return f'<div style="padding: 6px 0 4px">{gray_svg(x["fig"])}</div>'
    if "grid" in x:
        return f'<div style="padding: 6px 0 4px">{grid_html(x["grid"], x.get("note", ""))}</div>'
    if "box" in x:
        return f'<div style="border: 1px solid {INK}; padding: 4px 10px 6px; margin: 6px 0; font-size: 13px">{stem_lines(x["box"])}</div>'
    if "pair" in x:
        caps = x.get("caps", [""] * len(x["pair"]))
        if len(caps) != len(x["pair"]):
            raise ValueError(f"pair 칸 {len(x['pair'])}개와 제목(caps) {len(caps)}개의 수가 다름")
        cols = "".join(f'<div style="display: flex; flex-direction: column; justify-content: flex-end; align-items: center">'
                       f'{"".join(part_html(p) for p in side)}<div style="text-align: center; font-size: 12.5px">{cap}</div></div>'
                       for side, cap in zip(x["pair"], caps))
        # 칸 너비는 내용에 맞추고 남는 자리는 칸마다 고르게 늘린다(auto 칸은 저절로 늘어남). 칸 사이를 띄우지 않아야
        # hwpx 추출기가 칸 번호를 바르게 매기고(칸이 왼쪽부터 붙어 있다고 봄), 그림이 칸보다 넓어 한글에서 잘리지 않는다.
        return f'<div style="display: grid; grid-template-columns: repeat({len(x["pair"])}, auto); column-gap: 6px; padding: 4px 0">{cols}</div>'
    if "talk" in x:
        return talk_html(x["talk"])
    raise ValueError(f"모르는 발문 조각: {list(x)}")


def stem_lines(stem: list[dict]) -> str:
    from mathtext import mixed
    lines, bogi = [], []
    for x in stem:
        if "t" not in x and "eq" not in x:
            if bogi:
                lines.append(bogi_box(bogi))
                bogi = []
            lines.append(part_html(x))
            continue
        if "eq" in x:
            if bogi:
                lines.append(bogi_box(bogi))
                bogi = []
            eq = mixed(x["eq"]).replace("<mtable ", '<mtable displaystyle="true" ')   # 경우 식 안 분수도 수능처럼 보통 크기
            lines.append(f'<div style="padding: 4px 0 4px 10px">{eq}</div>')
            continue
        t = x["t"].strip()
        if t in ("<보기>", "<보 기>", "〈보기〉"):
            continue
        if BOGI.match(t):
            bogi.append(f'<p style="margin: 0; padding-left: 18px; text-indent: -18px">{mixed(t)}</p>')
            continue
        if bogi:
            lines.append(bogi_box(bogi))
            bogi = []
        hang = "; padding-left: 22px; text-indent: -22px" if STEP.match(t) else ""         # (가) (나) 실험 단계는 내어쓰기
        lines.append(f'<p style="margin: 0{hang}">{mixed(t)}</p>')
    if bogi:
        lines.append(bogi_box(bogi))
    return "".join(lines)


TYPE = {"수학": (13.5, 1.85, "left"), "통합과학": (12, 1.55, "justify")}          # 글자 크기(px), 줄 간격: 과탐은 평가원 실측(본문 11.2pt, 줄 간격 1.49em)처럼 빽빽하게


def math_item(it: dict, label: str = "", fs: float = FS, lh: float = 1.85, align: str = "justify") -> str:
    from graphs import graph
    from mathtext import mixed
    from parts import CIRCLED
    fig = f'<div style="text-align: center; padding: 8px 0 2px">{gray_svg(graph(it["figure"]))}</div>' if it.get("figure") else ""
    ch = ""
    if it["choices"]:
        n = choice_cols(it["choices"])
        box = ("display: flex; justify-content: space-between; column-gap: 8px" if n == 5 else
               f"display: grid; grid-template-columns: repeat({n}, minmax(0, 1fr)); row-gap: 2px")
        ch = (f'<div style="{box}; padding-top: 8px; padding-right: 6px">'
              + "".join(f'<span style="white-space: nowrap">{CIRCLED[k]}&nbsp;&nbsp;{mixed(c)}</span>' for k, c in enumerate(it["choices"])) + "</div>")
    lab = f'<div style="font-size: 12.5px; font-weight: 700; padding-bottom: 6px">{label}</div>' if label else ""
    return (f'<section data-item style="flex: 1 1 0; font-family: {SERIF}; font-size: {fs}px; line-height: {lh}; text-align: {align}; '
            f'word-break: keep-all">{lab}<div style="display: grid; grid-template-columns: 24px minmax(0, 1fr)">'
            f'<b style="font-size: 15px">{it["no"]}.</b><div>{stem_lines(it["stem"])}{fig}{ch}</div></div></section>')


BOGI_HEADS = ("<보기>", "<보 기>", "〈보기〉")


def with_points(it: dict) -> dict:
    """3·4점 문항은 발문 끝 글 줄에 [n점]을 붙인다. <보기>가 있으면 상자 안 ㄷ 줄이 아니라 그 앞의 발문 줄 끝에
    (수능처럼 "…고른 것은? [3점]"). 배점이 이미 적혀 있거나 2점이면 gen_math_set.with_points가 score와 같은지만 본다."""
    from gen_math_set import POINTS
    from gen_math_set import with_points as checked
    written = any("t" in x and POINTS.search(x["t"]) for x in it["stem"])
    if written or it.get("score") not in (3, 4):
        return checked(it)
    asks = [k for k, x in enumerate(it["stem"]) if "t" in x and not BOGI.match(x["t"].strip()) and x["t"].strip() not in BOGI_HEADS]
    if not asks:
        raise ValueError(f'{it["no"]}번: 배점 [{it["score"]}점]을 붙일 발문 글 줄(t)이 없음')
    last = asks[-1]
    return {**it, "stem": [{**x, "t": x["t"] + f' [{it["score"]}점]'} if k == last else x for k, x in enumerate(it["stem"])]}


def math_blocks(data: dict, subject: str) -> list[str]:
    out, short_seen = [], False
    for it in data["items"]:
        label = ""
        if subject == "수학" and it["no"] == 1 and it["choices"]:
            label = "5지선다형"
        if subject == "수학" and not it["choices"] and not short_seen:
            label, short_seen = "단답형", True
        out.append(math_item(with_points(it), label, *TYPE[subject]))
    return out


# ---------------------------------------------------------------- 단 채우기

def measure(blocks: list[str]) -> list[float]:
    import edge
    from sheet_page import FONTS
    body = "".join(f'<div class="m" style="width: {COL_W}px; display: flex; flex-direction: column">{b}</div>' for b in blocks)
    doc = (f'<!doctype html><html><head><meta charset="utf-8">{FONTS}</head>'
           f"<body style=\"margin: 0; font-family: 'Noto Sans KR', sans-serif; word-break: keep-all\">{body}</body></html>")
    return edge.measure(doc, "() => [...document.querySelectorAll('.m')].map(e => e.getBoundingClientRect().height)")


def allocate(heights: list[float], first_room: float, rest_room: float, space: float, tail: float, per_col: int, hard_last: bool,
             fill_first: bool = False) -> list[list[int]]:
    """문항 차례대로 왼쪽 단 → 오른쪽 단 → 다음 쪽. 첫 쪽은 머리 아래 높이. 마지막 문항 뒤에는 확인 사항(tail) 자리.
    per_col: 한 단에 넣는 최대 문항 수(수능 관례). hard_last: 단 수가 홀수면 끝 문항들을 한 단에 하나씩(수능 수학의 마지막 고난도 문항처럼)."""
    cols: list[list[int]] = []
    k = 0
    while k < len(heights):
        room = first_room if len(cols) < 2 else rest_room
        used, col = 0.0, []
        while k < len(heights):
            need = heights[k] + space + (tail if k == len(heights) - 1 else 0)
            if col and (used + need > room or len(col) >= per_col):
                break
            used += need
            col.append(k)
            k += 1
        cols.append(col)
    if hard_last:
        while len(cols) % 2:
            k = max((i for i, c in enumerate(cols) if len(c) > 1), default=None)
            if k is None:
                break
            cols[k:k + 1] = [cols[k][:-1], cols[k][-1:]]
        return cols
    if fill_first and len(cols) % 2 == 0:          # 과탐: 앞쪽 단부터 꽉 채운다(평가원 과탐 배치)
        return cols
    return balance(cols, heights, first_room, rest_room, space, tail, per_col)


def balance(cols: list[list[int]], heights: list[float], first_room: float, rest_room: float, space: float, tail: float, per_col: int) -> list[list[int]]:
    """빈 단이 없게: 쪽 수는 그대로 두고, 차례를 지키며 모든 단에 문항을 나눠 가장 꽉 찬 단의 비율이 가장 작게(수능처럼 단마다 고르게)."""
    n = len(heights)
    c = len(cols) + len(cols) % 2
    c = min(c, n)
    rooms = [first_room if j < 2 else rest_room for j in range(c)]
    need = [h + space for h in heights]
    need[-1] += tail
    pre = [0.0]
    for x in need:
        pre.append(pre[-1] + x)
    inf = float("inf")
    best = [[inf] * (n + 1) for _ in range(c + 1)]
    cut = [[0] * (n + 1) for _ in range(c + 1)]
    best[0][0] = 0.0
    for j in range(1, c + 1):
        for i in range(j, n + 1):
            for s in range(j - 1, i):
                load = (pre[i] - pre[s]) / rooms[j - 1]
                if (load > 1 and i - s > 1) or i - s > per_col:
                    continue
                v = max(best[j - 1][s], load)
                if v < best[j][i]:
                    best[j][i], cut[j][i] = v, s
    if best[c][n] == inf:
        return cols
    out, i = [], n
    for j in range(c, 0, -1):
        s = cut[j][i]
        out.append(list(range(s, i)))
        i = s
    return out[::-1]


SLOT = re.compile(r"\( ([①②③④⑤]) \)")


def english_block(html: str) -> str:
    """영어 문항 하나: 끼울 자리 "( ② )"가 줄 끝에서 "( ②"와 ")"로 갈라지지 않게 안쪽 빈칸을 줄바꿈 없는 빈칸으로 바꾼다(한글도 지킴)."""
    return f'<div style="flex: none">{SLOT.sub("(&nbsp;\\1&nbsp;)", html)}</div>'


def too_tall(cols: list[list[int]], heights: list[float], first_room: float, rest_room: float, space: float, tail: float) -> None:
    """단마다 문항 높이 합이 단 높이를 넘으면 멈춘다(단보다 긴 문항은 단 나누기가 홀로 한 단에 두므로 넘친다).
    한글용 여유(HWP_SAFE)를 넘침 검사 전에 지킨다."""
    last = len(heights) - 1
    for j, col in enumerate(cols):
        used = sum(heights[k] + space + (tail if k == last else 0) for k in col)
        if len(col) == 1:            # 문항 하나뿐인 단은 아래 풀이 자리(최소 간격)가 줄어도 넘치지 않는다
            used -= space
        room = first_room if j < 2 else rest_room
        if used > room:
            nos = ", ".join(str(k + 1) for k in col)
            raise ValueError(f"{nos}번 문항이 든 단이 넘침(높이 {used:.0f}px, 단 {room:.0f}px): 그 문항의 자료·그림·글을 줄인다")


def load_blocks(subject: str, data_file: Path) -> tuple[list[str], dict]:
    if subject == "영어":
        from gen_mock import SheetTypeset, item_html, load_mock
        mock, items = load_mock(str(data_file))
        ts = SheetTypeset("영어")
        # 학원 자료식 출처 머리말([… 변형])은 수능 문제지에 없다: 출처를 비우면 조판기가 붙이지 않는다
        return [english_block(item_html({**it, "source": ""}, ts)) for it in items], mock.get("meta", {})
    data = json.loads(data_file.read_text(encoding="utf-8"))
    return math_blocks(data, subject), data["meta"]


def build(subject: str, data_file: Path, title: str) -> tuple[dict[str, tuple[str, str]], dict]:
    blocks, meta = load_blocks(subject, data_file)
    space = {"영어": EN_GAP, "수학": MATH_SPACE}.get(subject, SCI_SPACE)
    heights = measure(blocks)
    tail = measure([CHECK_BOX])[0] + 12
    first_h, rest_h = INNER_H - first_head_h(subject) - HWP_SAFE, INNER_H - RUN_H - HWP_SAFE
    per_col = {"수학": 2, "영어": 2}.get(subject, 3)          # 수능 관례: 수학 한 쪽 4문항까지, 영어 독해 단마다 2문항, 과탐 한 쪽 5문항 안팎
    cols = allocate(heights, first_h - COL_PAD, rest_h - COL_PAD, space, tail, per_col, subject == "수학", subject == "통합과학")
    if len(cols) % 2:
        cols.append([])
    too_tall(cols, heights, first_h - COL_PAD, rest_h - COL_PAD, space, tail)
    pages = len(cols) // 2
    last_col = max(i for i, c in enumerate(cols) if c)

    def col_html(i: int) -> str:
        parts = [blocks[k] for k in cols[i]]
        if i == last_col:
            parts.append(CHECK_BOX)
            extra = "gap: 14px" if subject == "영어" else ""
        else:
            extra = "justify-content: space-between; gap: 14px" if subject == "영어" and len(parts) > 1 else ""
        return column(parts, extra)
    files: dict[str, tuple[str, str]] = {}
    for p in range(pages):
        name = "Main.dc.html" if p == 0 else f"S{p + 1}.dc.html"
        ptitle = f"문제지 {p + 1}"
        head = first_head(subject, title) if p == 0 else run_head(subject, p + 1)
        files[name] = (ptitle, sheet_page(ptitle, head, col_html(2 * p), col_html(2 * p + 1), first_h if p == 0 else rest_h))
    print("단마다 문항:", " | ".join(",".join(str(k + 1) for k in c) or "-" for c in cols))
    return files, meta


def use_parts(subject: str) -> None:
    """스킬 부품(수식·그림·영어 문항 조판·높이 재기)을 부를 수 있게 한다. 과목 색 이름표는 영어 외에는 수학 것을 쓴다."""
    os.environ["TUTOR_SUBJECT"] = "영어" if subject == "영어" else "수학"
    for d in ("common", "english", "korean", "math"):
        if str(SCRIPTS / d) not in sys.path:
            sys.path.insert(0, str(SCRIPTS / d))


def write(subject: str, files: dict[str, tuple[str, str]], meta: dict, out: str, kind: str) -> None:
    from gen_english import write_canvas
    name = f"{subject} 실전 모의고사 {kind}(수능 꼴)"
    write_canvas(files, [list(files)], {**meta, "canvas_title": name, "canvas_note": name}, out)
    print(f"{subject} {kind}: {len(files)}쪽")


def main() -> None:
    ap = argparse.ArgumentParser(description="수능·모의고사 문제지 꼴 학생용 문제지")
    ap.add_argument("subject", choices=list(SUBJECTS))
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--title", default=TITLE)
    a = ap.parse_args()
    use_parts(a.subject)
    files, meta = build(a.subject, Path(a.data).resolve(), a.title)
    write(a.subject, files, meta, a.out, "문제지")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
