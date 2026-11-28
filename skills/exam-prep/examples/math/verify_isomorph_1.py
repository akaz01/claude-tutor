"""동형 문제(1번 동형) 검산: 답을 풀이와 다른 길(잘게 훑기, 미지수 전수)로 구해 자료와 견주고, 해설 식을 다시 계산한다.

사용법: python verify_isomorph_1.py
"""
import json
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts" / "math"))
from verify_common import Report, check_final, check_lines, stated  # noqa: E402

GRID = [Fraction(k, 100) for k in range(-1000, 1001)]          # x를 0.01 간격으로 훑는다
COARSE = [Fraction(k, 10) for k in range(-100, 101)]           # 미지수를 훑을 때의 x(0.1 간격)
PARAMS = [Fraction(k, 10) for k in range(-200, 201)]           # 미지수 후보(0.1 간격)


def poly(*c):
    """상수항부터 차례로 적은 다항함수."""
    return lambda x: sum((k * x ** n for n, k in enumerate(c)), Fraction(0))


def one_choice(rep: Report, it: dict, value: Fraction) -> None:
    """선지 가운데 훑어 구한 값과 같은 것이 꼭 하나이고 그것이 정답인지."""
    hits = [k for k, c in enumerate(it["choices"]) if Fraction(c.strip("$")) == value]
    rep.check(f"{it['no']}번 정답(선지 하나)", len(hits) == 1 and stated(it) == value, f"훑은 값 {value}, 맞는 선지 {hits}")


def item1(rep: Report, it: dict) -> None:
    f = poly(11, 6, 1)
    one_choice(rep, it, min(map(f, GRID)))
    check_lines(rep, "1번", it["solution"], {"f": f}, least=3)


def item2(rep: Report, it: dict) -> None:
    ks = [k for k in PARAMS + [Fraction(14)] if min(poly(k, -6, 1)(x) for x in COARSE) == 5]
    answers = {poly(k, -6, 1)(1) for k in ks}
    rep.check("2번 정답(하나)", answers == {stated(it)}, f"k {sorted(set(ks))}, f(1) {sorted(answers)}")
    check_lines(rep, "2번", it["solution"], {"f": poly(14, -6, 1), "k": Fraction(14)}, least=3)


def item3(rep: Report, it: dict) -> None:
    f = poly(7, 6, 3)
    one_choice(rep, it, min(map(f, GRID)))
    check_lines(rep, "3번", it["solution"], {"f": f}, least=3)


def item4(rep: Report, it: dict) -> None:
    found = [a for a in PARAMS if min(poly(2 * a + 3, -2 * a, 1)(x) for x in COARSE) == 0]
    positive = [a for a in found if a > 0]
    rep.check("4번 정답(양수 하나)", positive == [stated(it)], f"최솟값이 0인 a {found}")
    check_lines(rep, "4번", it["solution"], {"f": poly(9, -6, 1), "a": Fraction(3)}, least=3)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads((HERE / "isomorph_1.json").read_text(encoding="utf-8"))
    rep = Report()
    checks = {1: item1, 2: item2, 3: item3, 4: item4}
    for it in data["items"]:
        checks[it["no"]](rep, it)
        check_final(rep, f"{it['no']}번", it["solution"][-1], stated(it))
    marks = [it["answer"] for it in data["items"] if it["choices"]]
    rep.check("선택형 정답 번호가 겹치지 않음", len(marks) == len(set(marks)), marks)
    print(f"틀린 것 {rep.failed}개")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
