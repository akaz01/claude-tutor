"""실제 수능·모의고사 문제지 꼴로 학생용 문제지를 조판한다(첫 쪽부터 머리 아래에 문항을 채움).

사용법: python scripts/suneung/suneung_sheet.py <국어|수학|영어|한국사|통합사회|통합과학> <자료.json> <출력폴더> [--title "맨 위 시험 이름"]
        [--no-exam-marks] [--per-col <수>] [--compact]
  수학·한국사·통합사회·통합과학: {meta, items}(references/suneung.md, 본보기 examples/suneung/<과목>), 국어: {meta, sets}(suneung_korean.py가 흘려 짠다),
  영어: 영어 예상 자료(mock_<회>.json과 같은 폴더의 지문 자료).
결과: <출력폴더>/project (save.py가 읽는 캔버스), 쪽 제목 "문제지 n".
머리(시험 이름·교시 타원·영역·홀수형·성명·수험 번호 칸), 둘째 쪽부터 쪽 머리, 마지막 단의 '※ 확인 사항'을 그리고
문항을 차례대로 단에 채운다(한 단 문항 수는 수능 관례: 수학·영어 2, 한국사·통합사회·통합과학 3까지 앞 단부터, 국어는 지문을 줄 단위로 흘림).
학원 시험지 선택(기본은 수능 꼴 그대로, 사용자 2026-12-12): --no-exam-marks 교시 타원·홀수형 빼기,
--per-col 한 단 최대 문항 수(짧은 문항이 많아 빈자리가 클 때, 넘침은 too_tall·check_pages가 그대로 막음), --compact 영어 글자 한 단계 줄이기.
"""
from __future__ import annotations

import argparse
import base64
import datetime
import html as htmllib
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
SUBJECTS = {  # 교시, 영역 제목, 영역 아래 과목, 둘째 쪽부터 머리 글(2028학년도 수능 체제)
    "국어": ("제1교시", "국어 영역", "", "국어 영역"),
    "수학": ("제2교시", "수학 영역", "", "수학 영역"),
    "영어": ("제3교시", "영어 영역", "", "영어 영역"),
    "한국사": ("제4교시", "한국사 영역", "", "한국사 영역"),
    "통합사회": ("제4교시", "사회탐구 영역", "통합사회", "통합사회"),
    "통합과학": ("제4교시", "과학탐구 영역", "통합과학", "통합과학"),
}
FILL_FIRST = ("한국사", "통합사회", "통합과학")   # 앞 단부터 꽉 채우는 과목(평가원 탐구·한국사 배치)

A4_W, A4_H = 794, 1123
TOP, BOTTOM, PAD_X = 30, 50, 40
COL_GAP = 28
COL_W = (A4_W - 2 * PAD_X - COL_GAP) / 2
CHOICE_INSET = 34                                   # 선지 줄 왼쪽 번호 칸·오른쪽 여백(px)
COL_PAD = 12                         # 단 위 여백
RUN_H = 44                           # 둘째 쪽부터 머리 높이
INNER_H = A4_H - TOP - BOTTOM
HWP_SAFE = 40                        # 한글에서 머리가 조금 커져도 두 단 표가 첫 쪽에 남게(두 단 표는 쪽에서 나뉘지 않음)
MATH_SPACE = 110                     # 수학 문항 아래 최소 풀이 자리
SCI_SPACE = 34                       # 탐구·한국사 문항 아래 최소 여백. 평가원 실측(한국사 중앙 41~52pt, 사회·과학 22~46pt)처럼 넉넉히:
                                     # 24px로는 문항끼리 딱 붙어 보였다(12-12 사용자 "문항끼리 너무 좁게 딱 붙여놓지말고 여유를 둬")
SPACE = {"한국사": 40, "통합사회": 38}  # 과목별 최소 여백(한국사는 실측 중앙값이 가장 큼)
EN_GAP = 22                          # 영어 문항 사이 최소 간격(실측 중앙 21.9pt)
SHOW_EXAM_MARKS = True               # 교시 타원·홀수형. 학원 시험지는 --no-exam-marks로 뺀다(사용자 2026-12-12 "제3교시, 홀수형 없애")
PER_COL = {"수학": 2, "영어": 2}       # 한 단 최대 문항 수(수능 관례: 수학 한 쪽 4문항, 영어 독해 단마다 2문항, 나머지 3). --per-col로 바꾼다
MAX_PER_COL = 6
COMPACT = False                      # --compact: 영어 글자를 한 단계 더 줄여 쪽 수를 줄인다(12-12 학원 80문항 25쪽→20쪽)
COMPACT_SIZES = {"body_px": 11.2, "body_lh": 1.34, "stem_px": 10.9, "stem_lh": 1.5, "num_px": 12.8, "note_px": 10.2}
SERIF = "'Noto Serif KR', 'Batang', serif"
INK = "#000000"
TINT = "#E3E3E3"                     # 자료 틀 머리 띠(흑백 인쇄에서 옅은 회색)
CLIPART = SCRIPTS.parent / "assets" / "clipart"     # 인물 그림(OpenMoji, CC BY-SA 4.0: 쓸 때마다 출처를 적는다)
CLIP_CREDIT = "인물 그림: OpenMoji, CC BY-SA 4.0"
PHOTO_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
ASSET_DIR: Path | None = None        # 사진 경로의 기준(자료 json이 있는 폴더). build가 정한다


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
    oval = label_svg(period, 104, 38, 16, 1.5, oval=True) if SHOW_EXAM_MARKS else ""
    odd = label_svg("홀수형", 72, 32, 16, 2) if SHOW_EXAM_MARKS else ""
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
    box, odd = page_box(no), ('<span style="font-size: 11px">홀수형</span>' if SHOW_EXAM_MARKS else "")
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


