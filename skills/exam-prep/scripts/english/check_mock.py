"""예상 문제지가 출제 규칙과 맞는지 자동 점검.

사용법: python check_mock.py mock_01.json
점검: 등급 비율 / 지문 하나당 한 문항 / 원래 유형 안 씀 / D등급 없음 / 같은 유형 되풀이 / 정답 번호 고름 / 선지 길이 /
      지문 조각이 분석 자료와 맞음
"""
from __future__ import annotations

import sys
from pathlib import Path
from collections import Counter

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / d) for d in ("common", "english", "korean", "math")]

from type_basis import ORIGINAL, grade_of, judge
from variants import build, load, open_first

MAX_ANSWER_DIFF = 1
MAX_SAME_TYPE = 2
MAX_LONGEST_RATIO = 1 / 3


def load_items(mock_file: str) -> tuple[dict, list[dict]]:
    mock = open_first(mock_file)
    out = []
    for it in mock["items"]:
        p = load(it["passage"])["passages"][0]
        rows = {r["type"]: grade_of(r) for r in judge(p)}
        out.append({**it, "p": p, "grade": rows.get(it["type"], "D")})
    return mock, out


def check_grades(mock: dict, items: list[dict]) -> list[tuple[bool, str]]:
    counts = Counter(it["grade"] for it in items)
    want = {g: round(len(items) * mock["ratio"][g] / 100) for g in "ABC"}
    ok = all(counts.get(g, 0) == n for g, n in want.items())
    return [(ok, f"등급 비율 A {counts.get('A', 0)} · B {counts.get('B', 0)} · C {counts.get('C', 0)}"
                 f"(목표 {want['A']}·{want['B']}·{want['C']})"),
            (not counts.get("D"), "D등급 문항 없음")]


def check_passages(items: list[dict]) -> list[tuple[bool, str]]:
    files = [it["passage"] for it in items]
    same = [it["no"] for it in items if ORIGINAL.get(it["p"]["type"]) == it["type"]]
    return [(len(files) == len(set(files)), f"지문 하나당 한 문항(지문 {len(set(files))}개)"),
            (not same, f"원래 나온 유형을 쓰지 않음{': ' + str(same) if same else ''}")]


def check_variety(items: list[dict]) -> list[tuple[bool, str]]:
    counts = Counter(it["type"] for it in items)
    over = {t: n for t, n in counts.items() if n > MAX_SAME_TYPE}
    return [(not over, f"같은 유형은 {MAX_SAME_TYPE}문항까지{': ' + str(over) if over else ''}")]


def check_answers(items: list[dict]) -> list[tuple[bool, str]]:
    answers = [it["answer"] for it in items if "answer" in it]
    counts = Counter(answers)
    outside = [a for a in answers if a not in range(1, 6)]
    spread = max(counts.get(k, 0) for k in range(1, 6)) - min(counts.get(k, 0) for k in range(1, 6))
    runs = any(len(set(answers[i:i + 4])) == 1 for i in range(len(answers) - 3))
    written = [it for it in items if it.get("choices") and not it["choices"][0].startswith(("①", "("))]
    longest = sum(len(it["choices"][it["answer"] - 1]) == max(map(len, it["choices"])) for it in written)
    if outside:
        return [(False, f"정답 번호가 1~5 밖: {outside}")]
    return [(spread <= MAX_ANSWER_DIFF, f"정답 번호 고름(①~⑤ {[counts.get(k, 0) for k in range(1, 6)]})"),
            (not runs, "같은 정답 번호 4연속 없음"),
            (longest / max(1, len(written)) <= MAX_LONGEST_RATIO, f"가장 긴 선지가 정답인 문항 {longest}/{len(written)}")]


def check_build(items: list[dict]) -> list[tuple[bool, str]]:
    errors: list[str] = []
    for it in items:
        try:
            build(it, it["p"], it)
        except (ValueError, StopIteration) as e:
            errors.append(f'{it["no"]}번: {e}')
    return [(not errors, f"지문 조각이 분석 자료 문장과 맞음{': ' + '; '.join(errors) if errors else ''}")]


def run(mock_file: str) -> list[tuple[bool, str]]:
    mock, items = load_items(mock_file)
    return [*check_grades(mock, items), *check_passages(items), *check_variety(items), *check_build(items), *check_answers(items)]


def main(file: str) -> int:
    """결과를 적고 실패한 수를 돌려준다."""
    found = run(file)
    for ok, msg in found:
        print("통과" if ok else "실패", "·", msg)
    return sum(not ok for ok, _ in found)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if main(sys.argv[1]) else 0)
