"""국어 지문 자료의 조각 — 풀기 쪽(두 단), 본문 분석, 표와 도식, 선지 판정표.

원문은 끊지 않고 얇은 밑줄과 번호만 두며, 풀이는 옆 단에 번호로 잇는다. 쪽 차례는 gen_korean.py, 변형 문제는 gen_korean_variants.py가 정한다.
"""
from __future__ import annotations

import os
import re
import sys
import unicodedata
from pathlib import Path

os.environ["TUTOR_SUBJECT"] = "국어"
sys.path[:0] = [str(Path(__file__).resolve().parent.parent / d) for d in ("common", "english", "korean", "math")]
import gen_english as sheet  # noqa: E402
import parts  # noqa: E402
from parts import (ACC_TEXT, CIRCLED, FS_CAP, FS_EN, FS_SEC, FS_TEXT, FS_TITLE, GRAY, INK,  # noqa: E402
                   LINE, MAIN, MAIN_SOFT, MAIN_TINT, ROW_HEAD, TABLE_TOP, TD, TH, centered_cols, date_name, flow_line, kv_rows, num_badge,
                   sec_head)
from parts import esc as plain_esc  # noqa: E402
from soft import GAP as CARD_GAP, answer_bg, band, card, head as card_head, pill, zone  # noqa: E402
import lines  # noqa: E402
from columns import Column, Piece, flow  # noqa: E402
from diagrams import KINDS  # noqa: E402
from variants import source_tag  # noqa: E402

SERIF = "'Noto Serif KR', 'Batang', serif"
parts.LABEL_W = 84                            # 이름 칸 너비를 표 첫 칸과 맞춘다
ROOM = sheet.ROOM
NOTE_W = 268                                   # 본문 분석의 풀이 단 너비
NAME_W = 84                                    # 모든 표·이름 칸의 첫 칸 너비(세로 선을 맞춘다)
SEC_H = 32                                     # 구역 제목 한 줄 높이
MARK = re.compile(r"\{(\d):([^{}]*)\}")        # {1:구절} → 번호와 얇은 밑줄
Block = tuple[str, str]


# ---------------------------------------------------------------- 글자 조각

OLD_HANGUL = re.compile(r"[ᄀ-ᇿꥠ-꥿ힰ-퟿〮〯]+")


def esc(text: object) -> str:
    """글자 이스케이프 + 옛한글 자모는 옛한글을 모아 쓰는 글꼴로."""
    text = str(text).replace("․", "·").replace("｢", "「").replace("｣", "」")      # 글꼴에 없거나 마침표처럼 보이는 글자
    return OLD_HANGUL.sub(lambda m: f"<span style=\"font-family: 'Malgun Gothic', 'HCR Batang LVT', 'Noto Sans KR', sans-serif\">{m.group(0)}</span>",
                          plain_esc(text))


GLUE = re.compile(r"(?<![&#x0-9A-Za-z])\d{2,}|[가-힣]·")          # 줄 끝에서 갈라지면 안 되는 것: 수, 가운뎃점 앞


def glued(text: str) -> str:
    """원문 글자: 수(제751조)와 가운뎃점(중·후반)이 줄 사이에서 갈라지지 않게."""
    return glue_html(esc(text))


def glue_html(html: str) -> str:
    """태그 밖의 글자에만."""
    tie = '<span data-tail="1" style="white-space: nowrap">'
    return "".join(x if x.startswith("<") else GLUE.sub(lambda m: f"{tie}{m.group(0)}</span>", x) for x in re.split(r"(<[^>]*>)", html))


def plain(text: str) -> str:
    """표시(번호 밑줄, 새 문단 ¶)를 뺀 원문 글자."""
    return MARK.sub(r"\2", text.removeprefix("¶"))


FIRST = re.compile(rf"\d+|{OLD_HANGUL.pattern}|.", re.S)          # 문장 번호와 붙여 둘 첫 덩이(수와 옛한글은 통째로)