def choice_cols(choices: list[str], fs: float = FS, room: float | None = None) -> int:
    """선지를 한 줄에 몇 개 놓을지(5·3·1). 글자 수로 고르고, 어림 폭이 자리(room, 기본은 단에서 번호 칸·여백을 뺀 너비)에
    들어갈 때만 늘어놓는다. ⓐ: 같은 표지가 붙으면 글자 수는 짧아도 넓다(리뷰 12-12).
    어림 폭은 브라우저 실측(12-12)에 맞춘 값: 번호와 빈칸 1.6em, 한글·자모·기호 1em, 쉼표·쌍점·빈칸 0.3em, 괄호 0.4em, 그 밖 0.55em."""
    bare = [re.sub(r"</?u>|\\[a-zA-Z]+|\\.|[{}$^_]", "", c) for c in choices]
    longest = max(len(b.replace(" ", "")) for b in bare)
    widths = [(1.6 + sum(char_em(ch) for ch in b)) * fs for b in bare]
    room = COL_W - CHOICE_INSET if room is None else room
    if longest <= 6 and sum(widths) + CHOICE_GAP * fs * (len(widths) - 1) <= room:
        return 5
    return 3 if longest <= 13 and 3 * max(widths) + 16 <= room else 1


CHOICE_GAP = 0.8        # 한 줄 다섯 선지 사이에 둘 최소 빈칸(em; 과탐 ㄱ~ㄱ,ㄴ,ㄷ 줄은 0.87em로 한 줄, 국어 13번 꼴 0.74em은 세 칸): 8px로는 'ㄱ, ㄴ ② ㄱ, ㄹ'처럼 붙어 보였다(12-12)


def char_em(ch: str) -> float:
    if ord(ch) > 0x2000:
        return 1
    return 0.3 if ch in " ,.:" else 0.4 if ch in "()" else 0.55


def bogi_box(rows: list[str]) -> str:
    """윗변 가운데에 <보 기>: 글자를 겹쳐 놓지 않고 '선 - 글자 - 선' 줄로 상자 윗변을 만든다(hwpx에 글자가 빠지지 않게)."""
    side = f"flex: 1; height: 8px; border-top: 1px solid {INK}"
    head = (f'<div style="display: flex; align-items: flex-end; height: 16px">'
            f'<span style="{side}; border-left: 1px solid {INK}"></span>'
            f'<span style="padding: 0 6px; font-size: 12.5px; line-height: 16px">&lt;보 기&gt;</span>'
            f'<span style="{side}; border-right: 1px solid {INK}"></span></div>')
    return (f'<div style="margin: 6px 0 4px">{head}<div style="border: 1px solid {INK}; border-top: none; padding: 4px 12px 6px">'
            f'{"".join(rows)}</div></div>')


STEP = re.compile(r"^(\([가-하]\)|○)\s")
MARK_LINE = re.compile(r"^[㉠-㉭ⓐ-ⓩ]\s")                   # 상자 안 "㉠ 사건…" 줄(12-12: 양쪽 정렬로 둘째 낱말 사이가 크게 벌어짐)
SPEAKER = re.compile(r"^(?!단\s?:|조건\s?:)((?:[가-힣]{1,3}(?: ?[A-Z0-9])?|[A-Z])\s?:\s)")       # 대화 줄 "갑: …": 둘째 줄부터 이름 뒤에 맞춘다(12-12 리뷰)
SOURCE = re.compile(r"^[-–—―]\s*.+?\s*[-–—―]$")              # 출처 줄 "- 『고려사』 -"(빈칸 없거나 긴 줄표여도): 자료 바로 아래 오른쪽


def rich(text: str) -> str:
    """글 줄 → HTML: 수식($…$)과 빈칸은 mixed가, 밑줄 <u>…</u>만 태그로 되살린다(다른 태그는 글자 그대로)."""
    from mathtext import mixed
    html = mixed(text).replace("&lt;u&gt;", '<u style="text-underline-offset: 3px">').replace("&lt;/u&gt;", "</u>")
    for head in ("&lt;보기&gt;", "&lt;보 기&gt;"):                     # '<보기>'가 줄 끝에서 '<'만 남지 않게
        html = html.replace(head, f'<span style="white-space: nowrap">{head}</span>')
    return keep_marks(outside_tags(html, lambda s: NOBREAK.sub(r'<span style="white-space: nowrap">\g<0></span>', s)))


RANGE = re.compile(r"\([가-하A-Z]\)\s?[~～]\s?\([가-하A-Z]\)|[가-힣A-Z][~～][가-힣A-Z](?=[국의은는이가와을를에도로과만,.)\s]|$)")   # (가)~(다), 갑~병: 줄에서 갈리지 않게
NOBREAK = re.compile(RANGE.pattern + r"|[^\s<>]+\s\[\d(?:\.\d)?점\]")      # 배점 [2점]이 앞 낱말과 함께 넘어가게: 혼자 한 줄에 남지 않게(12-12 리뷰)
MARKED = re.compile(r"([ⓐ-ⓩ㉠-㉭])(<u [^>]*>[^<]{1,8}</u>[^\s<]*)")       # 긴 밑줄 구절은 줄을 넘겨야 하므로 짧은 낱말만


