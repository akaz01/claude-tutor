"""국어 영역 문제지(수능 꼴): 세트 머리 → 지문 상자 → 문항을 차례로 두 단에 흘려 짠다.

긴 지문은 줄 단위로 다음 단에 이어지고, 이어지는 상자는 위·아래 선이 열린다(평가원 문제지와 같은 꼴).
지문 조각마다 상자 옆선·여백을 달고 재어 흘린 다음(columns.flow), 단마다 같은 지문 조각을 상자 하나로 다시 묶는다.
자료 꼴: references/suneung.md '국어'. suneung_sheet.build가 과목이 국어일 때 부른다.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

import suneung_sheet as ss

FS = 12                  # 글자 크기(px): 실측 11.2pt(A3 단 317pt)를 A4 단 너비에 맞춘 값(한 줄 약 28자)
LH = 1.64                # 줄 간격(실측 18.4pt / 11.2pt)
NO_FS = 13.5             # 문항 번호(실측 본문의 1.13배)
PARA_GAP = 8             # 문단 사이 더 띄우는 간격(실측 한 줄의 0.7배쯤, 쪽 수를 아끼려 조금 줄임)
ITEM_GAP = 30            # 문항 사이(평가원 실측 기본 약 25pt = 33px, 중앙 44pt. 12-12 사용자: 문항끼리 붙이지 말 것)
AFTER_BOX = 18           # 지문 상자 → 다음 문항
HEAD_GAP = 8             # 세트 머리 → 지문 상자
HANG = 11                # 발문 둘째 줄·선지·<보기> 들여쓰기(실측 11.3pt)
SLACK = 24               # 한글에서 줄이 조금 길어져도 단이 넘치지 않게 덜 채우는 높이
INK = ss.INK
SERIF = ss.SERIF
TEXT = f"font-family: {SERIF}; font-size: {FS}px; line-height: {LH}"
BOX_LEFT, BOX_RIGHT = 9, 5    # 지문 상자 안쪽 여백(실측 8.5·4.3pt)
SIDE = f"border-left: 1px solid {INK}; border-right: 1px solid {INK}; padding-left: {BOX_LEFT}px; padding-right: {BOX_RIGHT}px"
TOP = f"border-top: 1px solid {INK}; padding-top: 10px"
BOTTOM = f"border-bottom: 1px solid {INK}; padding-bottom: 8px"
DEFAULT_HEAD = "다음 글을 읽고 물음에 답하시오."
ITEM_TAG = '<section data-item="1"'
FIRST_TAG = re.compile(r"^<[^>]*>")
STYLE = re.compile(r'style="([^"]*)"')
BOX_RULE = re.compile(r"\s*(border|padding)[a-z-]*\s*:[^;]*;?")
MARGIN_BOTTOM = re.compile(r"\s*margin-bottom\s*:[^;]*;?")
HANG_VAR = re.compile(r"--hang:\s*([\d.]+em)")
ITEM_NO = re.compile(r'<b style="font-size: [\d.]+px">(\d+)\.</b>')


def inline(text: str) -> str:
    """지문 글 → HTML. 밑줄 <u>…</u>만 태그로 되살린다."""
    return ss.keep_marks(html.escape(str(text), quote=False)
                         .replace("&lt;u&gt;", '<u style="text-underline-offset: 3px">').replace("&lt;/u&gt;", "</u>"))


def em_width(label: str) -> float:
    """화자 표지 너비(em): 한글 한 글자 1em, 숫자·문장부호·빈칸 0.55em."""
    return sum(1 if ord(c) > 0x3000 else 0.55 for c in label)


# ---------------------------------------------------------------- 지문 조각

def para_parts(x) -> list[tuple[str, str, str, bool, bool]]:
    """지문 조각 하나 → [(태그, 안 HTML, 스타일, 줄에서 자를 수 있나, 다음과 붙이기)]."""
    if isinstance(x, str):
        return [("p", inline(x), f"text-align: justify; text-indent: 1em; margin-bottom: {PARA_GAP}px", True, False)]
    if "label" in x:
        return [("p", inline(x["label"]), "text-indent: 0", False, True)]
    if "verse" in x:
        lines = "".join(f'<div style="padding-left: 1em; text-indent: -1em">{inline(s)}</div>' for s in x["verse"])
        return [("div", bracket(lines, x["mark"]) if x.get("mark") else lines, f"margin-bottom: {round(FS * LH)}px", False, False)]
    if "t" in x:
        body = f'<div style="text-align: justify; text-indent: 1em">{inline(x["t"])}</div>'
        return [("div", bracket(body, x["mark"]) if x.get("mark") else body, f"margin-bottom: {PARA_GAP}px", False, False)]
    if "talk" in x:
        out = []
        for who, said in x["talk"]:
            w = em_width(f"{who}: ")
            out.append(("p", f"{inline(who)}: {inline(said)}",           # 내어쓰기 여백은 상자 여백과 더해 둔다(HANG_MARK)
                        f"text-align: justify; padding-left: calc({BOX_LEFT}px + {w:.2f}em); text-indent: -{w:.2f}em; margin-bottom: 2px; "
                        f"--hang: {w:.2f}em", True, False))
        return out
    if "gap" in x:
        return [("p", inline(x["gap"]), "text-align: center", False, False)]
    if "src" in x:
        return [("p", inline(x["src"]), f"text-align: right; font-size: {FS * 0.93:.1f}px", False, False)]
    if "note" in x:
        return [("p", inline(x["note"]), f"font-size: {FS * 0.9:.1f}px; padding-left: calc({BOX_LEFT}px + 1em); text-indent: -1em; --hang: 1em", False, False)]
    raise ValueError(f"모르는 지문 조각: {sorted(x)}")


def bracket(body: str, mark: str) -> str:
    """[A] 묶음: 글 오른쪽에 위·아래가 꺾인 세로선과 표지."""
    return (f'<div style="display: grid; grid-template-columns: minmax(0, 1fr) 6px 24px; column-gap: 3px">'
            f'<div>{body}</div><span style="border: 1px solid {INK}; border-left: 0"></span>'
            f'<span style="align-self: center; text-align: right; text-indent: 0">{inline(mark)}</span></div>')


def passage_pieces(paras: list, k: int) -> list:
    """지문 → 흘릴 조각들. 조각마다 상자 옆선·여백(SIDE)을 달고, 첫 조각은 위 선(TOP), 끝 조각은 아래 선(BOTTOM)과 상자 뒤 간격."""
    from columns import Piece
    parts = [p for x in paras for p in para_parts(x)]
    out = []
    for j, (tag, body, style, cut, keep) in enumerate(parts):
        marks, extra = f'data-psg="{k}"', ""
        if j == 0:
            marks, extra = marks + " data-top", extra + "; " + TOP
        if j == len(parts) - 1:
            marks, extra = marks + " data-bottom", extra + "; " + BOTTOM
            style = MARGIN_BOTTOM.sub("", style) + f"; margin-bottom: {AFTER_BOX}px"
        flow = (" data-flow" if cut else "") + (" data-keep" if keep else "")      # 둘째 쪽부터 다시 흘릴 때도 붙이기를 알도록
        out.append(Piece(f'<{tag}{flow} {marks} style="{TEXT}; margin-top: 0; {SIDE}{extra}; {style}">{body}</{tag}>', cut, keep))
    return out


def head_piece(first: int, last: int, head: str):
    """세트 머리 "[1~4] 다음 글을 읽고 …"(태고딕 꼴, 둘째 줄부터 두 칸 들여). 바로 뒤 지문과 붙여 둔다."""
    from columns import Piece
    span = f"[{first}~{last}]" if first != last else f"[{first}]"
    return Piece(f'<p data-sethead style="font-family: {ss.SANS}; font-weight: 700; font-size: {FS}px; line-height: {LH}; '
                 f'margin: 0 0 {HEAD_GAP}px; padding-left: 2em; text-indent: -2em">{span} {inline(head)}</p>', False, True)


# ---------------------------------------------------------------- 문항

SPACER = '<div style="flex: 1 1 0; max-height: 40px"></div>'   # 문항 사이에 나눌 남는 높이의 한도: 넘는 몫은 단 아래에 남긴다(12-12 리뷰: 문항 사이 큰 빈칸)


def item_html(it: dict) -> str:
    """문항 하나: 번호·발문(둘째 줄부터 들여쓰기) → 자료(<보기> 등, 한 칸 들여) → 선지(짧으면 한 줄에 다섯, 아니면 한 줄에 하나)."""
    from parts import CIRCLED
    it = ss.with_points(it, "국어")
    stem = it["stem"]
    ask, rest = (stem[0]["t"], stem[1:]) if stem and isinstance(stem[0], dict) and "t" in stem[0] else ("", stem)
    head = (f'<p style="margin: 0; padding-left: {HANG}px; text-indent: -{HANG}px; text-align: justify">'
            f'<b style="font-size: {NO_FS}px">{it["no"]}.</b> {ss.rich(ask)}</p>')
    body = f'<div style="padding: 4px 0 0 {HANG}px; text-align: justify">{ss.stem_lines(rest)}</div>' if rest else ""
    n = ss.choice_cols(it["choices"], FS, ss.COL_W - HANG - 6)
    if n == 5:                                                                                       # ㄱ, ㄴ 같은 짧은 선지: 수능처럼 한 줄에 다섯
        choices = (f'<div style="display: flex; justify-content: space-between; column-gap: 8px; padding: 0 6px 0 {HANG}px">'
                   + "".join(f'<span style="white-space: nowrap">{CIRCLED[k]}&nbsp;&nbsp;{ss.rich(c)}</span>'
                             for k, c in enumerate(it["choices"])) + "</div>")
    elif n == 3:                                                                                     # ㄱ, ㄷ, ㄹ 꼴: 셋씩 두 줄(12-12 리뷰: 한 줄에 하나면 세로로 길어짐)
        choices = (f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); row-gap: 2px; padding-left: {HANG}px">'
                   + "".join(f'<span style="white-space: nowrap">{CIRCLED[k]}&nbsp;&nbsp;{ss.rich(c)}</span>'
                             for k, c in enumerate(it["choices"])) + "</div>")
    else:
        choices = "".join(f'<div style="display: grid; grid-template-columns: 16px minmax(0, 1fr); padding-left: {HANG}px">'
                          f'<span>{CIRCLED[k]}</span><span>{ss.rich(c)}</span></div>' for k, c in enumerate(it["choices"]))
    return (f'{ITEM_TAG} style="{TEXT}; word-break: keep-all; margin: 0 0 {ITEM_GAP}px">{head}{body}'
            f'<div style="padding-top: 6px">{choices}</div></section>')


def all_pieces(data: dict) -> list:
    from columns import Piece
    out = []
    for k, s in enumerate(data["sets"]):
        nos = [it["no"] for it in s["items"]]
        if s.get("passage"):
            out.append(head_piece(nos[0], nos[-1], s.get("head") or DEFAULT_HEAD))
            out += passage_pieces(s["passage"]["paras"], k)
        out += [Piece(item_html(it), False) for it in s["items"]]
    return out


# ---------------------------------------------------------------- 단 → 상자 다시 묶기

def first_tag(h: str) -> str:
    return FIRST_TAG.match(h)[0]


def strip_box(h: str, bottom: bool) -> str:
    """조각 맨 바깥 태그에서 상자 선·여백(과 끝 조각이면 상자 뒤 간격)을 뺀다. 상자는 묶음이 그린다."""
    tag = first_tag(h)

    def clean(m: re.Match) -> str:
        s = BOX_RULE.sub("", m[1])
        if hang := HANG_VAR.search(m[1]):                  # 대화·풀이 줄의 내어쓰기 여백은 남긴다
            s += f"; padding-left: {hang[1]}"
        return f'style="{MARGIN_BOTTOM.sub("", s) if bottom else s}"'
    return STYLE.sub(clean, tag, count=1) + h[len(tag):]


def regroup(htmls: list[str]) -> list[str]:
    """한 단의 조각들 → 덩이들. 같은 지문 조각은 상자 하나로(이어지는 쪽은 위·아래 선 없음), 세트 머리는 바로 뒤 상자와 한 덩이."""
    blocks: list[str] = []
    k = 0
    while k < len(htmls):
        tag = first_tag(htmls[k])
        psg = re.search(r'data-psg="(\d+)"', tag)
        if not psg:
            blocks.append(htmls[k])
            k += 1
            continue
        j = k
        while j < len(htmls) and f'data-psg="{psg[1]}"' in first_tag(htmls[j]):
            j += 1
        group = htmls[k:j]
        head, tail = first_tag(group[0]), first_tag(group[-1])
        top = "data-top" in head and "data-cut-b" not in head
        bottom = "data-bottom" in tail and "data-cut-a" not in tail
        style = SIDE + (f"; {TOP}" if top else "") + (f"; {BOTTOM}; margin-bottom: {AFTER_BOX}px" if bottom else "")
        box = f'<div style="{style}">{"".join(strip_box(h, bottom and n == len(group) - 1) for n, h in enumerate(group))}</div>'
        if blocks and "data-sethead" in first_tag(blocks[-1]):
            blocks[-1] = f"<div>{blocks[-1]}{box}</div>"
        else:
            blocks.append(box)
        k = j
    return blocks


# ---------------------------------------------------------------- 쪽

def flow_columns(pieces: list, first_room: float, rest_room: float) -> list[list[str]]:
    """첫 쪽 두 단은 머리 아래 높이로, 그 뒤는 쪽 높이로 흘린다(columns.flow)."""
    from columns import Piece, flow
    from sheet_page import FONTS
    got = flow(pieces, ss.COL_W, first_room, FONTS, 0, ITEM_GAP)
    cols = [c.htmls for c in got[:2]]
    over = [(j + 1, round(c.used)) for j, c in enumerate(got[:2]) if c.used > first_room + ITEM_GAP + 1]
    rest = [Piece(h, "data-flow" in (tag := first_tag(h)), "data-sethead" in tag or "data-keep" in tag) for c in got[2:] for h in c.htmls]
    if rest:
        more = flow(rest, ss.COL_W, rest_room, FONTS, 0, ITEM_GAP)
        over += [(j + 3, round(c.used)) for j, c in enumerate(more) if c.used > rest_room + ITEM_GAP + 1]
        cols += [c.htmls for c in more]
    if over:
        raise ValueError(f"한 단보다 긴 조각이 있음(단 번호, 높이px): {over}. 문항의 <보기>·자료나 지문의 시 한 연·[A] 묶음을 줄인다")
    return cols


def build(data_file: Path, title: str) -> tuple[dict[str, tuple[str, str]], dict]:
    from columns import Piece
    data = json.loads(data_file.read_text(encoding="utf-8"))
    ss.ASSET_DIR = data_file.parent          # 사진 경로 기준(지금은 검사기가 국어 사진을 막지만, 풀 때 현재 폴더로 새지 않게)
    if "sets" not in data:
        raise ValueError("국어 자료는 {meta, sets} 꼴(references/suneung.md '국어')")
    first_h = ss.INNER_H - ss.first_head_h("국어") - ss.HWP_SAFE
    rest_h = ss.INNER_H - ss.RUN_H - ss.HWP_SAFE
    check = ss.CHECK_BOX.replace("margin-top: auto", "margin-top: 0")
    cols = flow_columns([*all_pieces(data), Piece(check, False)], first_h - ss.COL_PAD - SLACK, rest_h - ss.COL_PAD - SLACK)
    if len(cols) % 2:
        cols.append([])
    last = max(i for i, c in enumerate(cols) if c)

    def col_html(i: int) -> str:
        blocks = regroup([h for h in cols[i] if h != check])
        if i == last:
            return ss.column(blocks + [ss.CHECK_BOX], "")
        items = sum(b.startswith(ITEM_TAG) for b in blocks)              # 문항이 둘 이상인 단만 남는 높이를 문항 사이에 나눈다
        if items > 1 and blocks[-1].startswith(ITEM_TAG):
            spaced: list[str] = []
            for k, b in enumerate(blocks):
                if k and (b.startswith(ITEM_TAG) or b.startswith("<div><p data-sethead")):   # 문항 앞, 새 세트 머리 앞
                    spaced.append(SPACER)
                spaced.append(b)
            blocks = spaced
        return ss.column(blocks, "")
    files: dict[str, tuple[str, str]] = {}
    for p in range(len(cols) // 2):
        name = "Main.dc.html" if p == 0 else f"S{p + 1}.dc.html"
        ptitle = f"문제지 {p + 1}"
        head = ss.first_head("국어", title) if p == 0 else ss.run_head("국어", p + 1)
        files[name] = (ptitle, ss.sheet_page(ptitle, head, col_html(2 * p), col_html(2 * p + 1), first_h if p == 0 else rest_h))
    print("단마다 문항:", " | ".join(",".join(ITEM_NO.findall("".join(c))) or "-" for c in cols))
    return files, data["meta"]