def marked(text: str, no: int) -> str:
    """원문 한 문장: 앞에 작은 문장 번호(첫 글자와 붙음), 표시 구절만 얇은 밑줄 + 번호. 원문 글자는 건드리지 않는다."""
    text = text.removeprefix("¶")
    sup = f'<sup style="font-size: 9px; color: {GRAY}; line-height: 0; margin-right: 1px">{no}</sup>' if no else ""
    out, pos = [], 0
    if not text.startswith("{"):
        first = FIRST.match(text)[0]
        out, pos = [f'<span style="white-space: nowrap">{sup}{esc(first)}</span>'], len(first)
        sup = ""
    for m in MARK.finditer(text):
        out.append(glued(text[pos:m.start()]))
        phrase = m.group(2)
        first = FIRST.match(phrase)[0]
        under = f"border-bottom: 1.5px solid {ACC_TEXT}; padding-bottom: 1px"
        out.append(f'<span style="white-space: nowrap">{sup}{num_badge(int(m.group(1)) - 1)}'
                   f'<span style="{under}">{esc(first)}</span></span><span style="{under}">{glued(phrase[len(first):])}</span>')
        pos, sup = m.end(), ""
    return "".join(out) + glued(text[pos:])


def table(cols: str, heads: list[str], rows: list[list[str]]) -> str:
    """공통 표: 첫 칸은 이름 칸, 나머지는 왼쪽 정렬(짧은 말만 든 열은 가운데)."""
    head_html = "".join(f'<div style="{TH}; text-align: center">{esc(h)}</div>' for h in heads)
    body = ""
    center = centered_cols(rows)
    for row in rows:
        for k, v in enumerate(row):
            mid = "; align-items: center; text-align: center" if k in center else ""
            body += f'<div style="{ROW_HEAD if k == 0 else TD}{mid}"><span>{esc(v)}</span></div>'
    return (f'<div style="display: grid; grid-template-columns: {NAME_W}px {cols}; font-size: {FS_TEXT}px; line-height: 1.5; '
            f'{TABLE_TOP}">{head_html}{body}</div>')


def figure(t: dict) -> str:
    """구역 하나: 제목 + 표(기본) 또는 도식(kind: relation·chain·tree)."""
    body = KINDS[t["kind"]](t) if t.get("kind") else table(t["cols"], t["head"], t["rows"])
    return f'{sec_head(t["title"], t.get("note", ""))}{body}'


def title_block(p: dict) -> str:
    return (f'<div style="font-size: {FS_TITLE}px; font-weight: 900; line-height: 1.3">{esc(p["title"])}</div>'
            f'<div style="font-size: {FS_TEXT}px; color: {GRAY}; margin: 2px 0 12px">{esc(p["subtitle"])}</div>')


# ---------------------------------------------------------------- 먼저 풀기: 깨끗한 원문 + 문항

def boxed(html: str, words: list[str]) -> str:
    """시험지에서 네모 친 말에 네모를 두른다(처음 나온 곳 하나)."""
    for w in map(esc, words):
        html = html.replace(w, f'<span style="border: 1px solid {INK}; padding: 0 2px">{w}</span>', 1)
    return html


def split_mark(text: str) -> tuple[str, str]:
    """밑줄 친 말을 (앞 기호 ㉠·ⓐ, 나머지)로. 기호가 없으면 앞은 빈 글."""
    sign = unicodedata.category(text[0]) not in ("Lo", "Ll", "Lu", "Nd") and text[0] not in "“‘\"'"
    return (text[0], text[1:]) if sign else ("", text)


def ask_boxes(q: dict) -> list[str]:
    """발문에도 네모 친 말이 나오면 그 말."""
    return [w for w in q.get("boxes", []) if w in q["ask"]]


BOX_X, BOX_Y = 12, 10                            # 지문 상자의 안쪽 여백(좌우, 위아래)
BOX_GAP = 18                                     # 지문 상자 아래
ITEM_GAP = 24                                    # 문항 사이(가장 좁을 때)
CHOICE_GAP = 3                                   # 선지 사이(가장 좁을 때)
GAP_MAX, CHOICE_MAX = 48, 9                      # 자리가 남을 때 넓힐 수 있는 끝