def keep_marks(html: str) -> str:
    """ⓐ<u>낱말</u>을 한 덩이로: 양쪽 정렬이 표지와 밑줄 낱말 사이를 벌리지 않고, 둘이 다른 줄로 갈리지도 않게(12-12 리뷰)."""
    return outside_tags(html, lambda s: s, marked=True)


TAGGED = re.compile(r"(<math\b[\s\S]*?</math>|<(?!u |/u>)[^>]+>)")


def outside_tags(html: str, fn, marked: bool = False) -> str:
    """fn을 태그와 수식(<math>…</math>) 밖의 글 조각에만 쓴다: 속성(data-tex) 안의 글이 꾸밈으로 깨지지 않게(12-12 코드 리뷰).
    marked: ⓐ<u>낱말</u>(뒤에 붙은 조사까지) 묶기. <u> 태그는 글 조각에 남겨 두어 MARKED가 볼 수 있게 한다."""
    parts = TAGGED.split(html)
    out = [p if k % 2 else fn(p) for k, p in enumerate(parts)]
    if marked:
        out = [p if k % 2 else MARKED.sub(r'<span style="display: inline-block; text-indent: 0">\1\2</span>', p) for k, p in enumerate(out)]
    return "".join(out)
TABLE_PX = 12


def grid_html(g: dict, note: str = "") -> str:
    """자료 표: hwpx 변환기가 table 태그를 옮기지 못하므로 격자로 짠다. head 줄은 옅은 바탕의 머리 칸."""
    from mathtext import mixed
    cell = (f"border-right: 1px solid {INK}; border-bottom: 1px solid {INK}; padding: 2px 3px; text-align: center; line-height: 1.5; "
            "display: flex; align-items: center; justify-content: center")       # 두 줄 머리 칸 옆 한 줄 칸도 세로 가운데(12-12 리뷰)
    body = "".join(f'<span style="{cell}{"; background: #EDEDED" if r < g.get("head", 0) else ""}">{"&nbsp;" if c in ("", None) else mixed(str(c))}</span>'
                   for r, row in enumerate(g["rows"]) for c in row)
    cols = " ".join(f"minmax(0, {w}fr)" for w in g["cols"])            # 칸 너비는 비율로: 합이 단보다 넓어도 단 안에 들어온다
    out = (f'<div style="display: grid; grid-template-columns: {cols}; font-size: {g.get("px", TABLE_PX)}px; '
           f'border-top: 1px solid {INK}; border-left: 1px solid {INK}; width: {sum(g["cols"])}px; max-width: 100%; '
           f'box-sizing: border-box; margin: 0 auto">{body}</div>')
    if note:
        out += f'<div style="font-size: 11.5px; text-align: right; padding-top: 2px">{mixed(note)}</div>'
    return out


def talk_html(rows: list[list[str]]) -> str:
    """학생 대화: 말 상자를 나란히, 이름은 상자 아래."""
    box = f"border: 1px solid {INK}; border-radius: 8px; padding: 4px 6px; font-size: 12px; line-height: 1.55; text-align: left; flex: 1"
    cols = "".join(f'<div style="display: flex; flex-direction: column; gap: 3px"><div style="{box}">{rich(s)}</div>'
                   f'<div style="text-align: center; font-size: 12px">{rich(who)}</div></div>' for who, s in rows)
    return f'<div style="display: grid; grid-template-columns: repeat({len(rows)}, minmax(0, 1fr)); column-gap: 6px; padding: 6px 0">{cols}</div>'


def data_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def photo_file(rel: str) -> Path:
    """사진 경로(자료 json 폴더 기준 상대 경로)를 실제 파일로. 없는 파일·모르는 꼴은 멈춘다(문제지에 빈칸이 생기지 않게)."""
    base = (ASSET_DIR or Path.cwd()).resolve()
    if Path(rel).suffix.lower() not in PHOTO_TYPES:
        raise ValueError(f"사진은 jpg·png만: {rel}")
    path = (base / rel).resolve()
    if not mock_check().PHOTO.match(rel) or not path.is_relative_to(base):   # 자료 폴더 밖 파일이 문제지에 들어가지 않게(12-12 코드 리뷰)
        raise ValueError(f"사진 경로는 자료 json 폴더 안의 상대 경로만: {rel}")
    if not path.is_file():
        raise ValueError(f"사진 파일이 없음: {rel} (자료 json이 있는 폴더 기준 상대 경로)")
    return path


def img_html(x: dict) -> str:
    """사진 한 장: 흑백으로, 아래에 이름(cap). 너비 w(px). 작가·사용권(credit)은 문제지에 찍지 않고 해설지 끝
    '자료 출처' 칸에 모은다(12-12 사용자: 문제지 출처는 빼고 해설 자료에 출처 칸을 따로, 사용권은 출처 표시를 요구함)."""
    path = photo_file(x["img"])
    cap = (f'<div style="font-size: 11.5px; line-height: 1.4; text-align: center; padding-top: 2px">{rich(x["cap"])}</div>'
           if x.get("cap") else "")
    return (f'<div style="display: flex; flex-direction: column; align-items: center; padding: 4px 0 2px">'
            f'<img src="{data_uri(path, PHOTO_TYPES[path.suffix.lower()])}" alt="{(alt := htmllib.escape(plain(x.get("cap") or "사진")))}" aria-label="{alt}" '
            f'style="display: block; width: {x.get("w", 120)}px; height: auto; filter: grayscale(1)">{cap}</div>')


def plain(s: str) -> str:
    """꾸밈 기호(<u>…</u>, $…$)를 뺀 날 글(출처 줄·대체 글용)."""
    return re.sub(r"<[^>]+>|\$", "", s)


