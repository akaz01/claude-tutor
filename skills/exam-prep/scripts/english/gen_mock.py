"""예상 문제지 — 지문마다 한 문항씩, A 60 · B 30 · C 10 비율로 엮은 수능 꼴 2단 문제지.

출제 데이터 연동: 문항마다 지문의 분석 자료(문장 번호)로 글을 조립하고, 등급은 type_basis가 계산한다.
한 시험지에는 지문 하나당 한 문항, 원래 나온 유형은 쓰지 않는다.
쪽: 출제 구성표 → 문제지(2단) → 정답과 해설
사용법: python gen_mock.py mock_01.json <캔버스 루트>
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / d) for d in ("common", "english", "korean", "math")]

from check_mock import run as run_checks
from gen_english import PAD_X, ROOM, ROOT, measure, write_canvas
from sheet_page import A4_H, A4_W, FONTS, page  # noqa: E402  (gen_v3가 경로를 더한 뒤에 불러야 함)
from gen_variants import SERIF, ItemTypeset, answer_card, answer_label, quick_table, sub_block, table
from parts import (band, CIRCLED, LICENSE, license_mark, date_name, ACC_TEXT, ACC_TINT, FS_NOTE, FS_SEC, FS_TITLE, GRAY, INK, LINE, MAIN, RADIUS, ROW_HEAD, SUBJECT,
                   TABLE_TOP, TD, esc, sec_head)
import edge
from type_basis import fmt, grade_of, judge
from variants import build, load, open_first, typeset_class

DOC = "8 실전예상문제"                         # 시험 범위 전체 한 세트(사용자 2026-11-26), 문서 차례는 docs.py 설명
COL_GAP = 28
COL_W = (A4_W - 2 * PAD_X - COL_GAP) / 2        # 단 폭
MAST_H = 118                                     # 첫 쪽 표제부 높이
RUN_H = 46                                       # 둘째 쪽부터 쪽 머리 높이
TOP, BOTTOM = 34, 56                             # 쪽 위·아래 여백
COL_PAD = 14                                     # 단 위 여백
ITEM_GAP = 22


# ---------------------------------------------------------------- 자료

def load_mock(mock_file: str) -> tuple[dict, list[dict]]:
    """예상 문제지 자료와 문항 목록. 문항에는 지문(p)과 등급(grade)을 붙인다."""
    mock = open_first(mock_file)
    items = []
    for it in mock["items"]:
        p = load(it["passage"])["passages"][0]
        row = next(r for r in judge(p) if r["type"] == it["type"])
        meta = load(it["passage"])["meta"]
        items.append({**it, "p": p, "grade": grade_of(row), "source": f'{meta["exam"]} {p["no"]}번 변형'})
    return mock, items


# ---------------------------------------------------------------- 문제지 쪽 틀

def masthead(mock: dict, items: list[dict]) -> str:
    badge = (f'<div style="width: 60px; height: 60px; background: {MAIN}; color: #FFFFFF; border-radius: {RADIUS}px {RADIUS}px {RADIUS}px 0; '
             f'display: flex; flex-direction: column; align-items: center; justify-content: center; line-height: 1.1">'
             f'<span style="font-size: {FS_NOTE}px; font-weight: 700">제</span>'
             f'<b style="font-size: 26px; font-weight: 900">{mock["round"]}</b>'
             f'<span style="font-size: {FS_NOTE}px; font-weight: 700">회</span></div>')
    title = (f'<div style="flex: 1; text-align: center; line-height: 1.3"><div style="font-size: {FS_NOTE}px; color: {GRAY}">'
             f'{esc(mock["subtitle"])}</div><h1 style="margin: 0; font-family: {SERIF}; font-size: 30px; font-weight: 900; '
             f'letter-spacing: 8px">{esc(mock["area"])}</h1></div>')
    fields = date_name(92)
    info = (f'<div style="display: flex; justify-content: space-between; font-size: {FS_NOTE}px; color: {GRAY}; margin-top: 8px">'
            f'<span>{esc(mock["counts"])}</span><span>{esc(mock["points_note"])}</span></div>')
    return (f'<header><div style="display: flex; align-items: center; gap: 16px">{badge}{title}{fields}</div>'
            f'<div style="height: 4px; margin-top: 10px; {band(60)}"></div>'
            f'{info}</header>')


def running_head(page_no: int, mock: dict) -> str:
    num = f'<b style="font-size: 24px; color: {MAIN}">{page_no}</b>'
    left, right = (num, "") if page_no % 2 == 0 else ("", num)
    return (f'<header style="display: grid; grid-template-columns: 1fr auto 1fr; align-items: end; padding-bottom: 6px; '
            f'border-bottom: 2px solid {MAIN}"><span>{left}</span>'
            f'<b style="font-family: {SERIF}; font-size: 18px; letter-spacing: 6px">{esc(mock["area"])}</b>'
            f'<span style="text-align: right">{right}</span></header>')


def sheet_page(title: str, head_html: str, left: list[str], right: list[str], no: int, total: int) -> str:
    foot_html = (f'<footer style="position: absolute; left: 0; right: 0; bottom: 20px; text-align: center; font-size: {FS_NOTE}px">'
                 f'<span style="border: 1px solid {INK}; padding: 2px 12px"><b>{no}</b> / {total}</span>'
                 + (f'<span style="position: absolute; left: {PAD_X}px; bottom: 2px; color: {GRAY}">{esc(LICENSE)}</span>' if LICENSE else '')
                 + '</footer>')
    style = f"padding: {TOP}px {PAD_X}px {BOTTOM}px; display: flex; flex-direction: column"

    def column(blocks: list[str]) -> str:
        spread = "space-between" if len(blocks) > 1 else "flex-start"
        return (f'<div style="display: flex; flex-direction: column; justify-content: {spread}; gap: {ITEM_GAP}px; min-width: 0">'
                f'{"".join(blocks)}</div>')
    grid = (f'<div style="flex: 1; display: grid; grid-template-columns: {COL_W}px 1px {COL_W}px; column-gap: {(COL_GAP - 1) / 2}px; '
            f'padding-top: {COL_PAD}px; min-height: 0">{column(left)}<div style="background: {LINE}"></div>{column(right)}</div>')
    return page(title, A4_W, A4_H, style, head_html + grid + foot_html)


# ---------------------------------------------------------------- 쪽 나누기

SHEET_SIZES = {"body_px": 12.2, "stem_px": 11.6, "num_px": 13.4, "note_px": 11.0}   # 한 단에 두 문항이 들어가게


class SheetTypeset(typeset_class()):
    """수능 조판을 문제지 단 폭에 맞춰 쓴다(글자 크기는 A4 두 단에 맞춰 한 단계 줄임)."""

    def __init__(self, subject: str) -> None:
        super().__init__(subject)
        self.s = {**self.s, **SHEET_SIZES}

    def column_width(self) -> float:
        return COL_W - self.s["num_px"] * 0.95


def writing_html(item: dict, ts: SheetTypeset) -> str:
    """서술형: 번호·발문은 다른 문항과 같은 꼴, 아래에 자료·보기·조건·답 줄."""
    stem = ts.stem({"no": item["no"], "stem": item["stem"], "source": item["source"]})
    subs = "".join(sub_block(s, item["p"], ts.s["body_px"], ts.s["stem_px"]) for s in item["subs"])
    # 문제지에서는 상자 안팎 여백과 답 줄을 조금 좁혀 한 단에 두 문항이 들어가게 한다
    subs = (subs.replace("padding: 8px 12px", "padding: 4px 12px").replace("margin: 8px 0", "margin: 5px 0")
            .replace("line-height: 1.6", "line-height: 1.5").replace("line-height: 1.55", "line-height: 1.48"))
    return f'<section style="display: flex; flex-direction: column; gap: 4px">{stem}<div style="margin-left: {ts.s["num_px"] * 0.95:.1f}px">{subs}</div></section>'


def item_html(item: dict, ts: SheetTypeset) -> str:
    if "subs" in item:
        return writing_html(item, ts)
    built = build(item, item["p"], item)
    built["no"], built["points"], built["source"] = item["no"], item.get("points", 2), item["source"]
    return ts.item(built)


def measure_items(items: list[dict]) -> list[float]:
    """단 폭에서 실제 높이(Edge)."""
    ts = SheetTypeset("영어")
    body = "".join(f'<div class="m" style="width: {COL_W}px; display: flow-root">{item_html(it, ts)}</div>' for it in items)
    doc = (f'<!doctype html><html><head><meta charset="utf-8">{FONTS}</head>'
           f'<body style="margin: 0; word-break: keep-all">{body}</body></html>')
    return edge.measure(doc, "() => [...document.querySelectorAll('.m')].map(e => e.getBoundingClientRect().height)")


REST_ROOM = A4_H - TOP - BOTTOM - RUN_H - COL_PAD      # 둘째 쪽부터 단 높이


def allocate(heights: list[float]) -> list[list[int]]:
    """문항 순서대로 단을 채운다. 첫 쪽은 표제부 아래, 나머지 쪽은 쪽 머리 아래 높이."""
    first = A4_H - TOP - BOTTOM - MAST_H - COL_PAD
    rest = REST_ROOM
    cols: list[list[int]] = []
    k = 0
    while k < len(heights):
        room = first if len(cols) < 2 else rest
        used, col = 0.0, []
        while k < len(heights) and (not col or used + ITEM_GAP + heights[k] <= room):
            used += heights[k] + (ITEM_GAP if col else 0)
            col.append(k)
            k += 1
        cols.append(col)
    return cols


def sheet_files(mock: dict, items: list[dict]) -> list[tuple[str, str]]:
    ts = SheetTypeset("영어")
    heights = measure_items(items)
    cols = allocate(heights)
    blocks = [[item_html(items[k], ts) for k in col] for col in cols]
    if len(blocks) % 2:
        blocks.append([])                                 # 남는 단은 비워 둔다
    pages = [blocks[i:i + 2] for i in range(0, len(blocks), 2)]
    out = []
    for n, (left, right) in enumerate(pages, 1):
        head_html = masthead(mock, items) if n == 1 else running_head(n, mock)
        out.append((f"문제지 {n}쪽", sheet_page(f"문제지 {n}쪽", head_html, left, right, n, len(pages))))
    return out


# ---------------------------------------------------------------- 출제 구성표, 정답과 해설

def teacher_page(title: str, meta: dict, no: int, body: str, mock: dict) -> str:
    badge = (f'<div style="width: 52px; height: 52px; background: {MAIN}; color: #FFFFFF; display: flex; flex-direction: column; '
             f'align-items: center; justify-content: center; line-height: 1; border-radius: {RADIUS}px {RADIUS}px {RADIUS}px 0">'
             f'<span style="font-size: {FS_NOTE}px; font-weight: 700; margin-bottom: 3px">{esc(SUBJECT)}</span>'
             f'<span style="font-size: {FS_TITLE}px; font-weight: 900">{mock["round"]}</span></div>')
    head_title = (f'<div style="line-height: 1.3"><div style="font-size: {FS_SEC}px; font-weight: 900">실전예상문제</div>'
                  f'<div style="font-size: {FS_NOTE}px; color: {GRAY}">{esc(mock["subtitle"])}</div></div>')
    rule = (f'<div style="position: absolute; left: 0; right: 0; bottom: -4px; height: 4px; '
            f'{band(52)}"></div>')
    head_html = (f'<header style="position: absolute; left: {PAD_X}px; right: {PAD_X}px; top: 20px; display: flex; align-items: center; '
                 f'gap: 12px; padding-bottom: 8px">{badge}{head_title}<b style="margin-left: auto; color: {GRAY}; '
                 f'font-size: {FS_NOTE}px">{esc(title)}</b>{rule}</header>')
    foot_html = (f'<footer style="position: absolute; left: {PAD_X}px; right: {PAD_X}px; bottom: 24px; display: flex; '
                 f'justify-content: space-between; align-items: center; font-size: {FS_NOTE}px; color: {GRAY}; '
                 f'border-top: 1px solid {LINE}; padding-top: 4px">{license_mark()}<span><b style="color: {MAIN}">'
                 f'{esc(SUBJECT)} 예상 {mock["round"]}회</b> · {no}쪽</span></footer>')
    return page(title, A4_W, A4_H, ROOT, head_html + body + foot_html)


def plan_rows(items: list[dict]) -> str:
    out = ""
    for it in items:
        g = it["grade"]
        tint = f"; background: {ACC_TINT}; color: {ACC_TEXT}" if g == "A" else f"; color: {MAIN}"
        out += (f'<div style="{ROW_HEAD}; color: {MAIN}">{it["no"]}</div>'
                f'<div style="{TD}; align-items: center; white-space: nowrap">{it["p"]["no"]}번</div>'
                f'<div style="{TD}; align-items: center; color: {GRAY}">{esc(it["p"]["type"])}</div>'
                f'<div style="{TD}; align-items: center; font-weight: 700; white-space: nowrap">{esc(it["label"])}</div>'
                f'<div style="{ROW_HEAD}{tint}">{g}</div>'
                f'<div style="{TD}; align-items: center; white-space: nowrap">{fmt(it["anchors"])}</div>'
                f'<div style="{TD}">{esc(it["target"])}</div>'
                f'<div style="{TD}; align-items: center; font-weight: 700">{answer_label(it)}</div>')
    return out


def plan_page(mock: dict, items: list[dict], meta: dict) -> str:
    heads = [("번호", True), ("지문", True), ("원래 유형", True), ("이번 유형", True), ("등급", True), ("근거 문장", True),
             ("노릴 곳", False), ("정답", True)]
    plan = table("40px 56px 72px 84px 44px 84px 1fr 44px", heads, plan_rows(items))
    cells = "".join(f'<div style="{TD}; align-items: center; border-right: 1px solid {LINE}"><b style="font-size: {FS_SEC}px; '
                    f'color: {ACC_TEXT if g == "A" else MAIN}">{g} {sum(it["grade"] == g for it in items)}문항</b>'
                    f'<span style="font-size: {FS_NOTE}px; color: {GRAY}">목표 {mock["ratio"][g]}%</span></div>' for g in "ABC")
    body = (f'{sec_head("출제 구성표", "지문의 출제 데이터로 엮은 문항")}{plan}'
            f'<div style="margin-top: 20px">{sec_head("등급 비율")}<div style="display: grid; grid-template-columns: repeat(3, 1fr); '
            f'{TABLE_TOP}">{cells}</div></div>'
            f'<div style="margin-top: 20px">{quick_table({"items": items})}</div>')
    return teacher_page("출제 구성표", meta, 1, body, mock)


def teacher_problem(it: dict) -> str:
    """강사용에 싣는 문제: 학생 문제지와 같은 글·선지(한 단 폭이 아니라 쪽 폭으로)."""
    ts = ItemTypeset("영어")
    if "subs" in it:
        return ts.stem({"no": it["no"], "stem": it["stem"], "source": None}) + "".join(sub_block({**s, "lines": 0}, it["p"]) for s in it["subs"])
    built = build(it, it["p"], it)
    return marked(ts.item({**built, "no": it["no"], "points": it.get("points", 2), "source": None}), it)


EVIDENCE = f"background: {ACC_TINT}; border-bottom: 1.5px solid {ACC_TEXT}"


def marked(html: str, it: dict) -> str:
    """강사용 문제 위 시각 표시(사용자 11-26 "문장에 어떤 시각적인 표시도"): 해설의 근거 구절을 지문에서 형광 밑줄로,
    정답 선지를 굵게·테두리로. 지문에 그대로 한 번 나오는 구절만 표시한다(없으면 표시 없이 둔다)."""
    for piece in (x.strip() for x in it["explain"]["evidence"].split(", ")):
        needle = once(html, piece)
        if len(piece) > 6 and needle:
            html = html.replace(needle, f'<span style="{EVIDENCE}">{needle}</span>')
    if "answer" in it:
        # 정답 선지도 따옴표 꼴을 맞춰 찾고, 글로 못 찾으면(요약 (A)–(B) 선지 등) 동그라미 번호에 테두리(리뷰 11-27)
        needle = once(html, it["choices"][it["answer"] - 1]) or once(html, CIRCLED[it["answer"] - 1])
        if needle:
            html = html.replace(needle, f'<b style="border: 1.5px solid {ACC_TEXT}; border-radius: 3px; padding: 0 3px">{needle}</b>')
        else:
            print(f'알림 · 실전예상 {it["no"]}번: 정답 선지 표시를 붙이지 못함(문제 글에서 찾지 못함)', file=sys.stderr)
    return html


def once(html: str, text: str) -> str:
    """쪽 html에 꼭 한 번 나오는 꼴(따옴표 꼴 네 가지)을 돌려준다. 없으면 빈 글."""
    e = esc(text)
    ways = (e, e.replace("&#x27;", "&#39;"), e.replace("&#x27;", "'"), e.replace("&#x27;", "’"))
    return next((n for n in ways if n and html.count(n) == 1), "")


def answer_pages(items: list[dict]) -> list[str]:
    """정답과 해설: 문항마다 문제를 그대로 싣고 바로 아래에 정답·핵심·근거·오답(서술형은 채점) — 답만 모은 꼴은 쓰지 않는다
    (사용자 11-26 "학생은 문제를 푸는 형식의 자료면, 강사도 자료에도 문자를 함께 넣어두고 정답 및 해설 지도를 위한 자료를")."""
    cards = [answer_card(it, {"label": it["label"], "anchors": it["anchors"], "use": f'{it["p"]["no"]}번 지문'}, it["grade"],
                         teacher_problem(it)) for it in items]
    heights = measure(cards)
    pages, body, used = [], "", 0.0
    for card, h in zip(cards, heights):
        if body and used + h > ROOM:                        # 첫 카드가 한 쪽보다 커도 빈 쪽을 만들지 않음(리뷰 11-27)
            pages.append(body)
            body, used = "", 0
        body, used = body + card, used + h
    return [*pages, body]


# ---------------------------------------------------------------- 캔버스

def make_files(mock_file: str) -> tuple[dict[str, tuple[str, str]], dict]:
    failed = [msg for ok, msg in run_checks(mock_file) if not ok]
    if failed:
        raise SystemExit("점검 실패: " + " / ".join(failed))
    mock, items = load_mock(mock_file)
    meta = load(items[0]["passage"])["meta"]
    files: dict[str, tuple[str, str]] = {"Main.dc.html": ("출제 구성표", plan_page(mock, items, meta))}
    for k, (title, html) in enumerate(sheet_files(mock, items), 1):
        files[f"S{k}.dc.html"] = (title, html)
    for k, body in enumerate(answer_pages(items), 1):
        files[f"K{k}.dc.html"] = (f"정답과 해설 {k}", teacher_page("정답과 해설", meta, 1 + k, body, mock))
    return files, mock


def main(mock_file: str, root: str) -> None:
    files, mock = make_files(mock_file)
    rows = [[f for f in files if f.startswith("S")], [f for f in files if f.startswith(("Main", "K"))]]          # 문제지 줄, 해설 줄
    docs = [{"name": f"학생용/{DOC}", "set": 0, "files": rows[0]}, {"name": f"강사용/{DOC}", "set": 0, "files": rows[1]}]   # 저장(save.py)할 때 문서 이름
    write_canvas(files, rows, {"canvas_title": mock["canvas_title"], "canvas_note": f'{mock["title"]}: 문제지(2단) / 출제 구성표·정답과 해설'}, root, docs)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
