"""국어 변형·동형 문제 세트 — 지문 자료의 지문에 새로 낸 문항을 붙인다.

변형(kind 없음 또는 "변형"): 원래 시험 지문(글자 그대로)에 새 문항.
동형(kind "동형", 사용자 11-28 "국어-영어-수학 모든 과목에서 구현"): 원본과 같은 갈래·글 구조·발문 유형으로 **새로 쓴 지문**
  (passage_file은 새 지문 자료, original은 원본 {passage_file, passage_id}, structure는 [[원본 자리, 새 지문 자리]…]).
  새 지문에 원본과 같은 어절이 여섯 개 이어진 곳이 있으면 멈춘다(밑줄 기호·문장부호는 빼고, 문장 경계를 건너서 견줌).
쪽: 문제(두 단, 왼쪽부터 채움) → 출제 설계표 → 정답과 해설. 등급은 지문 자료의 출제 포인트(grades)에서 가져온다.
사용법: python gen_korean_variants.py <변형·동형 자료.json> <캔버스 루트>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import korean_parts as ko
from check_korean import item_problems
from korean_parts import CIRCLED, FS_TEXT, esc, sec_head, sheet, solution_block, table

from parts import date_name  # noqa: E402
from variants import source_tag  # noqa: E402

STAGES = ["문제", "출제 설계표", "정답과 해설"]
KINDS = ("변형", "동형")
COPY_RUN = 6                                              # 원본과 같은 어절이 이만큼 이어지면 옮겨 쓴 것으로 본다
NOT_LETTER = re.compile(r"[^0-9A-Za-z가-힣]")              # 밑줄 기호(㉠·ⓐ)와 문장부호는 견주지 않는다


def kind_of(v: dict) -> str:
    kind = v.get("kind", "변형")
    if kind not in KINDS:
        raise ValueError(f"kind는 {', '.join(KINDS)} 가운데 하나: {kind}")
    return kind


def load_passage(base: Path, passage_file: str, passage_id: str) -> tuple[dict, dict]:
    """(시험 정보, 지문)."""
    data = json.loads((base / passage_file).read_text(encoding="utf-8"))
    found = [x for x in data["passages"] if x["id"] == passage_id]
    if not found:
        raise ValueError(f'{passage_file}에 지문 id {passage_id}가 없음 (있는 id: {", ".join(x["id"] for x in data["passages"])})')
    return data["meta"], found[0]


def load_set(path: str) -> tuple[dict, dict, dict]:
    """(세트, 시험 정보, 지문)."""
    v = json.loads(Path(path).read_text(encoding="utf-8"))
    meta, p = load_passage(Path(path).resolve().parent, v["passage_file"], v["passage_id"])
    return v, meta, p


def passage_words(p: dict) -> list[str]:
    """지문 전체를 한 줄로 이은 어절(기호·문장부호를 뺀 글자만). 문장을 나누거나 밑줄 자리를 바꿔 옮겨도 잡히게."""
    raw = (w for para in p["paragraphs"] for s in para["sentences"] for w in ko.plain(s).replace("¶", " ").split())
    return [w for w in (NOT_LETTER.sub("", x) for x in raw) if w]


def copied_runs(orig: dict, new: dict, n: int = COPY_RUN) -> list[str]:
    """새 지문에서 원본과 어절 n개가 이어서 같은 곳(옮겨 쓴 곳)."""
    ow, nw = passage_words(orig), passage_words(new)
    seen = {tuple(ow[k:k + n]) for k in range(len(ow) - n + 1)}
    return [" ".join(nw[k:k + n]) for k in range(len(nw) - n + 1) if tuple(nw[k:k + n]) in seen]


def check_items(items: list[dict]) -> None:
    """새 문항의 정답·판정·근거를 원래 시험 문항과 같은 규칙으로 본다."""
    if bad := [x for it in items for x in item_problems(it)]:
        raise ValueError("문항 꼴이 맞지 않음: " + " / ".join(bad))


def grade_of(p: dict, kind: str) -> str:
    """유형 이름이 들어 있는 등급. 서술형은 시·도 규정상 늘 포함하므로 '필수'."""
    if kind.startswith("서술형"):
        return "필수"
    found = [g for g, kinds, _ in p["grades"] if kind in kinds]
    if len(found) != 1:
        raise ValueError(f"등급을 하나로 정할 수 없음: {kind} → {found}")
    return found[0]


def question(it: dict, source: str) -> dict:
    return {**it, "source": source, "path": it.get("path", "")}


def writing_html(w: dict, source: str) -> str:
    conds = "".join(f'<div style="display: grid; grid-template-columns: 18px 1fr"><span>{k}.</span><span>{esc(c)}</span></div>'
                    for k, c in enumerate(w["conditions"], 1))
    lines = "".join(f'<div style="height: 30px; border-bottom: 1px solid {ko.LINE}"></div>' for _ in range(w["lines"]))
    return (f'<div style="font-family: {ko.SERIF}; font-size: {FS_TEXT}px; line-height: 1.6; word-break: break-all; padding: {ko.ITEM_TOP}px 0 4px">'
            f'{source_tag(source)}<p style="margin: 0 0 6px; text-align: left"><b style="font-size: {ko.FS_EN}px">{w["no"]}.</b> {esc(w["ask"]).replace("&lt;조건&gt;", "<span style=\"white-space: nowrap\">&lt;조건&gt;</span>")} [{w["score"]}점]</p>'
            f'<div style="border: 1px solid {ko.INK}; padding: 6px 10px"><b>&lt;조건&gt;</b>{conds}</div>'
            f'<div style="padding-top: 4px"><b>답:</b>{lines}</div></div>')


def remark(v: dict, p: dict) -> list[dict]:
    """분석 표시와 원래 시험의 기호(drop)를 지우고, 이 세트의 밑줄 기호(marks)를 새로 붙인다."""
    out = []
    left = dict(v["marks"])
    for para in p["paragraphs"]:
        sents = []
        for s in para["sentences"]:
            s = ko.plain(s)
            for d in v.get("drop", []):
                s = s.replace(d, "")
            for m, phrase in list(left.items()):
                if phrase in s:
                    s = s.replace(phrase, m + phrase, 1)
                    left.pop(m)
            sents.append(s)
        out.append({k: x for k, x in {**para, "sentences": sents}.items() if k != "mark" or v.get("keep_mark")})
    if left:
        raise ValueError(f"지문에 없는 밑줄 구절: {left}")
    return out


def problem_pages(v: dict, p: dict, items: list[dict], source: str) -> list[str]:
    """지문 → 선택형 → 서술형을 왼쪽 단부터 채운다. 서술형은 문항 조각으로 끼워 넣는다."""
    q = {**p, "paragraphs": remark(v, p), "underlines": [m + s for m, s in v["marks"]], "questions": items, "read_title": "문제",
         "by": p.get("by", ""), "extra_items": [writing_html(w, source) for w in v["writing"]]}
    return ko.solve_pages(q)


def plan_page(v: dict, p: dict, items: list[dict]) -> str:
    rows = [[f'{it["no"]}번', it["kind"], it["target"], f'{it["score"]}점', CIRCLED[it["answer"] - 1], it["trap_used"]] for it in items]
    rows += [[f'{w["no"]}번', "서술형", w["target"], f'{w["score"]}점', "서술", "채점 요소 " + str(len(w["scoring"])) + "개"] for w in v["writing"]]
    body = [[r[0], grade_of(p, r[1]), *r[1:]] for r in rows]
    plan = table("52px 132px 1fr 44px 44px 170px", ["번호", "등급", "유형", "노린 곳", "배점", "정답", "쓴 함정"], body)
    avoid = "".join(f'<div style="padding: 4px 0; border-bottom: 1px solid {ko.LINE}">{esc(x)}</div>' for x in v["notes"])
    same = kind_of(v) == "동형"
    pairs = (f'<section style="padding-top: 20px">{sec_head("원본과 새 지문의 구조")}'
             f'{table("1fr 1fr", ["차례", "원본", "새 지문"], [[str(k), a, b] for k, (a, b) in enumerate(v["structure"], 1)])}</section>') if same else ""   # table은 맨 앞 이름 칸을 하나 더 둔다
    return (f'<section>{sec_head("출제 설계표")}{plan}</section>{pairs}'
            f'<section style="padding-top: 20px">{sec_head("원본과 같게 한 점" if same else "원래 문항과 다르게 낸 점")}'
            f'<div style="font-size: {FS_TEXT}px; line-height: 1.6; padding-bottom: 20px">{avoid}</div></section>')


def writing_key(w: dict) -> str:
    rows = [["예시 답", w["answer"]], *[[f"요소 {k}", s] for k, s in enumerate(w["scoring"], 1)], ["감점", w["minus"]]]
    return (f'<section style="padding-bottom: 14px">{sec_head(f"{w["no"]}번 · 서술형", f"{w["score"]}점")}'
            f'{ko.kv_rows([("발문", w["ask"], True)])}<div style="margin-top: 4px">{table("1fr", [], rows)}</div></section>')


TIGHT = ("padding: 5px 8px", "padding: 3px 8px")          # 표 칸 위아래 여백을 줄여 쪽수가 줄면 그 꼴을 쓴다
TAIL = 12                                                 # 쪽 끝 조각의 아래 여백(안 보임)


def pack(blocks: list[tuple[str, str]]) -> list[tuple[set[str], str]]:
    """설계표 아래부터 해설을 이어 싣는다."""
    pages: list[tuple[set[str], str]] = []
    cur: list[tuple[str, str]] = []
    used = 0.0

    def closed() -> tuple[set[str], str]:
        return ({s for s, _ in cur}, "".join(x for _, x in cur))
    for block, h in zip(blocks, sheet.measure_flow([x for _, x in blocks])):
        if cur and used + h - TAIL > ko.ROOM:
            pages = [*pages, closed()]
            cur, used = [], 0.0
        cur, used = [*cur, block], used + h
    return [*pages, closed()]


def key_pages(blocks: list[tuple[str, str]]) -> list[tuple[set[str], str]]:
    wide, tight = pack(blocks), pack([(s, x.replace(*TIGHT)) for s, x in blocks])
    return tight if len(tight) < len(wide) else wide


def build(path: str) -> tuple[dict[str, tuple[str, str]], list[list[str]], dict]:
    v, meta, p = load_set(path)
    kind = kind_of(v)
    if kind == "동형":
        _, orig = load_passage(Path(path).resolve().parent, v["original"]["passage_file"], v["original"]["passage_id"])
        if copied := copied_runs(orig, p):
            raise ValueError(f"새 지문이 원본을 옮겨 씀(어절 {COPY_RUN}개 이어서 같음): {copied[:3]}")
    check_items(v["items"])
    sheet.STAGES = STAGES
    source = f'{p["source"]} {kind}'
    items = [question(it, source) for it in v["items"]]
    pages: list[tuple[set[str], str]] = [({"문제"}, h) for h in problem_pages(v, p, items, source)]
    blocks = ([("출제 설계표", plan_page(v, p, items))]
              + [("정답과 해설", solution_block({**it, "source": grade_of(p, it["kind"]) + "등급"})) for it in items]
              + [("정답과 해설", writing_key(w)) for w in v["writing"]])
    pages = [*pages, *key_pages(blocks)]
    head = {**p, "type": v["title"]}
    files, names = {}, []
    first_key = next(k for k, (s, _) in enumerate(pages) if s != {"문제"})          # 문제지와 해설지는 저마다 1쪽부터
    for no, (stage, body) in enumerate(pages, 1):
        name = "Main.dc.html" if no == 1 else f'S{no}.dc.html'
        title = f'{next(s for s in STAGES if s in stage)} {no}'
        p_head = {**head, "right_html": f'<div style="margin-left: auto">{date_name(110)}</div>'} if stage == {"문제"} else head
        files[name] = (title, sheet.make_page(title, meta, p_head, stage, no if no <= first_key else no - first_key, body))
        names.append(name)
    return files, [names], {**meta, "canvas_title": v["canvas_title"], "canvas_note": v["canvas_note"]}


if __name__ == "__main__":
    out_files, out_rows, out_meta = build(sys.argv[1])
    sheet.write_canvas(out_files, out_rows, out_meta, sys.argv[2])