def has_part(obj, key: str) -> bool:
    if isinstance(obj, dict):
        return key in obj or any(has_part(v, key) for v in obj.values())
    return isinstance(obj, list) and any(has_part(v, key) for v in obj)


def license_urls(credits: list[str]) -> list[str]:
    """출처 글에 나온 CC 사용권마다 전문 주소 하나(CC BY-SA는 사용권 주소를 함께 적으라고 한다). 나라 판(KR)은 그 주소로.
    표기는 check_mock.CC_LICENSE 하나로 읽는다(검사기가 읽지 못하는 CC 표기를 틀림으로 알린다)."""
    pat = mock_check().CC_LICENSE
    return list(dict.fromkeys(f"creativecommons.org/licenses/{m[1].lower()}/{m[2]}" + (f"/{m[3].lower()}" if m[3] else "")
                              for c in credits for m in pat.finditer(c)))


def photo_credits(obj) -> list[str]:
    """자료 안 모든 사진의 '이름 – 작가, 사용권'(나온 차례, 같은 것은 한 번)."""
    found: list[str] = []
    def walk(v):
        if isinstance(v, dict):
            if "img" in v and v.get("credit"):
                found.append(f'{plain(v["cap"])} – {v["credit"]}' if v.get("cap") else v["credit"])
            for w in v.values():
                walk(w)
        elif isinstance(v, list):
            for w in v:
                walk(w)
    walk(obj)
    return list(dict.fromkeys(found))


def sources_html(credits: list[str], scenes: bool = False) -> str:
    """해설지 끝 '자료 출처' 칸: 사진마다 '이름 – 작가, 사용권', 인물 그림 출처, 쓴 CC 사용권 주소. 없으면 빈 글.
    문제지에는 출처를 찍지 않는다(12-12 사용자: "이런 출처 다 빼도 됨. 차라리 해설 자료에 출처 칸을 따로 빼서 거기에 표기").
    사진은 흑백·크기 조정을 했으므로 바꾼 것을 밝힌다(CC BY-SA 4.0 3(a)(1)(B))."""
    urls = license_urls(credits + ([CLIP_CREDIT] if scenes else []))
    if not credits and not scenes:
        return ""
    rows = ([f"사진(흑백으로 바꾸고 크기를 조정함)"] + [f"· {c}" for c in credits] if credits else []) + ([CLIP_CREDIT] if scenes else [])
    rows += ["사용권 전문"] + [f"· {u}" for u in urls] if urls else []
    body = "".join(f'<div style="text-align: left">{htmllib.escape(r)}</div>' for r in rows)
    return (f'<div style="border: 1px solid {INK}; padding: 4px 8px 5px; margin-top: 10px; font-size: 11px; line-height: 1.6">'
            f'<b>자료 출처</b>{body}</div>')


TAIL = ('<svg width="9" height="14" viewBox="0 0 9 14" aria-label="말풍선 꼬리" style="display: block; margin-top: 12px{flip}">'
        f'<path d="M9,1 L1,7 L9,13" fill="#FFFFFF" stroke="{INK}" stroke-width="1"/></svg>')


def scene_html(rows: list[dict]) -> str:
    """인물 대화 장면: 얼굴 그림 + 네모 말풍선(11-18 결정: 말풍선은 네모). 둘째 사람부터 좌우를 번갈아 놓아
    누가 말하는지 바로 보이게 한다(수능 한국사·사회의 대화 장면). 그림 출처는 해설지 끝 자료 출처 칸에 적는다."""
    out = []
    for k, r in enumerate(rows):
        if r.get("face") not in (faces := mock_check().FACES):
            raise ValueError(f"얼굴 그림은 {', '.join(faces)} 가운데 하나: {r.get('face')}")
        face = (f'<div style="display: flex; flex-direction: column; align-items: center">'
                f'<img src="{data_uri(CLIPART / (r["face"] + ".svg"), "image/svg+xml")}" alt="{r["face"]}" style="display: block; width: 44px; height: 44px">'
                f'<div style="font-size: 11px; line-height: 1.3">{htmllib.escape(r.get("name", ""))}</div></div>')
        bubble = f'<div style="border: 1px solid {INK}; padding: 4px 8px; font-size: 12px; line-height: 1.55; text-align: left">{rich(r["say"])}</div>'
        right = k % 2 == 1
        cells = [bubble, TAIL.format(flip="; transform: scaleX(-1)"), face] if right else [face, TAIL.format(flip=""), bubble]
        cols = "minmax(0, 1fr) 9px 50px" if right else "50px 9px minmax(0, 1fr)"
        out.append(f'<div style="display: grid; grid-template-columns: {cols}; align-items: start; margin-top: {4 if k else 0}px">{"".join(cells)}</div>')
    return f'<div style="padding: 6px 0 2px">{"".join(out)}</div>'


WINDOW_DOTS = ('<svg width="30" height="10" viewBox="0 0 30 10" aria-label="창 단추" style="display: block; flex: none">'
               + "".join(f'<circle cx="{5 + 10 * k}" cy="5" r="3.3" fill="#FFFFFF" stroke="{INK}" stroke-width="1"/>' for k in range(3))
               + '</svg>')
NAV_ICONS = (f'<svg width="40" height="12" viewBox="0 0 40 12" aria-label="뒤로, 앞으로, 새로 고침" style="display: block; flex: none">'
             f'<path d="M7,2 L3,6 L7,10" fill="none" stroke="{INK}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'
             f'<path d="M15,2 L19,6 L15,10" fill="none" stroke="{INK}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'
             f'<path d="M35.2,4.2 A4,4 0 1 0 35.6,7.6" fill="none" stroke="{INK}" stroke-width="1.3" stroke-linecap="round"/>'
             f'<path d="M35.9,1.6 L35.6,4.6 L32.7,4.1" fill="none" stroke="{INK}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>')