def clean_pieces(p: dict, lh: float) -> list[Piece]:
    """원문 그대로(시험지처럼 ⓐⓑ 밑줄, [A] 묶음만). 산문은 문단, 시는 행이 한 조각. lh: 줄 간격."""
    font = f"font-family: {SERIF}; font-size: {FS_TEXT}px; line-height: {lh}; word-break: break-all; margin: 0; padding: 0 {BOX_X}px"
    verse = p.get("form", "prose") != "prose"

    left = {"underlines": list(p.get("underlines", [])), "boxes": list(p.get("boxes") or [])}          # 아직 그리지 않은 밑줄·네모(지문에서 한 번씩)

    def lined(text: str) -> str:
        out = esc(plain(text))
        for u in [u for u in left["underlines"] if esc(u) in out]:
            mark, words = split_mark(u)
            out = out.replace(esc(u), f'{esc(mark)}<span style="text-decoration: underline; text-underline-offset: 3px">{esc(words)}</span>', 1)
            left["underlines"].remove(u)
        words = [w for w in left["boxes"] if esc(w) in out]
        for w in words:
            left["boxes"].remove(w)
        return glue_html(boxed(out, words))          # 밑줄·네모를 먼저 입혀야 구절을 찾는다

    def one(para: dict) -> list[Piece]:
        if verse:
            lines = [f'<p style="{font}; text-align: left{"; padding-top: 10px" if k == 0 else ""}">{lined(s)}</p>'
                     for k, s in enumerate(para["sentences"])]
            return bracket("".join(lines)) if para.get("mark") else [Piece(x, False) for x in lines]
        groups: list[list[str]] = []                  # ¶로 시작하는 문장부터 새 문단(장면 안의 원래 문단 나눔)
        for k, s in enumerate(para["sentences"]):
            if k == 0 or s.startswith("¶"):
                groups.append([])
            groups[-1].append(plain(s))
        bodies = [f'<p data-flow="1" style="{font}; text-align: justify; text-indent: 1em">{lined(" ".join(g))}</p>' for g in groups]
        return bracket("".join(bodies)) if para.get("mark") else [Piece(b, True) for b in bodies]

    def bracket(body: str) -> list[Piece]:
        return [Piece(f'<div style="display: grid; grid-template-columns: 1fr 6px 22px; column-gap: 3px; padding-right: {BOX_X}px">{"<div>" + body + "</div>"}'
                      f'<span style="border: 1px solid {INK}; border-left: 0"></span>'
                      f'<span style="{font}; padding: 0; align-self: center; text-align: right">{esc(para_mark)}</span></div>', False)]

    out = [Piece(f'<p style="{font}; padding-bottom: 4px">{esc(x)}</p>', False) for x in p.get("lead", [])]
    for para in p["paragraphs"]:
        para_mark = para.get("mark", "")
        if para.get("open"):
            out.append(Piece(f'<p style="{font}">{esc(para["open"])}</p>', False))
        out += one(para)
        if para.get("close"):
            out.append(Piece(f'<p style="{font}; text-align: right; padding: 4px {BOX_X}px 8px">{esc(para["close"])}</p>', False))
    if p.get("by"):
        out.append(Piece(f'<p style="{font}; text-align: right; padding-top: 4px">{esc(p["by"])}</p>', False))
    if missed := [w for words in left.values() for w in words]:
        raise ValueError(f'{p["no"]}번 지문에 그리지 못한 밑줄·네모: {missed}')
    return out


ITEM_TOP = 8                                     # 문항 위 여백(출처가 이 안으로 올라가 앞 글과 겹치지 않는다)


def item_parts(q: dict) -> tuple[str, str]:
    """문항을 (발문·자료, 선지) 두 조각으로. 한 단보다 긴 문항만 나눠 싣는다."""
    choices = "".join(f'<div style="display: grid; grid-template-columns: 18px 1fr; padding-bottom: var(--choice-gap, {CHOICE_GAP}px)"><span>{CIRCLED[k]}</span>'
                      f'<span style="text-align: left; word-break: keep-all">{esc(c.get("view", c["text"]))}</span></div>' for k, c in enumerate(q["choices"]))
    box = q.get("bogi_html") or (f'<div style="text-align: justify">{esc(q["bogi"])}</div>' if q.get("bogi") else "")
    bogi = (f'<div style="border: 1px solid {INK}; padding: 6px 10px 8px; margin: 6px 0">'
            f'<div style="text-align: center">&lt;{esc(q.get("bogi_name", "보 기"))}&gt;</div>{box}</div>' if box else "")
    font = f"font-family: {SERIF}; font-size: {FS_TEXT}px; line-height: {ITEM_LH}; word-break: break-all"
    return (f'<div style="{font}; padding-top: {ITEM_TOP}px">{source_tag(q["source"])}<p style="margin: 0 0 8px; text-align: left; word-break: keep-all"><b style="font-size: {FS_EN}px">{q["no"]}.</b> '
            f'{boxed(esc(q["ask"]), ask_boxes(q))}{" [3점]" if q["score"] == 3 else ""}</p>{bogi}</div>',
            f'<div style="{font}; padding-bottom: 4px">{choices}</div>')


