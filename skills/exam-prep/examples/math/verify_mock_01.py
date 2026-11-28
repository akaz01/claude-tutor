"""실전 예상 문제 1회 검산: 답을 풀이와 다른 길(대입 전수, 수치로 구한 근, 잘게 훑기)로 구해 자료와 견주고, 해설 식을 다시 계산한다.

사용법: python verify_mock_01.py
"""
import json
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts" / "math"))
from verify_common import Report, check_final, check_lines, evaluate, split_top, stated  # noqa: E402

GRID = [Fraction(k, 100) for k in range(-1000, 1001)]          # x를 0.01 간격으로 훑는다
INTS = range(-50, 51)                                          # 정수 미지수 후보
Num = Fraction | float


def poly(*c):
    """상수항부터 차례로 적은 다항함수."""
    return lambda x: sum((k * x ** n for n, k in enumerate(c)), Fraction(0))


def one_choice(rep: Report, it: dict, value: Num) -> None:
    hits = [k for k, c in enumerate(it["choices"]) if abs(Fraction(c.strip("$")) - value) < 1e-9]
    rep.check(f"{it['no']}번 정답(선지 하나)", len(hits) == 1 and abs(stated(it) - value) < 1e-9, f"구한 값 {value}, 맞는 선지 {hits}")


def item1(rep: Report, it: dict) -> None:
    """a를 정수로 훑어 몫과 나머지를 직접 나눠 본다(조립제법)."""
    def remainder(a):
        r = 0
        for c in (1, -2, a, 4):
            r = r * 1 + c
        return r
    found = [a for a in INTS if remainder(a) == 5]
    rep.check("1번 a가 하나", len(found) == 1, found)
    one_choice(rep, it, Fraction(found[0]))
    check_lines(rep, "1번", it["solution"], {"f": poly(4, 2, -2, 1), "a": Fraction(2)}, least=3)


def item2(rep: Report, it: dict) -> None:
    z = complex(2, 1) * complex(3, -1)
    rep.check("2번 정답", Fraction(int(z.real + z.imag)) == stated(it) and z.real.is_integer(), z)
    complex_lines(rep, "2번", [x for x in it["solution"] if "i" in x], {"i": 1j})
    check_lines(rep, "2번", [x for x in it["solution"] if "i" not in x], {"a": Fraction(7), "b": Fraction(1)}, least=3)


def complex_lines(rep: Report, name: str, texts: list[str], env: dict) -> None:
    """복소수 등식 'A=B=C'(check_lines는 크기 비교까지 함께 계산해 복소수를 못 받는다): 모든 변의 값이 같은지."""
    done, bad = 0, []
    for t in texts:
        for part in t.split("$")[1::2]:
            values = [evaluate(side, env) for _, side in split_top(part, {"="})]
            done += len(values) - 1
            bad += [part] if any(abs(v - values[0]) > 1e-9 for v in values) else []
    rep.check(f"{name} 복소수 식", done >= 2 and not bad, f"견준 식 {done}개 {bad}")


def bisect(g, lo: float, hi: float) -> float:
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if g(lo) * g(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def item3(rep: Report, it: dict) -> None:
    """두 근을 이분법으로 수치로 구해 바로 제곱해 더한다."""
    g = lambda x: x * x - 4 * x + 2  # noqa: E731
    p, q = bisect(g, 3.0, 4.0), bisect(g, 0.0, 1.0)
    rep.check("3번 근이 둘", abs(g(p)) < 1e-9 and abs(g(q)) < 1e-9 and abs(p - q) > 1, (p, q))
    one_choice(rep, it, p * p + q * q)
    check_lines(rep, "3번", it["solution"], {"p": p, "q": q}, least=4)


def item4(rep: Report, it: dict) -> None:
    """정수 k마다 두 그래프의 차를 잘게 훑어 음수인 곳이 있는지(서로 다른 두 점)를 본다."""
    meets = [k for k in INTS if min(x * x + 2 * x + k - 5 for x in GRID) < 0]
    rep.check("4번 정답", max(meets) == stated(it) and max(meets) + 1 not in meets, f"두 점에서 만나는 k의 최댓값 {max(meets)}")
    check_lines(rep, "4번", it["solution"], {"k": Fraction(5), "D": Fraction(4)}, skip=["x^2+3x+k=x+5"], least=3)


def item5(rep: Report, it: dict) -> None:
    """k를 0.5 간격으로 훑어 범위 안 최솟값이 -3인 k를 찾고 그때의 최댓값을 본다."""
    xs = [x for x in GRID if -1 <= x <= 4]
    ks = [Fraction(j, 2) for j in range(-40, 41)]
    found = [k for k in ks if min(poly(k, 4, -1)(x) for x in xs) == -3]
    best = {max(poly(k, 4, -1)(x) for x in xs) for k in found}
    rep.check("5번 k가 하나", found == [Fraction(2)], found)
    one_choice(rep, it, next(iter(best)))
    check_lines(rep, "5번", it["solution"], {"f": poly(2, 4, -1), "k": Fraction(2)}, least=4)


def item6(rep: Report, it: dict) -> None:
    """정수 a마다 부등식을 만족시키는 정수 x를 직접 센다."""
    count = lambda a: sum(1 for x in range(-200, 201) if x * x - (a + 2) * x + 2 * a <= 0)  # noqa: E731
    found = [a for a in INTS if count(a) == 6]
    rep.check("6번 정답", sum(found) == stated(it), f"a {found}")
    check_lines(rep, "6번", it["solution"], {"a": Fraction(7)}, least=3)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads((HERE / "mock_01.json").read_text(encoding="utf-8"))
    rep = Report()
    checks = {1: item1, 2: item2, 3: item3, 4: item4, 5: item5, 6: item6}
    for it in data["items"]:
        checks[it["no"]](rep, it)
        check_final(rep, f"{it['no']}번", it["solution"][-1], stated(it))
    marks = [it["answer"] for it in data["items"] if it["choices"]]
    rep.check("선택형 정답 번호가 겹치지 않음", len(marks) == len(set(marks)), marks)
    rep.check("배점 2·3·4점이 둘씩", sorted(it["score"] for it in data["items"]) == [2, 2, 3, 3, 4, 4])
    print(f"틀린 것 {rep.failed}개")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