SEARCH_ICON = (f'<svg width="11" height="11" viewBox="0 0 11 11" aria-label="검색" style="display: block; flex: none">'
               f'<circle cx="4.5" cy="4.5" r="3.4" fill="none" stroke="{INK}" stroke-width="1.2"/>'
               f'<path d="M7,7 L10,10" stroke="{INK}" stroke-width="1.4" stroke-linecap="round"/></svg>')


def screen_html(x: dict, title: str, body: str, inner: str) -> str:
    """웹 화면 틀(평가원 '누리집' 자료처럼): 창 단추·뒤로/앞으로/새로 고침·주소창(돋보기)이 있는 띠, 둥근 탭 줄(고른 탭은 본문과 이어짐).
    그림 단추는 직접 그린 SVG(사용권 걱정 없음). 12-12 사용자: "더 멋진 클립아트로 꾸며도 되잖아"."""
    address = (f'<div style="flex: 1; min-width: 0; display: flex; align-items: center; justify-content: space-between; gap: 6px; background: #FFFFFF; '
               f'border: 1px solid {INK}; border-radius: 9px; padding: 0 8px; font-size: 11px; line-height: 1.55; text-align: left">'
               f'<span>{title}</span>{SEARCH_ICON}</div>')
    bar = (f'<div style="display: flex; align-items: center; gap: 7px; background: {TINT}; border-bottom: 1px solid {INK}; padding: 3px 8px">'
           f'{WINDOW_DOTS}{NAV_ICONS}{address}</div>')
    def gap(width: str) -> str:
        return f'<span style="{width}; border-bottom: 1px solid {INK}"></span>'
    cells = [gap("width: 8px")]
    for k, tab in enumerate(x.get("tabs", [])):
        on = k == x.get("on")
        cells += [gap("width: 3px")] if k else []
        cells.append(f'<span style="border: 1px solid {INK}; border-bottom: 1px solid {"#FFFFFF" if on else INK}; border-radius: 5px 5px 0 0; '
                     f'padding: 1px 11px 0; font-size: 11.5px; line-height: 1.6; '
                     f'{"font-weight: 700; background: #FFFFFF" if on else f"background: {TINT}"}">{rich(tab)}</span>')
    tabs = (f'<div style="display: flex; align-items: flex-end; padding-top: 6px">{"".join(cells)}{gap("flex: 1")}</div>'
            if x.get("tabs") else "")
    return (f'<div style="border: 1px solid {INK}; border-radius: 6px; overflow: hidden; margin: 6px 0">{bar}{tabs}'
            f'<div style="{inner}; padding-top: 6px">{body}</div></div>')


def frame_html(x: dict) -> str:
    """자료 틀: news(가상 신문: 신문 이름·날짜 줄과 굵은 제목), screen(웹 화면: 주소 띠와 탭, on번째 탭이 고른 탭),
    card(탐구 카드: 머리 띠). 안은 body(발문 조각 목록)."""
    kind, body = x["frame"], stem_lines(x["body"])
    title, sub = rich(x.get("title", "")), rich(x.get("sub", ""))
    inner = "padding: 4px 10px 6px"
    if kind == "news":
        head = (f'<div style="display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid {INK}; padding-bottom: 2px">'
                f'<b style="font-size: 15px; letter-spacing: 2px">{title}</b><span style="font-size: 11px">{sub}</span></div>')
        line = (f'<p style="margin: 4px 0 2px; font-size: 13px; font-weight: 700; text-align: left">{rich(x["head"])}</p>' if x.get("head") else "")
        return f'<div style="border: 1px solid {INK}; {inner}; margin: 6px 0">{head}{line}{body}</div>'
    if kind == "screen":
        return screen_html(x, title, body, inner)
    if kind == "card":
        head = (f'<div style="background: {TINT}; border-bottom: 1px solid {INK}; padding: 1px 10px; font-size: 12.5px; font-weight: 700; '
                f'text-align: center">{title}</div>')
        return f'<div style="border: 1px solid {INK}; margin: 6px 0">{head}<div style="{inner}">{body}</div></div>'
    raise ValueError(f"자료 틀은 {', '.join(mock_check().FRAMES)} 가운데 하나: {kind}")


def part_html(x: dict) -> str:
    """발문 조각 하나: fig(SVG), grid(표), box(자료 상자), bogi(<보 기> 상자), pair((가)(나) 나란히), talk(대화),
    img(사진), scene(인물 대화 장면), frame(신문·화면·카드 틀)."""
    if "img" in x:
        return img_html(x)
    if "scene" in x:
        return scene_html(x["scene"])
    if "frame" in x:
        return frame_html(x)
    if "fig" in x:
        return f'<div style="padding: 6px 0 4px">{gray_svg(x["fig"])}</div>'
    if "grid" in x:
        return f'<div style="padding: 6px 0 4px">{grid_html(x["grid"], x.get("note", ""))}</div>'
    if "box" in x:
        return f'<div style="border: 1px solid {INK}; padding: 4px 10px 6px; margin: 6px 0">{stem_lines(x["box"])}</div>'
    if "bogi" in x:
        return bogi_box([stem_lines(x["bogi"], grouped=False)])
    if "pair" in x:
        return pair_html(x)
    if "talk" in x:
        return talk_html(x["talk"])
    raise ValueError(f"모르는 발문 조각: {list(x)}")


