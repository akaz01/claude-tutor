"""국어 분석 자료 검사: 원문·선지 글자 대조, 표시 번호, 정답과 판정, 칸 수, 글자 수.

사용법: python check_korean.py <지문 자료.json> [보충 자료.json]
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

from extra import check_extra

EXAM, KEY = "국어_문제지.txt", "국어_정답표.txt"          # meta의 exam_dir 폴더에 두는 시험지 글과 정답표 글
MARK = re.compile(r"\{(\d):([^{}]*)\}")
PAGE_NOISE = re.compile(r"이 문제지에 관한 저작권은 한국교육과정평가원에 있습니다\.|=====쪽=====|홀수형|짝수형|\(화법과 작문\)|\(언어와 매체\)|^\s*\d{1,2}\s*$", re.M)
NOTE_MAX = 24                                   # 풀이 한 줄 글자 수(넘으면 두 줄)
TAGS = {"뜻", "표현", "낱말", "이음", "구실", "전략", "개념", "관계", "조건", "예", "정서", "인물", "서술", "배경", "문법"}


def letters(s: str) -> str:
    return re.sub(r"\s", "", s).replace("～", "~")


def source_text(exam_dir: Path) -> str:
    raw = (exam_dir / EXAM).read_text(encoding="utf-8")
    return letters(PAGE_NOISE.sub("", raw))


GAP = 90                                        # 이어지는 문장 사이에 끼어도 되는 글자 수(쪽 글, 묶음 표시, 작품 이름)
CIRCLED = "①②③④⑤"
NEGATIVE = re.compile(r"(않은|않는|없는|아닌|못한|거리가 먼)\s*것")
ANSWER_ROW = re.compile(r"(\d{1,2})\s+([①-⑤])\s+(\d)")


def bare(s: str) -> str:
    """표시({1:구절}, ¶)를 뺀 글자."""
    return letters(MARK.sub(r"\2", s.removeprefix("¶")))


def answer_key(exam_dir: Path) -> dict[int, list[tuple[int, int]]]:
    """정답표: 번호 → [(정답, 배점)]. 35~45번은 화법과 작문, 언어와 매체 차례로 둘."""
    raw = (exam_dir / KEY).read_text(encoding="utf-8")
    key: dict[int, list[tuple[int, int]]] = {}
    for no, mark, score in ANSWER_ROW.findall(raw):
        key[int(no)] = [*key.get(int(no), []), (CIRCLED.index(mark) + 1, int(score))]
    return key


def check_order(p: dict, src: str, bad: list[str]) -> None:
    """문장이 시험지 차례대로 빠짐없이 이어지는지."""
    at: int | None = None
    for k, para in enumerate(p["paragraphs"], 1):
        where = f"{p['no']} {para.get('name', k)}"
        for s in para["sentences"]:
            body = bare(s)
            found = src.find(body, at or 0)
            if found < 0:
                bad.append(f"{where}: {'차례가 다름' if body in src else '원문과 다름'} → {body[:40]}")
                continue
            if at is not None and found - at > GAP:
                bad.append(f"{where}: 앞 문장과 사이에 {found - at}글자가 빠짐 → {src[at:at + 30]}")
            at = found + len(body)


def check_signs(p: dict, bad: list[str]) -> None:
    """밑줄·네모로 적은 말이 지문에 있는지."""
    text = "".join(bare(s) for para in p["paragraphs"] for s in para["sentences"])
    for kind in ("underlines", "boxes"):
        bad += [f"{p['no']} {kind}: 지문에 없는 말 → {u[:30]}" for u in p.get(kind, []) if letters(u) not in text]


ODD = re.compile(r"[\u1100-\u11ff\ua960-\ua97f\ud7b0-\ud7ff\ue000-\uf8ff\u200b〮〯]+")          # 옛한글과 시험지 글꼴 전용 글자(글자 코드가 달라 견줄 수 없음)
BOGI_TAIL = 60                                  # <보기> 끝과 선지 ① 사이에 있어도 되는 글자 수(낱말 풀이)
MIN_NODE = 5                                    # <보기>의 글 마디를 견줄 최소 글자 수


def shared(text: str) -> list[str]:
    """시험지와 견줄 수 있는 글 조각(옛한글 자리에서 끊는다)."""
    return [x for x in ODD.split(letters(text).replace("○", "◦")) if x]


def check_shown(q: dict, src: str, start: int, bad: list[str]) -> None:
    """선지 대신 싣는 글(view)과 <보기>(bogi_html)도 시험지 글자인지. bogi_image: 시험지에 그림으로 실려 글로 견줄 수 없는 <보기>."""
    for i, c in enumerate(q["choices"], 1):
        if "view" in c and "".join(shared(c["view"])) != "".join(shared(c["text"])):
            bad.append(f"{q['no']}번 {i}: 싣는 선지(view)가 선지와 다름 → {c['view'][:30]}")
    area = src[start:].replace("○", "◦")
    for node in () if q.get("bogi_image") else re.split(r"<[^>]+>", q.get("bogi_html") or ""):
        bad += [f"{q['no']}번: <보기>(bogi_html)가 시험지와 다름 → {x[:30]}" for x in shared(html.unescape(node)) if len(x) >= MIN_NODE and x not in area]
    body = letters(q.get("bogi") or "")
    if body and body in area:
        rest = area[area.index(body) + len(body):]
        if not -1 < rest.find("①") <= BOGI_TAIL:
            bad.append(f"{q['no']}번: <보기>가 끝까지 실리지 않음 → …{q['bogi'][-20:]}")


def check_question_text(q: dict, src: str, bad: list[str]) -> None:
    """발문, <보기>, 선지가 시험지 글자와 차례 그대로인지(문제지에 싣는 문항만)."""
    if not q.get("show", True):
        return
    start = src.find(f"{q['no']}.{letters(q['ask'])}")
    if start < 0:
        bad.append(f"{q['no']}번: 발문이 시험지와 다름 → {q['ask'][:30]}")
        return
    check_shown(q, src, start, bad)
    if q.get("bogi") and letters(q["bogi"]) not in src[start:]:
        bad.append(f"{q['no']}번: <보기>가 시험지와 다름 → {q['bogi'][:30]}")
    at = start
    in_table = not any(CIRCLED[i] + letters(c["text"]) in src[start:] for i, c in enumerate(q["choices"]))   # 표로 된 선지는 번호가 떨어져 있음
    for i, c in enumerate(q["choices"], 1):
        found = src.find(("" if in_table else CIRCLED[i - 1]) + letters(c["text"]), at)
        if found < 0:
            bad.append(f"{q['no']}번 {i}: 선지가 시험지와 다르거나 차례가 다름 → {c['text'][:30]}")
            continue
        at = found + len(letters(c["text"]))


def check_answer(p: dict, q: dict, key: dict[int, list[tuple[int, int]]], bad: list[str]) -> None:
    rows = key.get(int(q["no"]), [])
    if not rows:
        bad.append(f"{q['no']}번: 정답표에 없음")
        return
    answer, score = rows[1] if "언어와 매체" in p.get("part", "") and len(rows) > 1 else rows[0]
    if (q["answer"], q["score"]) != (answer, score):
        bad.append(f"{q['no']}번: 정답·배점 ({q['answer']}, {q['score']})이 정답표 ({answer}, {score})와 다름")


def check_paragraphs(p: dict, src: str, bad: list[str]) -> None:
    check_order(p, src, bad)
    check_signs(p, bad)
    for k, para in enumerate(p["paragraphs"], 1):
        where = f'{p["no"]} {para.get("name", k)}'
        marks = [m.group(1) for s in para["sentences"] for m in MARK.finditer(s)]
        if marks != [str(n["n"]) for n in para["notes"]] or marks != [str(i + 1) for i in range(len(marks))]:
            bad.append(f"{where}: 표시 번호 {marks}와 풀이 번호 {[n['n'] for n in para['notes']]}가 안 맞음")
        if not 2 <= len(para["notes"]) <= 9:
            bad.append(f"{where}: 풀이는 2~9개 (지금 {len(para['notes'])})")
        for n in para["notes"]:
            for tag, text in n["lines"]:
                if tag not in TAGS:
                    bad.append(f"{where} {n['n']}번: 모르는 이름표 '{tag}'")
                if len(text) > NOTE_MAX * 2:
                    bad.append(f"{where} {n['n']}번: 풀이가 김({len(text)}자) → {text[:30]}")
        if para.get("modern") and len(para["modern"]) != len(para["sentences"]):
            bad.append(f"{where}: 현대어 풀이 줄 수가 원문 행 수와 다름")
        if not para.get("right") or len(para.get("trap", [])) != 2 or not para.get("gist"):
            bad.append(f"{where}: gist·right·trap[말, 바꾼 곳] 필요")


def check_numbers(passages: list[dict], bad: list[str]) -> None:
    """지문 번호(14~17)와 문항 번호. 한 묶음(22~26)을 여러 지문 자료가 나눠 맡기도 한다."""
    for no in dict.fromkeys(str(p["no"]) for p in passages):
        span = re.fullmatch(r"(\d+)(?:[~～∼-](\d+))?", no)
        have = sorted(int(q["no"]) for p in passages if str(p["no"]) == no for q in p["questions"])
        if span and have != list(range(int(span[1]), int(span[2] or span[1]) + 1)):
            bad.append(f"{no}: 문항 번호 {have}")


def check_lead(p: dict, src: str, bad: list[str]) -> None:
    bad += [f"{p['no']}: 안내 글이 시험지와 다름 → {x[:30]}" for x in p.get("lead", []) if letters(x) not in src]


def item_problems(q: dict) -> list[str]:
    """문항 하나의 꼴: 선지 다섯, 정답 1~5, 선지 ○× 판정과 정답이 맞는지, 근거·풀이·함정 이름.
    원래 시험 문항과 새로 낸 변형·동형·예상 문항이 함께 쓴다(11-28 리뷰: 새 문항은 이 점검이 없었음)."""
    bad = [f'{q["no"]}번: 선지 {len(q["choices"])}개'] if len(q["choices"]) != 5 else []
    if q["answer"] not in range(1, len(CIRCLED) + 1):
        return [*bad, f'{q["no"]}번: 정답 번호는 1~5 ({q["answer"]})']
    negative = bool(NEGATIVE.search(q["ask"]))
    for i, c in enumerate(q["choices"], 1):
        if "ok" not in c:
            bad.append(f'{q["no"]}번 {i}: 선지 판정(ok)이 없음')
            continue
        if c["ok"] != ((i == q["answer"]) != negative):
            bad.append(f'{q["no"]}번 {i}: 판정과 정답이 어긋남')
        if not c.get("where") or not c.get("why"):
            bad.append(f'{q["no"]}번 {i}: 근거 자리·풀이 필요')
        if not c["ok"] and not c.get("trap"):
            bad.append(f'{q["no"]}번 {i}: 틀린 선지에는 함정 이름(trap) 필요')
        if len(c.get("brief", c["text"])) > 66:
            bad.append(f'{q["no"]}번 {i}: 긴 선지는 brief(요지)를 적기')
    return bad


def check_questions(p: dict, src: str, key: dict[int, list[tuple[int, int]]], bad: list[str]) -> None:
    check_lead(p, src, bad)
    for q in p["questions"]:
        check_question_text(q, src, bad)
        check_answer(p, q, key, bad)
        bad += item_problems(q)


def check_rest(p: dict, bad: list[str]) -> None:
    o = p["overview"]
    if len(o["flow"]) not in (3, 4) or any(len(f) != 3 for f in o["flow"]):
        bad.append("overview.flow: [단계, 범위, 내용] 3~4개")
    figures = (o["pair"] if isinstance(o["pair"], list) else [o["pair"]]) + p["depth"] + [q["aid"] for q in p["questions"] if q.get("aid")]
    for t in figures:
        if t.get("kind"):
            continue
        n = len(t["head"])
        if any(len(r) != n for r in t["rows"]) or len(t["cols"].split()) != n - 1:
            bad.append(f"표 '{t.get('title', t['head'])}': head {n}칸, cols는 첫 칸을 뺀 {n - 1}칸, 행마다 {n}칸")
        for r in t["rows"]:
            if len(r[0]) > 6:
                bad.append(f"표 '{t.get('title', t['head'])}': 첫 칸은 6자 이하 → {r[0]}")
    if [g[0] for g in p["grades"]] != ["A", "B", "C", "D"]:
        bad.append("grades: A·B·C·D 네 줄")


def check(path: str, extra_path: str = "") -> list[str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    extra = json.loads(Path(extra_path).read_text(encoding="utf-8")) if extra_path else {}
    exam_dir = Path(path).resolve().parent / data["meta"].get("exam_dir", ".")          # 자료 파일이 있는 폴더에서의 길
    src, key = source_text(exam_dir), answer_key(exam_dir)
    bad: list[str] = []
    check_numbers(data["passages"], bad)
    for p in data["passages"]:
        check_paragraphs(p, src, bad)
        check_questions(p, src, key, bad)
        check_rest(p, bad)
        if p["id"] in extra:
            bad += [f"{p['id']} 보충 자료: {e}" for e in check_extra(p, extra[p["id"]])]
    return bad + [f"원자료에 없는 지문의 보충 자료: {k}" for k in extra if k not in {p["id"] for p in data["passages"]}]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    found = check(*sys.argv[1:3])
    print("\n".join(f"고칠 것 · {x}" for x in found) or "통과")
    sys.exit(1 if found else 0)
