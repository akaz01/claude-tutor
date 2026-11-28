"""수학 동형·실전 예상 문제지와 해설지(사용자 11-28 "국어-영어-수학 모든 과목에서 구현").

자료 {meta, kind("동형"|"예상"), title, no(동형: 원본 번호), round(예상: 회), items[]}
  items는 유제(variants)와 같은 꼴: no(1부터 이어서), stem, choices(단답형은 []), answer, solution [식 줄…], why(실수에서 나온 선지),
  figure(있으면), score(예상: 2·3·4), type(단원).
  동형: original(원본 문항 번호, "1"이나 "1번" 모두 "1번"으로 보임), same(원본과 같은 점), diff(다른 점) — 원본과 같은 유형·풀이 구조에 수·조건만 바꾼 새 문항.
  예상: 시험 범위 유형으로 새로 낸 문항. 3점·4점은 발문 끝에 [3점]·[4점]을 붙인다.
문제지: 한 단에 한 문항, 문항 아래는 풀이 자리. 해설지: 빠른 정답 → 출제 구성표(동형은 원본과의 대응) → 문항 풀이, 두 단.
검산: 문항마다 verify 파일로 풀이와 다른 길로 답을 구하고 verify_common.check_lines로 풀이 식을 다시 계산한다(references/math.md).
사용법: python gen_math_set.py <동형·예상 자료.json> <캔버스 루트>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_math as gm  # noqa: E402,F401  (수학 과목 설정과 쪽 조각을 함께 쓴다)
from gen_math import (GRAY, KEY_GAP, KEY_LH, KEY_PX, KEY_W, LINE, MAIN, MAIN_TINT, NO_STEPS, ROOM, TABLE_TOP, TOP_GAP, TWO,  # noqa: E402
                      answer_text, date_name, mixed, problem, sec_head, sheet, two_columns, variant_piece)
from columns import Piece, flow  # noqa: E402

KINDS = ("동형", "예상")
SCORES = (2, 3, 4)                              # 예상 문항 배점(없으면 2점)
POINTS = re.compile(r"\[(\d)점\]")
QUICK_ROW = 10                                  # 빠른 정답 한 줄에 놓는 문항 수


def kind_of(data: dict) -> str:
    kind = data.get("kind")
    if kind not in KINDS:
        raise ValueError(f"kind는 {', '.join(KINDS)} 가운데 하나: {kind}")
    return kind


def check_numbers(items: list[dict]) -> None:
    got = [it["no"] for it in items]
    if got != list(range(1, len(got) + 1)):
        raise ValueError(f"문항 번호는 1부터 이어져야 함: {got}")


def check_mock(data: dict) -> None:
    """예상 자료: 회(round)가 있고 배점은 2·3·4점만(문제지 안내 '표시가 없는 문항은 2점'과 맞게)."""
    if not isinstance(data.get("round"), int):
        raise ValueError(f'예상 자료에는 회 번호 round(정수)가 필요함: {data.get("round")}')
    if bad := [it["no"] for it in data["items"] if it.get("score", 2) not in SCORES]:
        raise ValueError(f"배점은 2·3·4점만 쓸 수 있음: {bad}번")


def original_name(it: dict) -> str:
    o = str(it["original"]).strip()
    return f"{o}번" if o.isdigit() else o


def with_points(it: dict) -> dict:
    """3점·4점 문항은 발문 끝 글 줄에 [n점]을 붙인다(2점은 붙이지 않는다). 이미 적혀 있으면 score와 같은지만 본다."""
    written = [int(m) for x in it["stem"] if "t" in x for m in POINTS.findall(x["t"])]
    if written:
        if written != [it.get("score")]:
            raise ValueError(f'{it["no"]}번: 발문의 배점 표시 {written}가 score {it.get("score")}와 다름')
        return it
    if it.get("score") not in (3, 4):
        return it
    texts = [k for k, x in enumerate(it["stem"]) if "t" in x]
    if not texts:
        raise ValueError(f'{it["no"]}번: 배점 [{it["score"]}점]을 붙일 글 줄(t)이 발문에 없음. 식 뒤에 글 줄을 하나 두기')
    last = texts[-1]
    stem = [{**x, "t": x["t"] + f' [{it["score"]}점]'} if k == last else x for k, x in enumerate(it["stem"])]
    return {**it, "stem": stem}


def problem_pages(data: dict, kind: str) -> list[str]:
    tag = (lambda it: f'{original_name(it)} 동형') if kind == "동형" else (lambda it: f'실전예상 {data["round"]}회')
    shown = [problem(with_points(it) if kind == "예상" else it, tag(it)) for it in data["items"]]
    note = (f'<div style="height: 12px; line-height: 12px; font-size: 10px; color: {GRAY}; text-align: right">[3점], [4점] 표시가 없는 문항은 2점</div>'
            if kind == "예상" else TOP_GAP)
    return [(note if i == 0 else TOP_GAP) + two_columns(shown[i], "".join(shown[i + 1:i + 2])) for i in range(0, len(shown), 2)]


def quick(items: list[dict]) -> tuple[str, int]:
    """빠른 정답(열 문항씩 한 줄)과 그 높이."""
    rows = [items[i:i + QUICK_ROW] for i in range(0, len(items), QUICK_ROW)]
    grids = "".join(
        f'<div style="display: grid; grid-template-columns: repeat({QUICK_ROW}, 1fr); text-align: center; font-size: {KEY_PX}px; {TABLE_TOP}; '
        f'border-bottom: 1px solid {LINE}; margin-bottom: 4px">'
        + "".join(f'<b style="background: {MAIN_TINT}; color: {MAIN}; padding: 3px 0">{it["no"]}</b>' for it in row) + "<b></b>" * (QUICK_ROW - len(row))
        + "".join(f'<span style="padding: 3px 0; font-weight: 700">{answer_text(it)}</span>' for it in row) + "<span></span>" * (QUICK_ROW - len(row))
        + "</div>" for row in rows)
    height = 44 + 52 * len(rows)
    return f'<div style="height: {height}px">{sec_head("빠른 정답")}{grids}</div>', height


def plan_piece(data: dict, kind: str) -> str:
    if kind == "동형":
        head, cols = ["번호", "원본", "같은 점", "다른 점"], "36px 52px 1fr 1fr"
        rows = [[str(it["no"]), original_name(it), mixed(it["same"]), mixed(it["diff"])] for it in data["items"]]
        title = "원본과의 대응"
    else:
        head, cols = ["번호", "단원", "배점", "정답"], "36px 1fr 40px 40px"
        rows = [[str(it["no"]), mixed(it.get("type", "")), f'{it.get("score", 2)}점', answer_text(it)] for it in data["items"]]
        title = f'출제 구성표 · 모두 {sum(it.get("score", 2) for it in data["items"])}점'
    cell = f"padding: 3px 4px; border-bottom: 1px solid {LINE}"
    grid = "".join(f'<b style="{cell}; background: {MAIN_TINT}; color: {MAIN}">{h}</b>' for h in head)
    grid += "".join(f'<span style="{cell}">{c}</span>' for r in rows for c in r)
    return (f'<div style="padding-bottom: 14px">{sec_head(title)}'
            f'<div style="display: grid; grid-template-columns: {cols}; {TABLE_TOP}">{grid}</div></div>')


def key_pages(data: dict, kind: str) -> list[str]:
    """해설지: 빠른 정답 아래 두 단으로, 왼쪽 단부터 채운다."""
    style = f"font-size: {KEY_PX}px; line-height: {KEY_LH}; text-align: left; word-break: normal"
    pieces = [Piece(f'<div style="{style}">{x}</div>', False) for x in [plan_piece(data, kind), *[variant_piece(it) for it in data["items"]]]]
    top, top_h = quick(data["items"])
    first = [c.htmls for c in flow(pieces, KEY_W, ROOM - top_h - 8, sheet.FONTS)][:2]
    rest = pieces[sum(len(c) for c in first):]
    cols = [*first, *([c.htmls for c in flow(rest, KEY_W, ROOM - 24, sheet.FONTS)] if rest else [])]
    cols = cols if len(cols) % 2 == 0 else [*cols, []]
    pages = []
    for k in range(0, len(cols), 2):
        a, b = ("".join(c) for c in cols[k:k + 2])
        grid = (f'<div style="display: grid; grid-template-columns: {TWO}; column-gap: {KEY_GAP}px; position: relative"><span style="position: absolute; left: 50%; '
                f'top: 0; bottom: 0; border-left: 1px solid {LINE}"></span><div>{a}</div><div>{b}</div></div>')
        pages.append((top if k == 0 else TOP_GAP) + grid)
    return pages


def build(data: dict) -> tuple[dict[str, tuple[str, str]], list[list[str]]]:
    kind = kind_of(data)
    check_numbers(data["items"])
    if kind == "예상":
        check_mock(data)
    badge = str(data["round"] if kind == "예상" else data.get("no") or 1)
    tail = f'실전예상 {data["round"]}회' if kind == "예상" else f"{badge}번 동형"
    head = {"no": badge, "type": data["title"], "doc": data["title"]}
    dated = {**head, "right_html": f'<div style="margin-left: auto">{date_name(110)}</div>'}
    plain = {**head, "right_html": NO_STEPS}
    pages = [("문제지", x) for x in problem_pages(data, kind)] + [("해설지", x) for x in key_pages(data, kind)]
    first_key = next(i for i, (s, _) in enumerate(pages) if s == "해설지")
    files: dict[str, tuple[str, str]] = {}
    names = []
    for no, (stage, body) in enumerate(pages, 1):
        name = "Main.dc.html" if no == 1 else f"M{no}.dc.html"
        page_no = no if no <= first_key else no - first_key
        title = f"{stage} {page_no}"
        html = sheet.make_page(title, data["meta"], dated if stage == "문제지" else plain, {stage}, page_no, body)
        files[name] = (title, html.replace(f"{sheet.SUBJECT} {badge}번</b>", f"{sheet.SUBJECT} {tail}</b>"))
        names.append(name)
    return files, [names]


if __name__ == "__main__":
    src = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out_files, out_rows = build(src)
    sheet.write_canvas(out_files, out_rows, src["meta"], sys.argv[2])