COL_GAP = 18
COL_W = (sheet.CONTENT_W - COL_GAP) / 2
COL_H = ROOM - SEC_H - 2                         # 먼저 풀기 단 높이
TEXT_H = COL_H - 2 * BOX_Y - BOX_GAP               # 지문이 든 단에 글이 들어갈 높이(상자 여백을 뺀 것)
LINE_HEIGHTS = (2.0, 1.95, 1.9, 1.85, 1.8, 1.75, 1.7, 1.65, 1.6, 1.55, 1.5)
FLOW_LH = 1.6                                    # 원문이 한 단보다 길 때의 줄 간격


ITEM_TAG = '<section data-item="1">'
ITEM_SPACE = f"margin-bottom: var(--item-gap, {ITEM_GAP}px)"


def item_box(html: str) -> str:
    """문항 하나: 상자 없이 간격으로만 나눈다(사용자 2026-11-25 "문제에는 박스 안쳐도됨")."""
    return f'{ITEM_TAG}<div style="padding: 0 2px; {ITEM_SPACE}">{html}</div></section>'


def passage_box(html: str) -> str:
    """지문을 상자로(테두리는 너비를 먹지 않게 outline)."""
    return (f'<section style="outline: 1px solid {MAIN_SOFT}; outline-offset: -1px; border-radius: 6px; padding: {BOX_Y}px 0; '
            f'margin-bottom: {BOX_GAP}px">{html}</section>')


def in_col(html: str) -> str:
    return f'<div style="width: {COL_W:.0f}px; display: flow-root">{html}</div>'


def even_columns(cols: list[Column]) -> list[Column]:
    return cols if len(cols) % 2 == 0 else [*cols, Column([], 0.0)]


FLOW_LHS = (1.8, 1.75, 1.7, 1.65, FLOW_LH)        # 원문이 한 단보다 길 때 써 볼 줄 간격(넓은 것부터)
ITEM_LH = 1.6                                    # 문항 줄 간격
ITEM_LHS = (ITEM_LH, 1.55, 1.5, 1.45)            # 써 볼 문항 줄 간격(쪽수나 빈 자리가 줄 때만 좁은 것)
WASTE_STEP = 120                                 # 빈 자리가 이만큼 차이 나지 않으면 같은 것으로 본다


def waste(cols: list[Column]) -> float:
    """마지막 쪽을 뺀(한 쪽이면 마지막 단을 뺀) 단들의 아래 빈 자리: 작을수록 문항이 앞쪽으로 당겨져 있다."""
    last = len(cols) - (2 - len(cols) % 2) if len(cols) > 2 else len(cols) - 1
    return sum(max(0.0, COL_H - c.used - (0 if c.htmls[0].startswith(ITEM_TAG) else COL_H - TEXT_H)) for c in cols[:last] if c.htmls)


