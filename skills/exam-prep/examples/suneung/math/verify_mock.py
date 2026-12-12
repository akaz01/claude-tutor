"""수학 실전 모의고사 1회(10문항) 검산: 풀이와 다른 길(수치, 정수 전수, 격자 훑기, 모의 시행)로 답을 구해 자료와 견주고 해설 식을 다시 계산한다.

사용법: python examples/suneung/math/verify_mock.py [수학 자료.json]   (주지 않으면 같은 폴더의 mock.json, 틀린 것이 있으면 끝내기 번호 1)
새 회를 만들 때는 이 파일을 본떠 문항마다 풀이와 다른 길로 답을 구하는 검산을 쓴다.
"""
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts" / "math"))
from verify_common import Report, check_final, check_lines, stated  # noqa: E402

CIRC = "①②③④⑤"
INTS = range(-60, 61)
GRID = [Fraction(k, 100) for k in range(-1500, 1501)]


def poly(*c):
    """상수항부터 차례로 적은 다항함수."""
    return lambda x: sum((k * x ** n for n, k in enumerate(c)), Fraction(0))


def pick(rep: Report, it: dict, value: float, tol: float = 1e-9) -> None:
    """구한 값과 같은 선지가 정확히 하나이고 그것이 적힌 정답인지."""
    hits = [k for k in range(5) if abs(float(stated({**it, "answer": k + 1})) - value) < tol]
    rep.check(f"{it['no']}번 정답(선지 하나)", hits == [CIRC.index(it["answer"])], f"구한 값 {value:.9g}, 맞는 선지 {hits}")


def item1(rep, it):
    value = math.log(18) / math.log(3) - math.log(2) / math.log(3) + math.log(81) / math.log(9)
    pick(rep, it, value)
    check_lines(rep, "1번", it["solution"], {}, least=5)


def item2(rep, it):
    h = 1e-6
    f = lambda x: (x ** 3 - 8) / (x ** 2 - 4)  # noqa: E731
    left, right = f(2 - h), f(2 + h)
    rep.check("2번 양쪽 극한이 같음", abs(left - right) < 1e-4, (left, right))
    pick(rep, it, round((left + right) / 2, 4), 1e-3)
    check_lines(rep, "2번", it["solution"], {}, least=4)


