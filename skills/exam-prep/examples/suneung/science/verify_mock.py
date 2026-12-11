"""통합과학 실전 모의고사 1회 검산: 문항마다 자료(it["facts"]와 문항의 표)에서 ㄱ·ㄴ·ㄷ(또는 학생 A~C)의 참거짓을 따로 계산해
정답 선지, 해설의 (옳음)/(옳지 않음) 표시, 오답 풀이의 선지 번호와 견준다.

모형은 JSON의 facts(그림을 그린 바로 그 값)와 학생이 보는 표만 읽는다. 그림 숫자를 다시 적지 않는다.
1번(선 위치)·9번(이온 도형 수)은 fig SVG를 직접 읽어 facts와 같은지도 따로 본다.
개념으로만 정해지는 판정은 CONCEPT에 모아 두고 출력에 "개념 판정(계산 아님)"으로 드러낸다.

사용법: python examples/suneung/science/verify_mock.py [자료.json]   (주지 않으면 같은 폴더의 mock.json, 틀린 것이 있으면 끝내기 번호 1)
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

CIRCLED = "①②③④⑤"
MARK = re.compile(r"\((옳음|옳지 않음)\)\s*$")

# 계산으로 정할 수 없고 개념(교과 지식)으로 정하는 판정: {문항: {표시: (참거짓, 까닭)}}
CONCEPT = {
    8: {"B": (False, "항생제는 변이를 일으키지 않고 이미 있던 내성 세균을 선택할 뿐이다(자연 선택)")},
}


def num(x: object) -> Fraction:
    return Fraction(str(x))


def figs_of(obj: object) -> list[str]:
    """문항 안(중첩 포함)의 모든 fig SVG 문자열."""
    if isinstance(obj, dict):
        return [v for k, x in obj.items() for v in ([x] if k == "fig" else figs_of(x))]
    if isinstance(obj, list):
        return [v for x in obj for v in figs_of(x)]
    return []


def grid_of(it: dict) -> list:
    """학생이 보는 표(문항 본문 또는 <보기> 상자 안)."""
    for x in it["stem"]:
        for y in [x, *x.get("box", [])]:
            if "grid" in y:
                return y["grid"]["rows"]
    raise ValueError(f"{it['no']}번에 표가 없음")


# ---------------------------------------------------------------- 문항별 모형(facts와 표에서만 읽는다)

def item1(it: dict) -> list[bool]:
    """스펙트럼: 원소는 방출하는 빛과 같은 파장의 빛을 흡수한다."""
    f = it["facts"]
    hydrogen, helium, star = set(f["H"]), set(f["He"]), set(f["S"])
    return [hydrogen <= star, bool(helium & star), bool(star - hydrogen - helium)]


def item2(it: dict) -> list[bool]:
    """전자 배치: 같은 족은 원자가 전자 수가 같고, 양이온과 음이온은 전하의 합이 0이 되게 결합한다."""
    shells = it["facts"]["atoms"]
    valence = {k: v[-1] for k, v in shells.items()}
    charge = {k: (v if v <= 3 else v - 8) for k, v in valence.items()}     # 잃거나 얻는 전자로 생기는 이온의 전하
    ratio = Fraction(-charge["D"], charge["C"])                             # C 이온 수 : D 이온 수
    return [valence["A"] == valence["C"], valence["D"] > valence["B"], charge["C"] > 0 > charge["D"] and ratio == 1]


def item3(it: dict) -> list[bool]:
    """전기 전도성 표에서 물질을 정한다: 이온 결합(고체 ×, 액체 ○), 금속(둘 다 ○), 공유 결합(둘 다 ×)."""
    kind = {"×○": "염화 나트륨", "○○": "구리", "××": "물"}
    who = {row[0]: kind[row[1] + row[2]] for row in grid_of(it)[1:]}
    brittle = {"염화 나트륨": True, "구리": False, "물": False}
    conducts = who["X"] == "염화 나트륨" and who["Y"] == "물"               # 물에 이온 결합 물질을 녹이면 이온이 움직임
    return [who["X"] == "염화 나트륨", brittle[who["Z"]], not conducts]


def item4(it: dict) -> list[bool]:
    """힘-시간 그래프 아래 넓이(꼭짓점을 이은 꺾은선) = 충격량 = 운동량 변화량(공은 정지)."""
    f = it["facts"]
    mass = num(f["mass_kg"])

    def impulse(pts: list) -> Fraction:
        p = [(num(t), num(v)) for t, v in pts]
        return sum((t2 - t1) * (v1 + v2) / 2 for (t1, v1), (t2, v2) in zip(p, p[1:]))

    a, b = impulse(f["A"]), impulse(f["B"])
    mean_a = a / (num(f["A"][-1][0]) - num(f["A"][0][0]))                   # 평균 힘 = 충격량 ÷ 충돌 시간
    return [a / mass == 2, a == b, mean_a == 20]


def item5(it: dict) -> list[bool]:
    """물의 양이 일정: 육지(강수 = 증발산 + A), 해양 상공 대기(증발 = 강수 + B)."""
    f = it["facts"]
    a, b = f["land_rain"] - f["land_evap"], f["sea_evap"] - f["sea_rain"]
    return [a == 50, f["land_rain"] > f["land_evap"], a == b]


def item6(it: dict) -> list[bool]:
    """에너지 그림: 곡선마다 (반응물 - 꼭대기) 높이가 활성화 에너지이고 그림 이름표(E1 등)가 붙어 있다."""
    f = it["facts"]
    top, bottom = f["reactant_y"], f["product_y"]
    ea = {name: top - c["peak_y"] for name, c in f["curves"].items()}      # 곡선별 활성화 에너지 크기
    height = {c["ea"]: ea[name] for name, c in f["curves"].items()}         # 이름표 -> 크기
    height[f["released"]] = bottom - top
    with_enzyme = min(ea, key=ea.get)                                       # 효소는 활성화 에너지를 낮춘다
    claim_n = height["E2"] - height["E1"]                                   # ㄴ이 말하는 "E2 - E1"의 크기
    return [with_enzyme == "(가)", claim_n == ea[with_enzyme], bottom > top]   # 생성물이 아래 = 에너지 방출


def item7(it: dict) -> list[bool]:
    """지층: 화석으로 시대를 정하고, 관입·부정합 관계에서 E의 형성 시기(앞뒤)를 계산한다."""
    f = it["facts"]
    layers = {L["name"]: L for L in f["layers"]}
    age = {n: r for r, n in enumerate(sorted(layers, key=lambda n: -layers[n]["y"][1]))}   # 아래(y 큼)일수록 먼저 쌓임
    era = {n: f["eras"].index(f["fossil_era"][L["fossil"]]) for n, L in layers.items()}
    intr = f["intrusion"]
    lower = max(age[n] for n in intr["cuts"])                               # E는 뚫린 지층이 쌓인 뒤에 생김
    upper = age[f["unconformity"][0]] if intr["cut_off_by"] == "unconformity" else len(age)   # 부정합면에서 잘려 위 지층에 덮임
    assert lower < upper, "관입 관계가 모순"
    return [f["eras"][era["B"]] == "중생대", era["B"] > era["C"], upper <= age["C"]]


def at(pts: list, x: float) -> Fraction:
    """꺾은선(꼭짓점 목록)에서 가로 위치 x의 높이."""
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if x1 <= x <= x2:
            return Fraction(y1) + Fraction(y2 - y1, x2 - x1) * (x - x1) if x2 != x1 else Fraction(y1)
    raise ValueError(f"가로 {x}가 곡선 밖")


def item8(it: dict) -> list[bool]:
    """그래프의 꼭짓점에서 읽는다(처리 전 내성 세균 유무, t1·t2의 내성 비율). 학생 B는 개념 판정."""
    f = it["facts"]
    res, non = f["res"]["pts"], f["non"]["pts"]
    share = {k: at(res, f[k]) / (at(res, f[k]) + at(non, f[k])) for k in ("t1_x", "t2_x")}
    return [min(y for x, y in res if x <= f["t1_x"]) > 0, CONCEPT[8]["B"][0], share["t2_x"] > share["t1_x"]]


def ion_counts(it: dict) -> tuple[Counter, Counter]:
    return Counter(k for k, _, _ in it["facts"]["Ⅰ"]), Counter(k for k, _, _ in it["facts"]["Ⅱ"])


def item9(it: dict) -> list[bool]:
    """이온 도형 수(Ⅰ: 산 20 mL + 염기 10 mL, Ⅱ: 산 20 mL + 염기 30 mL)로 이온의 정체를 정하고 1 mL당 이온 수를 구한다."""
    one, two = ion_counts(it)
    shapes = set(one) | set(two)
    cl = next(s for s in shapes if one[s] == two[s])                        # 산의 부피가 같아 수가 같은 것이 Cl-
    na = next(s for s in shapes if s != cl and one[s] and two[s] > one[s])  # 염기를 더 넣어 늘어난 것이 Na+
    h = next(s for s in shapes if one[s] and not two[s])                    # Ⅰ에만 있는 것이 H+
    na_per_ml = Fraction(two[na] - one[na], 20)                             # 염기 20 mL를 더 넣어 늘어난 Na+
    h_per_ml = (one[h] + na_per_ml * 10) / 20                               # Ⅰ에 남은 H+ + 중화된 H+
    acid_ions, base_ions = 2 * h_per_ml, 2 * na_per_ml                      # 산: H+ + Cl-, 염기: Na+ + OH-
    assert one[cl] == 20 * h_per_ml                                         # Cl-는 산이 낸 H+와 수가 같아야 함
    return [one[h] > 0, acid_ions == 2 * base_ions, na_per_ml * 40 > h_per_ml * 40]


def height_of(cell: str) -> Fraction:
    """놓는 높이 칸($h$, $4h$, $\\frac{h}{4}$)을 h의 몇 배인지로."""
    c = cell.replace("$", "").replace(" ", "")
    if m := re.fullmatch(r"(\d*)h", c):
        return Fraction(int(m[1] or 1))
    if m := re.fullmatch(r"\\frac\{(\d*)h\}\{(\d+)\}", c):
        return Fraction(int(m[1] or 1), int(m[2]))
    raise ValueError(f"높이 칸을 읽을 수 없음: {cell}")


def item10(it: dict) -> list[bool]:
    """전자기 유도: 다른 조건이 같을 때 높을수록(빠를수록) 유도 전류가 세다. 한 조건만 다른 두 실험을 견준다."""
    rows = {r[0]: r[1:] for r in grid_of(it)[1:]}                           # 감은 수, 막대자석, 놓는 높이, 최대 눈금
    differs = lambda p, q: [k for k in range(3) if rows[p][k] != rows[q][k]]  # noqa: E731
    if differs("Ⅰ", "Ⅲ") != [2]:
        raise ValueError("Ⅲ은 Ⅰ과 높이만 달라야 함")
    ex3_is_lower = height_of(rows["Ⅲ"][2]) < height_of(rows["Ⅰ"][2])        # 낮으면 ㉠ < Ⅰ의 눈금
    return [ex3_is_lower, differs("Ⅰ", "Ⅳ") == [0], differs("Ⅰ", "Ⅳ") == [1] and float(rows["Ⅳ"][3]) > float(rows["Ⅰ"][3])]


MODELS = {1: item1, 2: item2, 3: item3, 4: item4, 5: item5, 6: item6, 7: item7, 8: item8, 9: item9, 10: item10}


# ---------------------------------------------------------------- 그림(SVG)·표와 facts가 같은지

def extra_fig_spectra(it: dict) -> tuple[bool, str]:
    """1번: fig의 선 위치를 파장으로 되돌려 facts와 견준다(눈금 글자 400·700의 위치로 눈금을 잡는다)."""
    svg = figs_of(it)[0]
    tick = {int(v): float(x) for x, v in re.findall(r'<text x="([\d.]+)"[^>]*>(\d+)</text>', svg)}
    x0, x1, lo, hi = tick[400], tick[700], 400, 700
    rows: dict[str, list[int]] = {}
    for x, y in re.findall(r'<line x1="([\d.]+)" y1="([\d.]+)" x2="[\d.]+" y2="[\d.]+" stroke="#\w+" stroke-width="2">', svg):
        rows.setdefault(y, []).append(round(lo + (float(x) - x0) / (x1 - x0) * (hi - lo)))
    got = [sorted(v) for _, v in sorted(rows.items(), key=lambda kv: float(kv[0]))]
    want = [sorted(it["facts"][k]) for k in ("H", "He", "S")]
    return got == want, f"그림 {got}, facts {want}"


def extra_fig_ions(it: dict) -> tuple[bool, str]:
    """9번: fig 안의 이온 도형을 비커별(가로 위치)로 세어 facts의 도형 수와 견준다."""
    svg = figs_of(it)[-1]
    shapes = [("●", float(x)) for x in re.findall(r'<circle cx="([\d.]+)" cy="[\d.]+" r="5.0" fill="#000000"', svg)]
    shapes += [("▲", float(x)) for x in re.findall(r'<polygon points="([\d.]+),[\d.]+ [^"]*" fill="#000000"', svg)]
    shapes += [("◇", float(x)) for x in re.findall(r'<polygon points="([\d.]+),[\d.]+ [^"]*" fill="#FFFFFF"', svg)]
    shapes += [("■", float(x) + 4.5) for x in re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="9.0" height="9.0" fill="#000000"', svg)]
    cups = sorted(float(x) for x in re.findall(r'<path d="M([\d.]+),8 ', svg))
    got = [Counter(k for k, x in shapes if (cups[0] <= x < cups[1]) == (i == 0)) for i in (0, 1)]
    want = list(ion_counts(it))
    return got == want, f"그림 Ⅰ {dict(got[0])} Ⅱ {dict(got[1])}, facts Ⅰ {dict(want[0])} Ⅱ {dict(want[1])}"


def extra_grid(it: dict) -> tuple[bool, str]:
    """3·10번: 학생이 보는 표가 facts의 표와 같은지."""
    return grid_of(it) == it["facts"]["rows"], "표와 facts의 표"


EXTRA = {1: ("그림 선 위치 = facts", extra_fig_spectra), 3: ("표 = facts", extra_grid),
         9: ("그림 이온 도형 수 = facts", extra_fig_ions), 10: ("표 = facts", extra_grid)}


# ---------------------------------------------------------------- 견주기

class Report:
    def __init__(self) -> None:
        self.failed = 0

    def check(self, name: str, ok: bool, detail: object = "") -> None:
        self.failed += not ok
        print(f"{'맞음' if ok else '틀림'} {name} {detail}")


def labels(it: dict) -> list[str]:
    return ["A", "B", "C"] if it["choices"][0] == "A" else ["ㄱ", "ㄴ", "ㄷ"]


def choice_of(it: dict, truth: list[bool]) -> str:
    picked = ", ".join(lab for lab, ok in zip(labels(it), truth) if ok)
    return CIRCLED[it["choices"].index(picked)] if picked in it["choices"] else f"(선지에 없음: {picked})"


def solution_marks(it: dict) -> dict[str, bool]:
    out = {}
    for line in it["solution"]:
        m = MARK.search(line)
        head = re.split(r"[.:]", line, maxsplit=1)[0].strip()
        if m and head in labels(it):
            out[head] = m[1] == "옳음"
    return out


def check_item(rep: Report, it: dict) -> None:
    no = it["no"]
    try:
        truth = MODELS[no](it)
    except (KeyError, ValueError, StopIteration, AssertionError, TypeError, IndexError) as e:
        rep.check(f"{no}번 계산", False, f"자료를 읽거나 계산하지 못함: {type(e).__name__} {e}")
        return
    for lab, (val, why) in CONCEPT.get(no, {}).items():
        print(f"참고 {no}번 {lab} 개념 판정(계산 아님): {'옳음' if val else '옳지 않음'} - {why}")
    rep.check(f"{no}번 정답", choice_of(it, truth) == it["answer"], f"계산 {choice_of(it, truth)}, 자료 {it['answer']}")
    want = dict(zip(labels(it), truth))
    rep.check(f"{no}번 해설 표시", solution_marks(it) == want, f"해설 {solution_marks(it)}, 계산 {want}")
    wrong = [w[0] for w in it["why"]]
    rep.check(f"{no}번 오답 풀이 번호", sorted(wrong) == [c for c in CIRCLED if c != it["answer"]], wrong)
    rep.check(f"{no}번 선지 다섯", len(set(it["choices"])) == 5)
    if no in EXTRA:
        name, fn = EXTRA[no]
        try:
            ok, detail = fn(it)
        except (KeyError, ValueError, IndexError) as e:
            ok, detail = False, f"읽지 못함: {type(e).__name__} {e}"
        rep.check(f"{no}번 {name}", ok, detail)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / "mock.json").read_text(encoding="utf-8"))
    rep = Report()
    for it in data["items"]:
        if "facts" not in it:
            rep.check(f"{it['no']}번 facts", False, "facts 열쇠가 없음")
            continue
        check_item(rep, it)
    answers = [it["answer"] for it in data["items"]]
    rep.check("정답 번호 고름(번호마다 2개)", all(answers.count(c) == 2 for c in CIRCLED), answers)
    rep.check("[3점] 표시와 배점", all(sum("[3점]" in x.get("t", "") for x in it["stem"]) == (it["score"] == 3) for it in data["items"]))
    print(f"틀린 것 {rep.failed}개")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