def score(cols: list[Column]) -> tuple[int, int]:
    """쪽수, 지문이 걸친 단 수(지문 끝 몇 줄만 다음 쪽으로 넘어가지 않게). 작을수록 좋다."""
    texts = sum(any(not h.startswith(ITEM_TAG) for h in c.htmls) for c in cols)
    return -(-len(cols) // 2), texts


def choose(plans: list[list[Column]]) -> list[Column]:
    """점수가 가장 좋은 것들 가운데, 빈 자리가 가장 적은 것과 비슷하면(WASTE_STEP 안) 앞의 것(줄 간격이 넓은 것)."""
    best = min(map(score, plans))
    plans = [c for c in plans if score(c) == best]
    least = min(map(waste, plans))
    return next(c for c in plans if waste(c) <= least + WASTE_STEP)


LEAD = re.compile(r"line-height: (1\.\d+)")


def tighter(html: str, lh: float) -> str:
    """문항 속 줄 간격을 lh 이하로(발문·<보기>·선지 모두)."""
    return LEAD.sub(lambda m: f"line-height: {min(float(m.group(1)), lh)}", html)


def item_units(shown: list[tuple[str, str]], extra: list[str], lh: float) -> list[Piece]:
    """문항 조각들: 한 단에 들어가는 문항은 통째로, 긴 문항만 둘로. lh: 문항 줄 간격."""
    shown = [(tighter(a, lh), tighter(b, lh)) for a, b in shown]
    hs = sheet.measure_flow([in_col(item_box(a + b)) for a, b in shown]) if shown else []
    units = [Piece(x, False) for (a, b), h in zip(shown, hs)
             for x in ([item_box(a + b)] if h <= COL_H + ITEM_GAP else [item_box(a).replace(ITEM_SPACE, "margin-bottom: 0", 1), item_box(b)])]
    return [*units, *[Piece(item_box(tighter(x, lh)), False) for x in extra]]


def solve_columns(p: dict, shown: list[tuple[str, str]]) -> list[Column]:
    """왼쪽 단을 쪽 끝까지 채우고 지문이 끝난 자리에 문항을 잇는다(사용자 2026-11-25 "아래 공간이 있는데 왜 오른쪽 단으로 넘어갔는가 … 연결해서",
    "문제도 끌어올려서"). 쪽수가 가장 적고 빈 자리가 적은 것 가운데 줄 간격이 가장 넓은 것."""
    texts = ["".join(x.html for x in clean_pieces(p, lh)) for lh in LINE_HEIGHTS]
    heights = sheet.measure_flow([in_col(x) for x in texts])
    one = next((x for x, h in zip(texts, heights) if h <= TEXT_H), None)          # 한 단에 들어가는 지문
    plans = []
    for item_lh in ITEM_LHS:
        units = item_units(shown, p.get("extra_items", []), item_lh)
        if one is not None:
            plans.append([Column([one], COL_H), *flow(units, COL_W, COL_H, sheet.FONTS, 0, ITEM_GAP)])
            continue
        plans += [flow([*clean_pieces(p, lh), *units], COL_W, TEXT_H, sheet.FONTS, COL_H - TEXT_H, ITEM_GAP) for lh in FLOW_LHS]
    cols = choose(plans)
    if over := [round(c.used) for c in cols if c.used > COL_H + ITEM_GAP + 1]:
        raise ValueError(f'{p["no"]}번 풀기 쪽: 한 단({COL_H:.0f}px)에 들어가지 않는 조각 {over}')
    return cols


def solve_pages(p: dict) -> list[str]:
    """두 단: 원문을 왼쪽 단부터 쪽 아래까지 채우고(한 단에 들어가면 줄 간격을 단 높이에 맞춤) 문항을 잇는다. 남는 자리는 비워 둔다."""
    shown = [item_parts(q) for q in p["questions"] if q.get("show", True)]
    items = lines.fit([x for parts_ in shown for x in parts_], COL_W - 4, sheet.FONTS, sheet.TEXT_FLOW)
    cols = solve_columns(p, list(zip(items[::2], items[1::2])))
    cols = even_columns(cols)
    roomy = spacing(cols)
    bodies = []
    for k, c in enumerate(cols):
        text = "".join(h for h in c.htmls if not h.startswith(ITEM_TAG))          # 원문 조각은 한 덩이, 문항은 저마다
        shown_items = [h for h in c.htmls if h.startswith(ITEM_TAG)]
        rest = "".join(shown_items[:-1]) + (shown_items[-1].replace(ITEM_SPACE, "margin-bottom: 0", 1) if shown_items else "")
        bodies.append((passage_box(text) if text else "") + rest)
    col = f"height: {COL_H}px; display: flex; flex-direction: column; {roomy}"
    def title(a: str, b: str) -> str:
        return p.get("read_title", "원문 읽기") if "outline:" in a + b or not p.get("items_title") else "문항"
    return [f'<section>{sec_head(title(a, b))}<div style="display: grid; grid-template-columns: 1fr 1fr; '
            f'column-gap: {COL_GAP}px"><div style="{col}">{a}</div><div style="{col}">{b}</div></div></section>'
            for a, b in zip(bodies[::2], bodies[1::2])]


def spacing(cols: list[Column]) -> str:
    """문항 사이와 선지 사이 간격(모든 단에서 같은 값). 가장 빠듯한 단에 맞춘다."""
    options = []
    for c in cols:
        n = sum(h.startswith(ITEM_TAG) for h in c.htmls)
        if n:
            text = any(not h.startswith(ITEM_TAG) for h in c.htmls)
            left = max(0.0, COL_H + ITEM_GAP - c.used - (2 * BOX_Y + BOX_GAP if text else 0) - 4)
            options.append((left * 0.5 / n, left * 0.5 / (5 * n)))
    if not options:
        return ""
    item = min(GAP_MAX, ITEM_GAP + min(a for a, _ in options))
    choice = min(CHOICE_MAX, CHOICE_GAP + min(b for _, b in options))
    return f"--item-gap: {int(item)}px; --choice-gap: {int(choice)}px"


# ---------------------------------------------------------------- 본문 분석: 원문(끊지 않음) | 번호 풀이

def note_list(notes: list[dict], rule: bool = True) -> str:
    """번호마다: 번호 + (이름표: 풀이) 줄들. 이름표는 굵은 글자로만 구분한다. rule: 왼쪽 세로 선."""
    out = ""
    for n in notes:
        lines = "".join(f'<div style="display: grid; grid-template-columns: 34px 1fr"><b style="color: {MAIN}">{esc(k)}</b>'
                        f'<span>{esc(v)}</span></div>' for k, v in n["lines"])
        out += (f'<div style="display: grid; grid-template-columns: 22px 1fr; align-items: baseline">{num_badge(n["n"] - 1)}'
                f'<div>{lines}</div></div>')
    return (f'<div style="display: flex; flex-direction: column; gap: 7px; font-size: {FS_TEXT - 1}px; line-height: 1.5; text-align: left; word-break: keep-all; '
            f'{f"border-left: 1px solid {MAIN_SOFT}; padding-left: 12px" if rule else ""}">{out}</div>')


BODY_LHS = (1.95, 1.85, 1.78, 1.72)                       # 본문 분석 원문 줄 간격 후보(쪽수가 가장 적은 것, 같으면 넓은 것)


def verse_body(para: dict, start: int, lh: float) -> str:
    """시: 한 행에 한 줄. modern(현대어 풀이)이 있으면 원문과 나란히, 풀이는 아래 두 단. 없으면 풀이를 옆 단에."""
    def line(s: str, j: int) -> str:
        return f'<div style="font-family: {SERIF}; font-size: {FS_EN}px; line-height: {lh}">{marked(s, j)}</div>'
    counted = [not plain(s).startswith("(중략)") for s in para["sentences"]]
    lines = [line(s, start + sum(counted[:k]) if counted[k] else 0) for k, s in enumerate(para["sentences"])]
    if not para.get("modern"):
        return (f'<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 18px; align-items: start">'
                f'<div>{"".join(lines)}</div>{note_list(para["notes"])}</div>')
    rows = "".join(f'{a}<div style="font-size: {FS_TEXT}px; color: {GRAY}; line-height: 1.5; align-self: center; '
                   f'border-left: 1px solid {MAIN_SOFT}; padding-left: 14px">{esc(b)}</div>' for a, b in zip(lines, para["modern"]))
    half = -(-len(para["notes"]) // 2)
    return (f'<div style="display: grid; grid-template-columns: 1fr 1fr; column-gap: 18px">{rows}</div>'
            f'<div style="display: grid; grid-template-columns: 1fr 1fr; column-gap: 18px; padding-top: 8px">'
            f'{note_list(para["notes"][:half], False)}{note_list(para["notes"][half:])}</div>')


def paragraph_block(k: int, para: dict, form: str, start: int, lh: float) -> str:
    """start: 시에서 이 연의 첫 행 번호(산문은 문단마다 1부터)."""
    text = " ".join(("<br>" if s.startswith("¶") and j > 1 else "") + marked(s, j) for j, s in enumerate(para["sentences"], 1))
    head = card_head(para.get("name", f"{k}문단"), esc(para["gist"]))
    body = (verse_body(para, start, lh) if form == "verse" else
            f'<div style="display: grid; grid-template-columns: 1fr {NOTE_W}px; gap: 14px; align-items: start">'
            f'<div style="font-family: {SERIF}; font-size: {FS_EN}px; line-height: {lh}; text-align: justify; '
            f'word-break: break-all">{text}</div>{note_list(para["notes"])}</div>')
    causes = "".join(f"<div>{esc(c)}</div>" for c in para.get("causes", []))
    bands = band("까닭", causes, "neutral") if causes else ""
    if para.get("right"):
        bad, where = para["trap"]
        bands += (band("○ 선지", esc(para["right"]), "main", first=not bands)
                  + band("× 선지", f'{esc(bad)} <b style="color: {ACC_TEXT}">→ {esc(where)}</b>', "acc", first=False))
    return f'<section style="padding-bottom: {CARD_GAP}px">{card(head, zone(body, 10) + bands)}</section>'


def body_blocks(p: dict, lh: float = BODY_LHS[0]) -> list[Block]:
    out, line_no, form = [], 1, p.get("form", "prose")
    for k, para in enumerate(p["paragraphs"], 1):
        if para.get("open"):
            line_no = 1                           # 작품이 바뀌면 행 번호를 다시 1부터
        out.append((paragraph_block(k, para, form, line_no, lh), "body"))
        line_no += sum(not plain(s).startswith("(중략)") for s in para["sentences"])
    return out


# ---------------------------------------------------------------- 문항 풀이

def solution_parts(q: dict) -> list[str]:
    """문항 하나: [발문·푸는 길 + 풀이에 쓰는 표] + [선지 판정표]. 풀이 표가 있으면 두 조각으로 나눠 쪽을 채운다.
    판정표 첫 칸 머리에 문항 번호를 두어, 쪽이 갈려도 어느 문항인지 보인다. 첫 칸 너비는 문서 전체가 같다."""
    brief = "선지 요지" if any(c.get("brief") for c in q["choices"]) else "선지"
    rows = "".join(f'<div style="{TH}; text-align: center">{h}</div>' for h in (f'{q["no"]}번', brief, "판정", "근거 자리", "풀이"))
    for k, c in enumerate(q["choices"]):
        bg = answer_bg(k + 1 == q["answer"])
        trap = f'<b style="color: {ACC_TEXT}">{esc(c["trap"])}</b>' if c.get("trap") else ""
        rows += (f'<div style="{ROW_HEAD}">{CIRCLED[k]}</div><div style="{TD}{bg}"><span>{esc(c.get("brief") or c.get("view", c["text"]))}</span></div>'
                 f'<div style="{TD}{bg}; align-items: center; font-size: {FS_SEC}px; font-weight: 900; '
                 f'color: {GRAY if c["ok"] else ACC_TEXT}">{"○" if c["ok"] else "×"}</div>'
                 f'<div style="{TD}{bg}; align-items: center; text-align: center"><span>{esc(c["where"])}</span></div>'
                 f'<div style="{TD}{bg}">{trap}<span>{esc(c["why"])}</span></div>')
    bands = boxed(band("발문", f'<b>{esc(q["ask"])}</b>', "main") + band("푸는 길", esc(q["path"]), "neutral", first=False), ask_boxes(q))
    top = card(card_head(f'{q["no"]}번', esc(q["kind"]), pill(f'정답 {CIRCLED[q["answer"] - 1]}', True), f'{q["score"]}점'), bands)
    judge = (f'<div style="display: grid; grid-template-columns: {NAME_W}px 1.15fr 44px 88px 1fr; font-size: {FS_TEXT}px; '
             f'line-height: 1.5; {TABLE_TOP}">{rows}</div>')
    aid = q.get("aid")
    if not aid:
        return [f'<section style="padding-bottom: 14px">{top}<div style="padding-top: 8px">{judge}</div></section>']
    aid_html = table(aid["cols"], aid["head"], aid["rows"])
    return [f'<section style="padding-bottom: 8px">{top}<div style="padding-top: 8px">{aid_html}</div></section>',
            f'<section data-cont="{q["no"]}번" style="padding-bottom: 14px">{judge}</section>']


def solution_block(q: dict) -> str:
    return "".join(solution_parts(q))
