"""본보기 검산: 답을 풀이와 다른 길(잘게 훑기)로 구해 자료와 견준다. 문항마다 이런 파일을 하나 만든다.

사용법: python verify_item.py
"""
import json
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts" / "math"))
from verify_common import Report, check_clues, check_conditions, check_final, check_labels, check_lines, check_score, solution_lines, stated  # noqa: E402

GRID = [Fraction(k, 100) for k in range(-1000, 1001)]


def poly(*c):
    """상수항부터 차례로 적은 다항함수."""
    return lambda x: sum((k * x ** n for n, k in enumerate(c)), Fraction(0))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    item = json.loads((HERE / "item.json").read_text(encoding="utf-8"))["items"][0]
    rep = Report()
    f = poly(7, -4, 1)
    rep.check("원본 정답", min(map(f, GRID)) == stated(item))
    check_lines(rep, "원본", solution_lines(item), {"f": f}, skip=["x=2"], least=4)
    check_final(rep, "원본", item["steps"][-1][1][-1], stated(item))
    check_labels(rep, "해설", item["annot"])
    funcs = {1: (poly(5, -2, 1), {}), 2: (poly(9, 6, 1), {"k": Fraction(6)}), 3: (poly(9, -8, 2), {}), 4: (poly(8, -4, 1), {"c": Fraction(8)})}
    for v in item["variants"]:
        g, more = funcs[v["no"]]
        best = max(g(x) for x in GRID if 0 <= x <= 5) if v["no"] == 4 else min(map(g, GRID))
        want = {2: 0, 4: 13}.get(v["no"], stated(v))
        rep.check(f"변형 {v['no']}번 정답", best == want, best)
        check_lines(rep, f"변형 {v['no']}번", v["solution"], {"f": g, **more})
        check_final(rep, f"변형 {v['no']}번", v["solution"][-1], stated(v))
    check_score(rep, item["writing"])
    check_conditions(rep, item)
    check_clues(rep, item)
    print(f"틀린 것 {rep.failed}개")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