def bisect(g, lo, hi):
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if g(lo) * g(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def item3(rep, it):
    """세타를 잘게 훑어 sin+cos=7/5인 곳을 찾고(두 곳) 각각 tan+1/tan을 계산한다."""
    g = lambda t: math.sin(t) + math.cos(t) - 1.4  # noqa: E731
    n = 100000
    ts = [math.pi / 2 * k / n for k in range(1, n)]
    roots = [bisect(g, a, b) for a, b in zip(ts, ts[1:]) if g(a) * g(b) < 0]
    vals = [math.tan(t) + 1 / math.tan(t) for t in roots]
    rep.check("3번 세타가 둘이고 값이 같음", len(roots) == 2 and abs(vals[0] - vals[1]) < 1e-6, vals)
    pick(rep, it, vals[0], 1e-6)
    check_lines(rep, "3번", it["solution"], {}, least=3)


def item4(rep, it):
    """표준정규분포표 대신 오차 함수로 P(46<=X<=58)을 구하고(표는 넷째 자리 반올림), 표 값의 합과 견준다."""
    cdf = lambda x: 0.5 * (1 + math.erf((x - 50) / (4 * math.sqrt(2))))  # noqa: E731
    exact = cdf(58) - cdf(46)
    table = {1.0: 0.3413, 2.0: 0.4772}
    rep.check("4번 표 값이 오차 함수와 맞음", all(abs(0.5 * math.erf(z / math.sqrt(2)) - v) < 6e-5 for z, v in table.items()), table)
    rep.check("4번 표로 구한 값과 정확한 값의 차가 작음", abs(exact - (table[1.0] + table[2.0])) < 2e-4, exact)
    pick(rep, it, table[1.0] + table[2.0], 1e-9)
    check_lines(rep, "4번", it["solution"], {}, least=3)


def item5(rep, it):
    def extremes(a):
        f = poly(a, 12, -9, 2)
        ys = [f(x) for x in GRID]
        mx = [ys[k] for k in range(1, len(ys) - 1) if ys[k] > ys[k - 1] and ys[k] > ys[k + 1]]
        mn = [ys[k] for k in range(1, len(ys) - 1) if ys[k] < ys[k - 1] and ys[k] < ys[k + 1]]
        return mx, mn
    found = [a for a in INTS if extremes(a)[0] == [9]]
    rep.check("5번 a가 하나", found == [4], found)
    mx, mn = extremes(found[0])
    rep.check("5번 극대·극소가 하나씩", len(mx) == 1 and len(mn) == 1, (mx, mn))
    pick(rep, it, float(mn[0]))
    check_lines(rep, "5번", it["solution"], {"f": poly(4, 12, -9, 2), "f'": poly(12, -18, 6), "a": Fraction(4)}, least=6)


def area_between(a: int) -> float:
    step = Fraction(1, 200)
    xs = [Fraction(k) * step for k in range(-2000, 6001)]
    d = lambda x: (-x * x + a * x) - (x * x - 2 * x)  # noqa: E731
    roots = [x for x in xs if d(x) == 0]
    if len(roots) != 2:
        return -1.0
    lo, hi = roots
    total, x = Fraction(0), lo
    while x < hi:
        total += abs(d(x + step / 2)) * step
        x += step
    return float(total)


def item6(rep, it):
    found = [a for a in range(3, 40) if abs(area_between(a) - 72) < 1e-3]
    rep.check("6번 a가 하나", found == [10], found)
    pick(rep, it, found[0])
    check_lines(rep, "6번", it["solution"], {"a": Fraction(10), "L": Fraction(6)}, skip=["x^2-2x=-x^2+ax"], least=8)


def item7(rep, it):
    """주사위 여섯 눈과 꺼낼 수 있는 두 공의 짝을 모두 늘어놓고 센다(조건부확률을 비율로)."""
    from itertools import combinations
    bag_a = ["흰"] * 3 + ["검"] * 2
    bag_b = ["흰"] * 2 + ["검"] * 4
    same = same_a = Fraction(0)
    for face in range(1, 7):
        bag, from_a = (bag_a, True) if face % 3 == 0 else (bag_b, False)
        pairs = list(combinations(range(len(bag)), 2))
        for i, j in pairs:
            if bag[i] == bag[j]:
                w = Fraction(1, 6 * len(pairs))
                same += w
                same_a += w if from_a else 0
    p = same_a / same
    pick(rep, it, float(p))
    rep.check("7번 확률 값", p == Fraction(3, 10), p)
    check_lines(rep, "7번", it["solution"], {}, least=6)


def item8(rep, it):
    count = sum(1 for x in range(1, 13) for y in range(2, 13) for z in range(3, 13) if x + y + z == 12)
    rep.check("8번 정답", count == stated(it), f"순서쌍 {count}개")
    check_lines(rep, "8번", it["solution"], {}, least=2)


def cubic_disc(a, b, c, d):
    """ax^3+bx^2+cx+d의 판별식(정확한 분수 계산)."""
    return 18 * a * b * c * d - 4 * b ** 3 * d + b * b * c * c - 4 * a * c ** 3 - 27 * a * a * d * d


def item9(rep, it):
    """f(x)=x^3+px^2+qx+r에서 (가)로 q, r을 p로 나타낸 뒤 p를 촘촘히 훑어 (나)를 만족시키는 것을 찾는다.

    (가): f(1)=0, f'(1)=3+2p+q=0, 극소이려면 f''(1)=6+2p>0.
    (나): f(x)-f(3)=0의 서로 다른 실근이 2개 = 판별식 0이고 세 겹 근이 아님.
    """
    found = []
    for k in range(-2400, 2401):
        p = Fraction(k, 40)
        q, r = -3 - 2 * p, 2 + p
        if 6 + 2 * p <= 0:
            continue
        f3 = 27 + 9 * p + 3 * q + r
        d = r - f3
        triple = p * p == 3 * q
        if cubic_disc(1, p, q, d) == 0 and not triple:
            found.append(p)
    rep.check("9번 (가)(나)를 만족시키는 함수가 하나", found == [Fraction(3)], found)
    f = poly(5, -9, 3, 1)
    rep.check("9번 f(1)=0, 방정식 f(x)=f(3)의 근 -3, 3", f(1) == 0 and f(-3) == f(3) == 32, (f(1), f(-3), f(3)))
    rep.check("9번 정답", f(4) == stated(it), f"f(4)={f(4)}")
    check_lines(rep, "9번", it["solution"], {"f": f, "b": Fraction(-5), "u": Fraction(6)}, least=6)


def item10(rep, it):
    def a5(a1):
        a = a1
        for _ in range(4):
            a = a // 2 if a % 2 == 0 else a + 3
        return a
    found = [a for a in range(1, 5000) if a5(a) == 3]
    rep.check("10번 a_1의 값", found == [3, 12, 18, 21, 48], found)
    rep.check("10번 정답", sum(found) == stated(it), f"합 {sum(found)}")
    check_lines(rep, "10번", it["solution"], {}, least=10)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "mock.json").read_text(encoding="utf-8"))
    rep = Report()
    checks = {1: item1, 2: item2, 3: item3, 4: item4, 5: item5, 6: item6, 7: item7, 8: item8, 9: item9, 10: item10}
    for it in data["items"]:
        checks[it["no"]](rep, it)
        check_final(rep, f"{it['no']}번", it["solution"][-1], stated(it))
    its = data["items"]
    marks = [it["answer"] for it in its if it["choices"]]
    rep.check("5지선다 정답 번호가 같은 것 3개 이상 없음", len(marks) == 7 and max(marks.count(m) for m in set(marks)) <= 2, marks)
    rep.check("1~7번 선지 다섯, 8~10번 단답형", all(len(it["choices"]) == 5 for it in its[:7]) and all(not it["choices"] for it in its[7:]))
    rep.check("단답형 답이 1~999 자연수", all(1 <= stated(it) <= 999 and stated(it).denominator == 1 for it in its[7:]))
    rep.check("배점 2·2·3·3·3·3·3 / 3·4·4", [it["score"] for it in its] == [2, 2, 3, 3, 3, 3, 3, 3, 4, 4])   # 12-12 검토: 7번은 3점 수준
    rep.check("2점 문항에도 [2점] 표시", all("[2점]" in it["stem"][-1]["t"] for it in its if it["score"] == 2))
    answers = [it["answer"] for it in its[:7]]
    rep.check("5지선다 정답 번호가 ①~⑤에 모두 있고 한 번호가 둘을 넘지 않음", all(1 <= answers.count(c) <= 2 for c in "①②③④⑤"), answers)
    print(f"틀린 것 {rep.failed}개")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
