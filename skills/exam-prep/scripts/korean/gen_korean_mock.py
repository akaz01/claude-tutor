"""국어 실전 예상 문제지 — 시험 범위의 지문 여럿에 새 문항을 붙여 한 회 시험지로 묶는다(사용자 11-28 "국어-영어-수학 모든 과목에서 구현").

자료 mock_<회>.json: {title, canvas_title, canvas_note, round(회), notes(출제 원칙), sets: [세트…]}
  세트는 변형 세트와 같은 꼴: passage_file, passage_id, drop, marks, keep_mark, items, writing (references/korean.md '변형 세트').
  문항 번호는 세트 차례대로 1부터 이어지고, 세트 안에서는 선택형 다음 서술형이다(예: 1세트 1~4번·서술형 5번, 2세트 6번부터).
  서술형을 시험지 맨 끝에 모으는 꼴은 지원하지 않는다. 원래 시험 문항과 같은 것을 묻지 않는다.
쪽: 문제(지문마다 두 단) → 출제 구성표 → 정답과 해설. 문항 위 꼬리표와 쪽 아래는 '실전예상 n회'.
사용법: python gen_korean_mock.py <mock_<회>.json> <캔버스 루트>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import gen_korean_variants as gk
from korean_parts import CIRCLED, FS_TEXT, esc, sec_head, sheet, solution_block, table

STAGES = ["문제", "출제 구성표", "정답과 해설"]


def load_mock(path: str) -> tuple[dict, list[tuple[dict, dict, dict]]]:
    """(회 자료, [(세트, 시험 정보, 지문)…])."""
    m = json.loads(Path(path).read_text(encoding="utf-8"))
    base = Path(path).resolve().parent
    return m, [(s, *gk.load_passage(base, s["passage_file"], s["passage_id"])) for s in m["sets"]]


def check_numbers(sets: list[tuple[dict, dict, dict]]) -> None:
    laid = [x["no"] for s, _, _ in sets for x in [*s["items"], *s.get("writing", [])]]
    if laid != list(range(1, len(laid) + 1)):
        raise ValueError(f"문항 번호는 세트 차례대로 1부터 이어지고, 세트 안에서는 선택형 다음 서술형이어야 함: 지금 {laid}")


def plan_page(m: dict, sets: list[tuple[dict, dict, dict]]) -> str:
    rows = []
    for s, _, p in sets:
        where = p.get("title") or p["no"]
        rows += [[f'{it["no"]}번', where, gk.grade_of(p, it["kind"]), it["kind"], f'{it["score"]}점', CIRCLED[it["answer"] - 1]] for it in s["items"]]
        rows += [[f'{w["no"]}번', where, "필수", "서술형", f'{w["score"]}점', "서술"] for w in s.get("writing", [])]
    plan = table("1fr 44px 132px 44px 44px", ["번호", "지문", "등급", "유형", "배점", "정답"], rows)   # 첫 칸(번호)은 table이 이름 칸으로 둔다
    total = sum(it["score"] for s, _, _ in sets for it in [*s["items"], *s.get("writing", [])])
    notes = "".join(f'<div style="padding: 4px 0; border-bottom: 1px solid {gk.ko.LINE}">{esc(x)}</div>' for x in m.get("notes", []))
    return (f'<section>{sec_head("출제 구성표", f"모두 {total}점")}{plan}</section>'
            f'<section style="padding-top: 20px">{sec_head("출제 원칙")}<div style="font-size: {FS_TEXT}px; line-height: 1.6; padding-bottom: 20px">{notes}</div></section>')


def build(path: str) -> tuple[dict[str, tuple[str, str]], list[list[str]], dict]:
    m, sets = load_mock(path)
    check_numbers(sets)
    gk.check_items([it for s, _, _ in sets for it in s["items"]])
    sheet.STAGES = STAGES
    tag = f'실전예상 {m["round"]}회'
    pages: list[tuple[set[str], str]] = []
    keys: list[tuple[str, str]] = []
    for s, _, p in sets:
        items = [gk.question(it, tag) for it in s["items"]]
        pages += [({"문제"}, h) for h in gk.problem_pages({**s, "writing": s.get("writing", [])}, p, items, tag)]
        keys += [("정답과 해설", solution_block({**it, "source": gk.grade_of(p, it["kind"]) + "등급"})) for it in items]
        keys += [("정답과 해설", gk.writing_key(w)) for w in s.get("writing", [])]
    pages = [*pages, *gk.key_pages([("출제 구성표", plan_page(m, sets)), *keys])]
    meta = {**sets[0][1], "exam": m.get("exam", sets[0][1]["exam"])}
    head = {"no": str(m["round"]), "type": m["title"], "doc": m["title"]}
    mark_from, mark_to = f'{sheet.SUBJECT} {head["no"]}번</b>', f'{sheet.SUBJECT} {tag}</b>'
    files, names = {}, []
    first_key = next(k for k, (st, _) in enumerate(pages) if st != {"문제"})
    for no, (stage, body) in enumerate(pages, 1):
        name = "Main.dc.html" if no == 1 else f"S{no}.dc.html"
        title = f'{next(x for x in STAGES if x in stage)} {no}'
        p_head = {**head, "right_html": f'<div style="margin-left: auto">{gk.date_name(110)}</div>'} if stage == {"문제"} else head
        page_no = no if no <= first_key else no - first_key
        files[name] = (title, sheet.make_page(title, meta, p_head, stage, page_no, body).replace(mark_from, mark_to))
        names.append(name)
    return files, [names], {**meta, "canvas_title": m["canvas_title"], "canvas_note": m["canvas_note"]}


if __name__ == "__main__":
    out_files, out_rows, out_meta = build(sys.argv[1])
    sheet.write_canvas(out_files, out_rows, out_meta, sys.argv[2])