def picture_only(side: list) -> bool:
    return all(isinstance(p, dict) and ("fig" in p or "img" in p) for p in side)


def lone_box(side: list) -> bool:
    return len(side) == 1 and isinstance(side[0], dict) and "box" in side[0]


def pair_column(side: list, cap: str) -> str:
    """그림 칸은 아래를 맞추고 가운데에, 그림 옆 사료 상자 하나는 그림 높이에 맞춰 늘이고 글은 상자 안 세로 가운데·양쪽 정렬
    (12-12 사용자: "사이즈가 맞게", "왼쪽 정렬말고 양쪽 정렬"), 대화 칸은 세로 가운데에. 좁은 상자는 글자 단위로 줄을 나눈다
    (평가원 꼴): 어절 단위면 낱말 사이가 크게 벌어진다. hwpx에서도 BREAK_WORD(글자 단위)로 옮겨진다."""
    under = f'<div style="text-align: center; font-size: 12.5px">{rich(cap)}</div>'
    if picture_only(side):
        return f'<div style="display: flex; flex-direction: column; justify-content: flex-end; align-items: center">{stem_lines(side)}{under}</div>'
    if lone_box(side):
        return (f'<div style="display: flex; flex-direction: column"><div style="flex: 1; display: flex; flex-direction: column; justify-content: center; '
                f'border: 1px solid {INK}; padding: 4px 10px 6px; text-align: justify; word-break: normal">{stem_lines(side[0]["box"])}</div>{under}</div>')
    return f'<div style="display: flex; flex-direction: column; justify-content: center; text-align: left">{stem_lines(side)}{under}</div>'


def pair_html(x: dict) -> str:
    """(가)(나) 나란히: 글 자료 둘은 같은 너비 상자, 그림이 있으면 그림 칸 너비는 내용에 맞춘다."""
    caps = x.get("caps", [""] * len(x["pair"]))
    if len(caps) != len(x["pair"]):
        raise ValueError(f"pair 칸 {len(x['pair'])}개와 제목(caps) {len(caps)}개의 수가 다름")
    if not any(isinstance(p, dict) and ("fig" in p or "img" in p) for side in x["pair"] for p in side):     # 글 자료 (가)(나): 같은 너비 상자 둘
        cols = "".join(f'<div style="display: flex; flex-direction: column"><div style="flex: 1; border: 1px solid {INK}; padding: 4px 8px; '
                       f'text-align: justify; word-break: normal">{stem_lines(side)}</div><div style="text-align: center; font-size: 12.5px">{rich(cap)}</div></div>'
                       for side, cap in zip(x["pair"], caps))
        return (f'<div style="display: grid; grid-template-columns: repeat({len(x["pair"])}, minmax(0, 1fr)); column-gap: 8px; '
                f'padding: 4px 0">{cols}</div>')
    cols = "".join(pair_column(side, cap) for side, cap in zip(x["pair"], caps))
    # 그림 칸 너비는 내용에 맞추고(auto), 글·대화 칸이 남는 자리를 갖는다. 칸 사이를 띄우지 않아야
    # hwpx 추출기가 칸 번호를 바르게 매기고(칸이 왼쪽부터 붙어 있다고 봄), 그림이 칸보다 넓어 한글에서 잘리지 않는다.
    tracks = " ".join("auto" if picture_only(side) else "minmax(0, 1fr)" for side in x["pair"])
    return f'<div style="display: grid; grid-template-columns: {tracks}; column-gap: 6px; padding: 4px 0">{cols}</div>'


def stem_lines(stem: list[dict], grouped: bool = True) -> str:
    """발문 조각들 → HTML. grouped: "ㄱ. …" 줄을 모아 <보기> 상자로(이미 <보기> 상자 안이면 False)."""
    from mathtext import mixed
    lines, bogi = [], []
    for x in stem:
        x = {"t": x} if isinstance(x, str) else x          # 상자·나란히 칸 안의 맨 글은 글 줄로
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
        if t in BOGI_HEADS:
            continue
        if grouped and BOGI.match(t):
            bogi.append(f'<p style="margin: 0; padding-left: 18px; text-indent: -18px; text-align: left">{rich(t)}</p>')   # 선지처럼 왼쪽 정렬: 두 줄 항목의 첫 줄 낱말 사이가 벌어지지 않게(12-12 리뷰)
            continue
        if bogi:
            lines.append(bogi_box(bogi))
            bogi = []
        if SOURCE.match(t):
            lines.append(f'<p style="margin: 0; text-align: right; font-size: 0.93em">{rich(t)}</p>')
            continue
        hang = ("; padding-left: 18px; text-indent: -18px; text-align: left" if BOGI.match(t) else          # ㄱ. 줄: <보기> 꼴(왼쪽 정렬)
                "; padding-left: 22px; text-indent: -22px" if STEP.match(t) else
                "; padding-left: 1.3em; text-indent: -1.3em; text-align: left" if MARK_LINE.match(t) else "")    # (가) (나) 단계·○ 줄은 내어쓰기, ㉠ 사건 줄도 내어쓰기(긴 낱말 앞 줄이 벌어지지 않게)
        if not hang and (who := SPEAKER.match(t)):
            em = sum(char_em(c) for c in who.group(1))
            hang = f"; padding-left: {em:.2f}em; text-indent: -{em:.2f}em"
        lines.append(f'<p style="margin: 0{hang}">{rich(t)}</p>')
    if bogi:
        lines.append(bogi_box(bogi))
    return "".join(lines)


