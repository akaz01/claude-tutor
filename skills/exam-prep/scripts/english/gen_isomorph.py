"""동형 문제 세트: 원본과 같은 발문·같은 유형·같은 글 구조로 새로 쓴 지문 두 문항을 한 쪽에(사용자 2026-11-26).

새 글은 원본의 뼈대(주제문 자리, 연결어, 예시, 결론)를 따르되 소재와 문장은 새로 쓴다. 원본 문장을 옮겨 쓰지 않는다.
학생용: 한 쪽에 두 문항. 강사용: 변형문제 강의와 같은 꼴(사용자 2026-11-26 "동형문제 강사용도 변형문제 강사용처럼 세부적인 해설, 문제도 담아두고"):
  문제 → 풀이(단계·근거·그래서, 결론과 검산) → 선지 하나씩 → 선지의 단어 → 구조 대응 → 해석 → 수업 질문 → 자주 하는 실수.
자료 isomorph_<번호>.json(지문 자료와 같은 폴더)
  {"passage": 지문 자료 파일, "no": 원본 번호,
   "items": [{"no", "title_ko", "passage": [글], "choices": 다섯, "answer": 1~5, "footnotes": [], "ko": 새 글 해석,
              "structure": [[원본의 자리, 새 글의 자리]…],
              "lecture": {"skill", "logic": [[할 일, 근거, 그래서]…], "final", "check", "choices": [[뜻, 강의할 말, 판정]] 다섯(정답 자리에만 "정답"),
                          "words": [[단어, 뜻, 유의어, 반의어]…](없으면 –), "ask": [[물음, 기대하는 답]…], "mistakes": [[실수, 바로잡는 말]…]}}]}
  발문은 원본 문제의 것을 그대로 쓴다(자료에 적지 않는다). 빈칸 유형이면 글에 ____가 있어야 한다.
  어법: 글에 ①__낱말__~⑤__낱말__(밑줄), 선지 ①~⑤. 요약: passage 끝 줄 "→ … (A)______ … (B)______", 선지 "낱말 – 낱말".
  순서·문장 삽입은 "given"(주어진 글 상자)을 둔다. 순서: passage는 "(A) …", "(B) …", "(C) …". 삽입: 글에 ( ① )~( ⑤ ), 선지는 ①~⑤.
사용법: python gen_isomorph.py isomorph_23.json <캔버스 루트>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / d) for d in ("common", "english", "korean", "math")]

import docs
from gen_english import measure_flow, write_canvas
from gen_variants import LECTURE_KEYS, ItemTypeset, choice_rows, final_box, logic_rows, make_page, name_fields, page_groups, two_a_page, word_line
from parts import ACC_TEXT, CIRCLED, FS_NOTE, FS_SEC, FS_TEXT, FS_TITLE, GRAY, LINE, MAIN, RADIUS, esc, sec_head
from variants import load, open_first, sentence

DOC = "7 동형문제"
NAME = "동형 문제"
PER_SET = 2                                      # 지문마다 문항 수(사용자 2026-11-26 "2문항, 한 쪽")
LENGTH_RANGE = (0.75, 1.3)                       # 원본 낱말 수에 견준 새 글 길이
SHARED_RUN = 7                                   # 원본과 이만큼 잇달아 같은 낱말이 나오면 옮겨 쓴 것으로 본다
BLANK = "____"
WORD = re.compile(r"[a-z']+")


def words(text: str) -> list[str]:
    return WORD.findall(text.lower())


def shared_runs(new: str, old: list[str], n: int = SHARED_RUN) -> list[str]:
    """새 글에서 원본과 n낱말 잇달아 같은 곳."""
    grams = {tuple(old[k:k + n]) for k in range(len(old) - n + 1)}
    mine = words(new)
    return [" ".join(mine[k:k + n]) for k in range(len(mine) - n + 1) if tuple(mine[k:k + n]) in grams]


def form_faults(it: dict, ask: str) -> list[str]:
    """유형마다 글의 꼴(조판 typeset.py가 그리는 표시). 어법: 밑줄 ①__낱말__~⑤__낱말__ 하나씩, 선지 ①~⑤.
    요약: 글 끝에 '→ … (A)______ … (B)______' 요약문 한 줄, 선지는 '낱말 – 낱말' 다섯(29·40번, 11-26)."""
    no, text = it["no"], " ".join(it["passage"])
    bad = []
    if "어법" in ask:
        counts = [len(re.findall(rf"{mark}__[^_]+__", text)) for mark in CIRCLED[:5]]
        bad += [f"{no}번: 어법 밑줄은 ①__낱말__~⑤__낱말__ 하나씩(지금 {counts})"] if counts != [1] * 5 else []
        bad += [f"{no}번: 어법 선지는 ①~⑤"] if it["choices"] != list(CIRCLED[:5]) else []
    if "요약" in ask:
        lines = [l for l in it["passage"] if l.startswith("→")]
        bad += [f"{no}번: 요약문은 글 끝 한 줄 '→ … (A)______ … (B)______'"] if (
            len(lines) != 1 or it["passage"][-1] != lines[0] or "(A)____" not in lines[0] or "(B)____" not in lines[0]) else []
        bad += [f"{no}번: 요약 선지는 '낱말 – 낱말' 다섯"] if any(c.count(" – ") != 1 for c in it["choices"]) else []
    return bad


def item_faults(it: dict, original: list[str], blank_type: bool, ask: str = "") -> list[str]:
    no, text = it["no"], " ".join([it.get("given", ""), *it["passage"]])          # 주어진 글도 길이·옮겨 쓰기 검사에 넣는다
    low, high = LENGTH_RANGE
    bad = [f"{no}번: 선지 다섯, 정답 1~5"] if len(it["choices"]) != 5 or it["answer"] not in range(1, 6) else []
    bad += form_faults(it, ask)
    bad += [f"{no}번: 구조 대응이 셋 이상이어야 함"] if len(it["structure"]) < 3 or any(len(r) != 2 for r in it["structure"]) else []
    bad += [f"{no}번: 빈칸 유형인데 글에 {BLANK}가 없음"] if blank_type and BLANK not in text else []
    bad += [f"{no}번: 낱말 {len(words(text))}개(원본 {len(original)}개의 {low}~{high}배)"] if not low * len(original) <= len(words(text)) <= high * len(original) else []
    copied = shared_runs(text, original)
    bad += [f'{no}번: 원본을 옮겨 쓴 곳 "{copied[0]}"'] if copied else []
    bad += [f"{no}번: {k}가 비어 있음" for k in ("title_ko", "ko") if not it.get(k)]
    return bad + lecture_faults(it)


def lecture_faults(it: dict) -> list[str]:
    no, x = it["no"], it.get("lecture", {})
    bad = [f"{no}번 강의: {k}가 비어 있음" for k in LECTURE_KEYS if not x.get(k)]
    marks = [k for k, c in enumerate(x.get("choices", []), 1) if len(c) == 3 and c[2] == "정답"]
    if len(x.get("choices", [])) != 5 or marks != [it["answer"]]:
        bad.append(f"{no}번 강의: 선지 풀이 {len(x.get('choices', []))}개, 정답 표시 {marks}, 실제 정답 {it['answer']}")
    return bad


def check(v: dict, p: dict) -> list[str]:
    """동형 자료의 결함(없으면 빈 목록)."""
    original = words(" ".join(sentence(p, s["n"]) for s in p["sentences"]))
    blank_type = "빈칸" in p["question"]["ask"]
    items = v["items"]
    bad = [] if len(items) == PER_SET else [f"문항 {len(items)}개(지문마다 {PER_SET}개)"]
    answers = [it["answer"] for it in items]
    bad += [] if len(set(answers)) == len(answers) else [f"정답 번호가 겹침 {answers}"]
    return bad + [m for it in items for m in item_faults(it, original, blank_type, p["question"]["ask"])]


def typeset_item(it: dict, stem: str) -> dict:
    """조판에 넘길 문항. given(순서·삽입의 주어진 글 상자)은 있을 때만."""
    return {"no": it["no"], "stem": stem, "passage": it["passage"], "choices": it["choices"], "footnotes": it.get("footnotes", []), "source": None,
            **({"given": it["given"]} if it.get("given") else {})}


def item_body(it: dict, stem: str) -> str:
    return f'<div style="padding-top: 6px">{ItemTypeset("영어").item(typeset_item(it, stem))}</div>'


def part(name: str, body: str, note: str = "") -> str:
    return f'<div style="padding-top: 12px">{sec_head(name, note)}{body}</div>'


def parts(name: str, rows: list[str], note: str = "") -> list[str]:
    """줄마다 나뉠 수 있는 표(구역 이름은 첫 줄과 함께, 한 쪽에 들어가면 통째로 옮겨진다)."""
    return [part(name, rows[0], note), *rows[1:]]


def answer_blocks(it: dict, p: dict, stem: str) -> list[str]:
    """강사용 한 문항(변형문제 강의와 같은 꼴): 문제 → 풀이 → 선지 하나씩 → 선지의 단어 → 구조 대응 → 해석 → 수업 질문 → 자주 하는 실수."""
    x = it["lecture"]
    title = (f'<div style="display: flex; align-items: center; gap: 10px; margin-bottom: 8px"><b style="font-size: {FS_TITLE}px; color: {MAIN}">{it["no"]:02d}</b>'
             f'<b style="font-size: {FS_SEC}px">{esc(it["title_ko"])}</b>'
             f'<b style="margin-left: auto; font-size: {FS_SEC}px; color: {ACC_TEXT}">정답 {CIRCLED[it["answer"] - 1]}</b></div>')
    problem = f'<div style="border: 1px solid {LINE}; border-radius: {RADIUS}px; padding: 8px 14px">{ItemTypeset("영어").item(typeset_item(it, stem))}</div>'
    logic = logic_rows(x)
    logic = [*logic[:-1], logic[-1] + final_box(x)]          # 결론은 마지막 줄과 함께
    structure = docs.rows_table("1fr 1fr", [f'원본 {p["no"]}번', "새 글"], [[esc(a), esc(b)] for a, b in it["structure"]])
    ko = f'<div style="font-size: {FS_TEXT}px; line-height: 1.7; text-align: left">{esc(it["ko"])}</div>'
    words = [part("선지의 단어", word_line(x["words"]))] if x.get("words") else []
    return [title + problem, *parts("풀이", logic, f'묻는 것: {x["skill"]}'), *parts("선지 하나씩", choice_rows(it, x)), *words,
            *parts("구조 대응", structure, "새 글이 원본의 어느 자리를 따랐는지"), part("해석", ko),
            part("수업 질문", docs.pairs_table(x["ask"], "이렇게 묻는다", "기대하는 답", 300)),
            part("자주 하는 실수", docs.pairs_table(x["mistakes"], "학생의 실수", "바로잡아 주는 말", 230))]


def open_set(isomorph_file: str) -> tuple[dict, dict, dict]:
    """(동형 자료, 지문 자료의 meta, 원본 지문)."""
    v = open_first(isomorph_file)
    data = load(v["passage"])
    p = next((x for x in data["passages"] if x["no"] == v["no"]), None)
    if p is None:
        raise SystemExit(f'지문 자료에 {v["no"]}번이 없음')
    return v, data["meta"], p


def student_bodies(v: dict, stem: str) -> list[str]:
    """학생용 쪽에 놓는 문항 조각."""
    return [item_body(it, stem) for it in v["items"]]


def page_items(isomorph_file: str) -> list[list[int]]:
    """학생용 동형문제 문서에서 쪽마다 놓이는 문항 번호(make_files와 같은 조각, 같은 쪽 나누기)."""
    v, _, p = open_set(isomorph_file)
    heights = measure_flow(student_bodies(v, p["question"]["ask"]))
    return [[v["items"][k]["no"] for k in grp] for grp in page_groups(heights)]


def make_files(isomorph_file: str) -> tuple[dict[str, tuple[str, str]], dict, dict]:
    v, meta, p = open_set(isomorph_file)
    if bad := check(v, p):
        raise SystemExit("동형 자료: " + " / ".join(bad))
    stem = p["question"]["ask"]
    meta = {**meta, "copyright": ""}                             # 출처는 싣지 않는다(사용자 2026-11-26 "출처는 없애")
    files: dict[str, tuple[str, str]] = {}
    for k, body in enumerate(two_a_page(student_bodies(v, stem)), 1):
        files[f"I{k}.dc.html"] = (f"동형문제 {k}쪽", make_page(f"동형문제 {k}쪽", meta, p, k, name_fields(), body, NAME))
    right = f'<b style="color: {GRAY}; font-size: {FS_NOTE}px">강사용 · 동형문제 풀이 강의</b>'
    for k, body in enumerate(docs.pages_of([answer_blocks(it, p, stem) for it in v["items"]], gap=30), 1):
        files[f"J{k}.dc.html"] = (f"동형문제 강의 {k}쪽", make_page(f"동형문제 강의 {k}쪽", meta, p, k, right, body, NAME))
    return files, meta, p


def main(isomorph_file: str, root: str) -> None:
    files, meta, p = make_files(isomorph_file)
    rows, set_docs = [], []
    for side, letter in (("학생용", "I"), ("강사용", "J")):
        names = [f for f in files if f.startswith(letter)]
        rows.append(names)
        set_docs.append({"name": f"{side}/{DOC}", "set": 0, "files": names})
    name = f'{meta["exam"]} {p["no"]}번 동형 문제'
    write_canvas(files, rows, {"canvas_title": f"{name} (claude-tutor)", "canvas_note": f"{name}: 학생용 / 강사용"}, root, set_docs)
    print("만듦: " + ", ".join(files))


if __name__ == "__main__":
    main(*sys.argv[1:3])
