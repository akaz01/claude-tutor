"""변형 문항이 분석지의 출제 데이터와 맞는지 자동 점검.

사용법: python check_variants.py variants_23.json
점검: 두 문항(선택형 1 + 서술형 1) / D등급 문항 없음 / 출제 띠 문장을 하나 이상 겨냥 / 어법·어휘 밑줄이 분석지 문법·어휘에 있음 /
      정답 번호 고름 / 가장 긴 선지 정답 쏠림 / 지문 조각이 실제 문장과 맞음 / 두 문항이 서로 답을 보이지 않음
사용자 2026-11-26 "기본적으로 문제를 제작할 때는 형식별로 2개씩만": 지문마다 변형 2문항. 두 문항은 한 쪽에 놓인다.
(그전 8~9문항 때의 'A등급 유형마다 문항', '띠 문장 모두 겨냥'은 뺐다. 출제 설계표는 고른 두 줄만 둔다.)
"""
from __future__ import annotations

import sys
from pathlib import Path
from collections import Counter

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / d) for d in ("common", "english", "korean", "math")]

from type_basis import grade_of, judge
from variants import build, load_set, original_of, row_of, sentence

MAX_DIFF = 1            # 정답 번호 수의 최대 차이
MAX_LONGEST_RATIO = 1 / 3
SNIPPET = 30            # 답이 그대로 보이는지 견줄 때 쓰는 본문 앞부분 길이


PER_SET = 2                                       # 지문마다 변형 문항 수(선택형 1 + 서술형 1)


def check_types(v: dict, blueprint: dict, grades: dict[str, str]) -> list[tuple[bool, str]]:
    kinds = sorted("서술형" if it.get("kind") == "writing" else "선택형" for it in v["items"])
    made = {row_of(it, blueprint)["type"] for it in v["items"]}
    wrong = sorted(t for t in made if grades.get(t) == "D")
    return [(kinds == ["서술형", "선택형"], f"문항 {PER_SET}개: 선택형 1 + 서술형 1(지금 {', '.join(kinds) or '없음'})"),
            (not wrong, f"D등급 유형은 내지 않음{': ' + ', '.join(wrong) if wrong else ''}")]


def check_strips(v: dict, blueprint: dict, p: dict) -> list[tuple[bool, str]]:
    aimed = {n for it in v["items"] for n in row_of(it, blueprint)["anchors"]}
    tagged = [s["n"] for s in p["sentences"] if s["tags"]]
    hit = sorted(n for n in tagged if n in aimed)
    return [(bool(hit) or not tagged, f"출제 띠 문장을 하나 이상 겨냥(띠 {tagged}, 겨냥 {hit})")]


def check_marks(v: dict, p: dict) -> list[tuple[bool, str]]:
    """어법·어휘 밑줄이 분석지의 문법 번호·어휘에 있는 것인지."""
    bad: list[str] = []
    for it in v["items"]:
        for m in it.get("marks", []):
            s = next(x for x in p["sentences"] if x["n"] == m["n"])
            where = [s["grammar"][m["grammar"] - 1]] if "grammar" in m else s["vocab"] + [w for w, _ in p["vocab"]]
            if not any(m["point"] in x for x in where):
                bad.append(f'{it["no"]}번 문항 {m["mark"]}번 밑줄 "{m["point"]}"')
    return [(not bad, f"어법·어휘 밑줄은 분석지에 있는 것만{': ' + '; '.join(bad) if bad else ''}")]