DENSE = (12, 1.55, "justify")                    # 탐구·한국사: 평가원 실측(본문 11.2pt, 줄 간격 1.49em)처럼 빽빽하게
TYPE = {"수학": (13.5, 1.85, "left"), "한국사": DENSE, "통합사회": DENSE, "통합과학": DENSE}          # 글자 크기(px), 줄 간격, 정렬


def math_item(it: dict, label: str = "", fs: float = FS, lh: float = 1.85, align: str = "justify", even: bool = True) -> str:
    """문항 칸. even: 단 높이를 문항마다 똑같이 나눔(수학 풀이 칸). 아니면 내용 높이에 남는 여백만 똑같이 더함
    (탐구·한국사: 긴 문항 아래가 붙고 짧은 문항 아래만 크게 비는 일을 막는다, 12-12 검토)."""
    from graphs import graph
    from parts import CIRCLED
    fig = f'<div style="text-align: center; padding: 8px 0 2px">{gray_svg(graph(it["figure"]))}</div>' if it.get("figure") else ""
    ch = ""
    if it.get("choices"):
        n = choice_cols(it["choices"])
        box = ("display: flex; justify-content: space-between; column-gap: 8px" if n == 5 else
               f"display: grid; grid-template-columns: repeat({n}, minmax(0, 1fr)); row-gap: 2px")
        ch = (f'<div style="{box}; padding-top: 8px; padding-right: 6px">'
              + "".join(f'<span style="{"white-space: nowrap" if n > 1 else "display: block; padding-left: 20px; text-indent: -20px; text-align: left"}">'
                        f'{CIRCLED[k]}&nbsp;&nbsp;{rich(c)}</span>' for k, c in enumerate(it["choices"])) + "</div>")
    lab = f'<div style="font-size: 12.5px; font-weight: 700; padding-bottom: 6px">{label}</div>' if label else ""
    grow = "1 1 0" if even else "1 1 auto"
    return (f'<section data-item style="flex: {grow}; font-family: {SERIF}; font-size: {fs}px; line-height: {lh}; text-align: {align}; '
            f'word-break: keep-all">{lab}<div style="display: grid; grid-template-columns: 27px minmax(0, 1fr)">'
            f'<b style="font-size: 15px">{it["no"]}.</b><div>{stem_lines(it["stem"])}{fig}{ch}</div></div></section>')


BOGI_HEADS = ("<보기>", "<보 기>", "〈보기〉")


def score_text(s: float) -> str:
    return mock_check().score_text(s)


def mock_check():
    """이 폴더의 공통 검사기(check_mock.py). 영어 폴더에 같은 이름의 파일이 있어 경로로 불러온다."""
    import importlib.util
    name = "suneung_check_mock"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name("check_mock.py"))
        sys.modules[name] = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(sys.modules[name])
        except Exception:
            sys.modules.pop(name)                    # 덜 읽힌 모듈을 남기지 않는다
            raise
    return sys.modules[name]


def with_points(it: dict, subject: str = "수학") -> dict:
    """발문 끝 글 줄에 배점 [n점]을 붙인다. 수학·통합사회·통합과학은 모든 문항, 국어·한국사는 3점 문항만(2028 수능 문제지).
    <보기>가 있으면 상자 안 ㄷ 줄이 아니라 그 앞의 발문 줄 끝에("…고른 것은? [3점]"). 이미 적혀 있으면 score와 같은지만 본다."""
    written = [float(m) for x in it["stem"] if isinstance(x, dict) and "t" in x for m in mock_check().POINTS.findall(x["t"])]
    if written:
        if written != [float(it.get("score", 0))]:
            raise ValueError(f'{it["no"]}번: 발문의 배점 표시 {written}가 score {it.get("score")}와 다름')
        return it
    if subject not in mock_check().MARK_ALL and it.get("score") != 3:      # 모든 문항 배점 표시 과목은 검사기와 한 곳에서
        return it
    asks = [k for k, x in enumerate(it["stem"]) if isinstance(x, dict) and "t" in x and not BOGI.match(x["t"].strip()) and x["t"].strip() not in BOGI_HEADS
            and not SOURCE.match(x["t"].strip())]
    if not asks:
        raise ValueError(f'{it["no"]}번: 배점 [{score_text(it["score"])}점]을 붙일 발문 글 줄(t)이 없음')
    last = asks[-1]
    mark = f' [{score_text(it["score"])}점]'
    return {**it, "stem": [{**x, "t": x["t"] + mark} if k == last else x for k, x in enumerate(it["stem"])]}


def math_blocks(data: dict, subject: str) -> list[str]:
    out, short_seen = [], False
    for it in data["items"]:
        label = ""
        if subject == "수학" and it["no"] == 1 and it.get("choices"):
            label = "5지선다형"
        if subject == "수학" and not it.get("choices") and not short_seen:
            label, short_seen = "단답형", True
        out.append(math_item(with_points(it, subject), label, *TYPE[subject], even=subject == "수학"))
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
    if hard_last or fill_first:
        # 탐구·한국사도 앞쪽 단부터 채운다(평가원 배치: 앞 쪽은 단마다 큰 문항 둘). 단 수가 홀수면 끝에서부터 여러 문항 든 단의
        # 마지막 문항을 다음 단으로 넘겨 짝을 맞춘다. 고르게 나누기(balance)는 첫 쪽(머리 때문에 낮음) 단에 문항을 하나씩만 남겨
        # 첫 쪽 아래 절반이 비었다(12-12 한국사 견본).
        while len(cols) % 2:
            k = max((i for i, c in enumerate(cols) if len(c) > 1 and i >= 2), default=None)   # 첫 쪽(0·1단)은 가르지 않는다:
            if k is None:                                                                     # 문항이 적은 회차에서 첫 쪽이 비고 뒤 쪽이 한 문항씩 됨(12-12 코드 리뷰)
                break
            cols[k:k + 1] = [cols[k][:-1], cols[k][-1:]]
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
        if COMPACT:
            ts.s = {**ts.s, **COMPACT_SIZES}
        # 학원 자료식 출처 머리말([… 변형])은 수능 문제지에 없다: 출처를 비우면 조판기가 붙이지 않는다
        return [english_block(item_html({**it, "source": ""}, ts)) for it in items], mock.get("meta", {})
    global ASSET_DIR
    ASSET_DIR = data_file.resolve().parent                 # 사진 경로는 자료 json 폴더 기준
    data = json.loads(data_file.read_text(encoding="utf-8"))
    return math_blocks(data, subject), data["meta"]