def check_answers(v: dict) -> list[tuple[bool, str]]:
    answers = [it["answer"] for it in v["items"] if "answer" in it]
    counts = Counter(answers)
    outside = [a for a in answers if a not in range(1, 6)]
    spread = max(counts.get(k, 0) for k in range(1, 6)) - min(counts.get(k, 0) for k in range(1, 6))
    runs = any(len(set(answers[i:i + 4])) == 1 for i in range(len(answers) - 3))
    written = [it for it in v["items"] if it.get("choices") and not it["choices"][0].startswith(("①", "("))]
    longest = sum(len(it["choices"][it["answer"] - 1]) == max(map(len, it["choices"])) for it in written)
    ratio = longest / max(1, len(written))
    if outside:
        return [(False, f"정답 번호가 1~5 밖: {outside}")]
    return [(spread <= MAX_DIFF, f"정답 번호 고름(①~⑤ {[counts.get(k, 0) for k in range(1, 6)]})"),
            (not runs, "같은 정답 번호 4연속 없음"),
            (ratio <= MAX_LONGEST_RATIO, f"가장 긴 선지가 정답인 문항 {longest}/{len(written)}")]


def check_sub_sentences(v: dict, p: dict) -> list[tuple[bool, str]]:
    """서술형 물음이 지문 문장을 불러올 때(passage_n) 뗄 앞부분(trim)과 별표 자리(star)가 그 문장에 있는지.
    문장을 rewrite로 바꿔 쓰면 원문에 맞춰 적은 trim·star가 조용히 빗나간다(12-12 코드 리뷰)."""
    out = []
    for item in v.get("items", []):
        for s in item.get("subs", []):
            if "passage_n" not in s:
                continue
            text = sentence(p, s["passage_n"])
            where = f'[{item["no"]}] {s.get("label", "")}'.strip()
            if s.get("trim"):
                out.append((text.startswith(s["trim"]), f'{where} 뗄 앞부분 "{s["trim"]}"이 {s["passage_n"]}번 문장 첫머리에 있음'))
            if s.get("star"):
                out.append((s["star"][0] in text, f'{where} 별표 자리 "{s["star"][0]}"가 {s["passage_n"]}번 문장에 있음'))
    return out


def check_build(v: dict, p: dict) -> list[tuple[bool, str]]:
    errors: list[str] = []
    for it in v["items"]:
        try:
            build(it, p, v)
        except (ValueError, StopIteration) as e:
            errors.append(f'{it["no"]}번: {e}')
    return [(not errors, f"지문 조각이 분석 자료 문장과 맞음{': ' + '; '.join(errors) if errors else ''}")]


def leak_pairs(v: dict, p: dict) -> list[tuple[int, int]]:
    """(a, b): b 문항의 지문에 a 문항에서 고친 문장의 원래 본문이 그대로 보이는 쌍."""
    built = {it["no"]: build(it, p, v) for it in v["items"] if "build" in it}
    texts = {no: " ".join([*b.get("passage", []), b.get("given", "")]) for no, b in built.items()}
    pairs: list[tuple[int, int]] = []
    for a in v["items"]:
        edits = [e for e in a.get("build", {}).get("edit", []) if "*" not in e["put"]]
        shown = [sentence(p, n)[:SNIPPET] for n in {e["n"] for e in edits}]
        pairs += [(a["no"], no) for no, text in texts.items()
                  if no != a["no"] and any(x in text for x in shown)]
    return pairs


def run(variants_file: str) -> list[tuple[bool, str]]:
    v, blueprint, data = load_set(variants_file)
    p = data["passages"][0]
    grades = {r["type"]: grade_of(r) for r in judge(original_of(p))}
    pairs = leak_pairs(v, p)
    return [*check_build(v, p), *check_sub_sentences(v, p), *check_types(v, blueprint, grades), *check_strips(v, blueprint, p), *check_marks(v, p),
            *check_answers(v), (not pairs, f"두 문항이 서로 답을 보이지 않음(한 쪽에 놓임){': ' + str(pairs) if pairs else ''}")]


def main(file: str) -> int:
    """결과를 적고 실패한 수를 돌려준다."""
    found = run(file)
    for ok, msg in found:
        print("통과" if ok else "실패", "·", msg)
    return sum(not ok for ok, _ in found)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if main(sys.argv[1]) else 0)