def build(subject: str, data_file: Path, title: str) -> tuple[dict[str, tuple[str, str]], dict]:
    if subject == "국어":
        from suneung_korean import build as korean_build
        return korean_build(data_file, title)
    blocks, meta = load_blocks(subject, data_file)
    space = {"영어": EN_GAP, "수학": MATH_SPACE, **SPACE}.get(subject, SCI_SPACE)
    heights = measure(blocks)
    tail = measure([CHECK_BOX])[0] + 12    # 사진·그림 출처는 해설지 '자료 출처' 칸에(suneung_key)
    first_h, rest_h = INNER_H - first_head_h(subject) - HWP_SAFE, INNER_H - RUN_H - HWP_SAFE
    per_col = PER_COL.get(subject, 3)
    cols = allocate(heights, first_h - COL_PAD, rest_h - COL_PAD, space, tail, per_col, subject == "수학", subject in FILL_FIRST)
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
    for d in (SCRIPTS / "common", SCRIPTS / "english", SCRIPTS / "korean", SCRIPTS / "math"):
        if str(d) not in sys.path:
            sys.path.insert(0, str(d))


def write(subject: str, files: dict[str, tuple[str, str]], meta: dict, out: str, kind: str) -> None:
    from gen_english import write_canvas
    name = f"{subject} 실전 모의고사 {kind}(수능 꼴)"
    write_canvas(files, [list(files)], {**meta, "canvas_title": name, "canvas_note": name}, out)
    print(f"{subject} {kind}: {len(files)}쪽")


def add_layout_args(ap: argparse.ArgumentParser) -> None:
    """학원 시험지에 쓰는 조판 선택(기본은 수능 꼴 그대로). make_mock도 같은 이름으로 받아 문제지 짜기에 넘긴다."""
    ap.add_argument("--no-exam-marks", action="store_true", help="교시 타원·홀수형을 찍지 않음(학원 시험지)")
    ap.add_argument("--per-col", type=int, default=0, help=f"한 단 최대 문항 수(1~{MAX_PER_COL}, 짧은 문항이 많아 빈자리가 클 때)")
    ap.add_argument("--compact", action="store_true", help="영어 글자를 한 단계 줄여 쪽 수를 줄임")


def layout_args(a: argparse.Namespace) -> list[str]:
    return (["--no-exam-marks"] if a.no_exam_marks else []) + (["--per-col", str(a.per_col)] if a.per_col else []) + (["--compact"] if a.compact else [])


def check_layout(subject: str, per_col: int = 0, compact: bool = False) -> None:
    """조판 선택이 그 과목에 맞는지. make_mock은 오래 걸리는 검산 전에 먼저 부른다."""
    if per_col and not 1 <= per_col <= MAX_PER_COL:
        raise SystemExit(f"--per-col은 1~{MAX_PER_COL}: {per_col}")
    if per_col and subject == "국어":
        raise SystemExit("--per-col은 국어 문제지에 쓰지 않는다(국어는 지문 세트 단위로 짠다)")
    if compact and subject != "영어":
        raise SystemExit("--compact는 영어 문제지에만 쓴다")


def use_layout(subject: str, no_exam_marks: bool = False, per_col: int = 0, compact: bool = False) -> None:
    global SHOW_EXAM_MARKS, COMPACT
    check_layout(subject, per_col, compact)
    SHOW_EXAM_MARKS = not no_exam_marks
    COMPACT = compact
    if per_col:
        PER_COL[subject] = per_col


def main() -> None:
    ap = argparse.ArgumentParser(description="수능·모의고사 문제지 꼴 학생용 문제지")
    ap.add_argument("subject", choices=list(SUBJECTS))
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--title", default=TITLE)
    add_layout_args(ap)
    a = ap.parse_args()
    use_layout(a.subject, a.no_exam_marks, a.per_col, a.compact)
    if a.subject != "영어":                    # 직접 돌릴 때도 공통 검사부터(make_mock을 거치지 않는 길, 12-12 코드 리뷰)
        bad = mock_check().check(json.loads(Path(a.data).read_text(encoding="utf-8")), a.subject)
        if bad:
            sys.exit("공통 검사 틀림:\n" + "\n".join(bad[:20]))
    use_parts(a.subject)
    files, meta = build(a.subject, Path(a.data).resolve(), a.title)
    write(a.subject, files, meta, a.out, "문제지")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.modules.setdefault("suneung_sheet", sys.modules[__name__])   # 국어 조판(import suneung_sheet)이 이 모듈의 조판 선택을 보게(12-12 코드 리뷰)
    main()
