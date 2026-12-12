"""통합사회 실전 모의고사 1회 검산: 문항마다 자료(it["facts"])에서 선지·ㄱ·ㄴ·ㄷ의 참거짓을 따로 계산해
정답 선지, 해설의 (옳음)/(옳지 않음) 표시, 오답 풀이의 선지 번호와 견준다.

모형은 JSON의 facts(그림·표를 만든 바로 그 값)만 읽는다. 수 값을 다시 적지 않는다.
2번(기후 그래프)·10번(산점도)은 fig SVG를 직접 읽어 facts와 같은지, 5~9번은 학생이 보는 표가 facts와 같은지도 따로 본다.
개념(교과 지식)으로 정해지는 판정은 CONCEPT에 모아 두고 출력에 "개념 판정(계산 아님)"으로 드러낸다.

사용법: python examples/suneung/social/verify_mock.py [자료.json]   (주지 않으면 같은 폴더의 mock.json, 틀린 것이 있으면 끝내기 번호 1)
"""
from __future__ import annotations

import json
import re
import sys
from fractions import Fraction
from pathlib import Path

CIRCLED = "①②③④⑤"
MARK = re.compile(r"\((옳음|옳지 않음)\)\s*$")

# 계산으로 정할 수 없고 개념(교과 지식)·대화 글의 뜻으로 정하는 판정: {문항: [(표시, 참거짓, 까닭)]}
CONCEPT = {
    1: [("㉠", True, "1970년대의 논밭이 오늘날의 A 지구가 되기까지의 일을 묻는 질문: 시간적 관점"), ("㉡", True, "환승역과 강에 가까운 위치의 의미를 묻는 질문: 공간적 관점"),
        ("㉢", True, "재개발 조합 설립 요건을 정한 법(제도)의 영향을 묻는 질문: 사회적 관점"), ("㉣", True, "개발 이익의 분배가 바람직한지를 묻는 질문: 윤리적 관점")],
    3: [("가", True, "주거비 지원을 국가에 요구함: 사회권(인간다운 생활을 할 권리)"), ("나", True, "허가 없이 신고만으로 집회를 엶: 자유권(집회의 자유, 헌법 제21조 제2항 집회 허가제 금지)"),
        ("다", True, "선거로 구청장을 뽑음: 참정권"), ("라", True, "무죄 판결 뒤 국가에 보상 청구: 청구권(형사 보상 청구권)"),
        ("각 권리의 성질", True, "교과서 수준: 자유권 = 국가로부터의 자유(소극적), 참정권 = 정치 참여, 사회권 = 급부 요구, 청구권 = 침해 구제")],
    4: [("갑", True, "자기 문화가 가장 합리적이라며 타 문화를 바꾸자고 함: 자문화 중심주의"),
        ("을", True, "의례를 A국의 환경과 역사 속에서 이해해야 한다고 함: 문화 상대주의"),
        ("병", True, "타 문화를 높이고 자기 문화를 가치 없다고 봄: 문화 사대주의")],
    5: [("기준", True, "문항에 정의로 주어진 안전성(변동 폭이 작을수록)·수익성(평균 수익률이 높을수록)·유동성(현금화 기간이 짧을수록)")],
    6: [("지역 판별", True, "상업 용지 비율·지가 최고이고 주간 인구 ≫ 상주 인구 = 도심, 주간 인구 < 상주 인구 = 주변 주거 지역, 나머지 = 부도심"),
        ("접근성", True, "교과서 수준: 접근성은 도심 > 부도심 > 주변 주거 지역, 접근성이 높아 땅값이 비싼 곳에 상업·업무 기능이 모임")],
    7: [("(가)", True, "지급액이 업무 성과에 비례하므로 업적에 따른 분배"), ("(나)", True, "지급액이 부양가족 수(필요의 정도)에 비례하므로 필요에 따른 분배"),
        ("분배 기준의 장단점", True, "교과서 수준: 업적에 따른 분배는 생산 의욕을 높이나 사회적 약자를 배려하지 못한다는 비판, 필요에 따른 분배는 약자를 배려하나 생산 의욕을 떨어뜨릴 수 있다는 비판")],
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
    """학생이 보는 표."""
    for x in it["stem"]:
        if "grid" in x:
            return x["grid"]["rows"]
    raise ValueError(f"{it['no']}번에 표가 없음")


def sints(cells: list[str]) -> list[int]:
    """부호(−)를 살려 읽는다."""
    return [int(c.replace("\u2212", "-")) for c in cells]


def ints(cells: list[str]) -> list[int]:
    return [int(re.sub(r"[^\d]", "", c)) for c in cells]


# ---------------------------------------------------------------- 문항별 모형(facts에서만 읽는다)

def item1(it: dict) -> list[bool]:
    """통합적 관점: 선지마다 말하는 (질문, 관점) 묶음이 질문마다 정해진 관점(facts)과 모두 맞는지.
    선지 글에 질문 표지와 '○○ 관점'이 들어 있어야 하고, 선지에 관점 설명을 덧붙여 질문 글과 낱말을 맞추는 일이 없게 '관점의 질문이다.'로 끝나야 한다."""
    persp, claims = it["facts"]["perspective"], it["facts"]["claims"]
    for group, choice in zip(claims, it["choices"]):
        for mark, word in group:
            assert mark in choice and f"{word} 관점" in choice, f"선지와 claims가 어긋남: {choice} / {mark} {word}"
        assert choice.endswith("관점의 질문이다."), f"선지에 관점 설명이 덧붙음: {choice}"
    return [all(persp[mark] == word for mark, word in group) for group in claims]


def item2(it: dict) -> list[bool]:
    """기후 그래프: 가·나의 월별 기온·강수량에서 다섯 선지를 계산한다. 눈으로 판정할 수 있을 만큼 값이 벌어졌는지도 본다."""
    g, n = it["facts"]["가"], it["facts"]["나"]
    hottest = g["temp"].index(max(g["temp"]))
    assert g["temp"].count(max(g["temp"])) == 1 and g["prec"].count(min(g["prec"])) == 1, "①의 최난월·최소 강수량이 하나로 정해지지 않음"
    assert n["prec"].count(max(n["prec"])) == 1, "④의 최다우월이 하나로 정해지지 않음"
    wettest_n = n["prec"].index(max(n["prec"])) + 1
    winter = [11, 0, 1]                                                   # 12·1·2월
    gap_hot = sorted(g["temp"])[-1] - sorted(g["temp"])[-2]
    gap_dry = sorted(g["prec"])[1] - sorted(g["prec"])[0]
    gap_wet = sorted(n["prec"])[-1] - sorted(n["prec"])[-2]
    assert min(n["temp"]) >= 3, "③(나의 겨울이 몹시 추움)이 그림에서 분명히 거짓으로 읽히지 않음"
    assert min(gap_hot, gap_dry / 10 * 3, gap_wet / 10 * 3) >= 3, "①·④의 판정이 그림에서 눈으로 가려질 만큼 벌어지지 않음(기온 3℃, 강수량 10 mm 이상)"
    assert all(g["prec"][m] > n["prec"][m] for m in winter) or all(g["prec"][m] < n["prec"][m] for m in winter), \
        "⑤를 달마다 막대 높이로 가릴 수 없음(겨울 석 달의 대소가 한쪽으로 몰리지 않음)"
    return [hottest == g["prec"].index(min(g["prec"])),
            max(g["temp"]) < max(n["temp"]),
            min(n["temp"]) < 0,                                           # ③ 겨울이 몹시 추움 = 최한월 0℃ 미만으로 판정
            wettest_n in (6, 7, 8),
            sum(n["prec"][m] for m in winter) > sum(g["prec"][m] for m in winter)]


def item3(it: dict) -> list[bool]:
    """기본권 유형: 사례마다 정해진 권리(facts)의 성질로 선지를 가린다."""
    f = it["facts"]
    has = lambda case, trait: trait in f["traits"][f["rights"][case]]       # noqa: E731
    out = []
    for who, trait in f["claims"]:
        if "-" in who:                                                      # "다-나": 다는 그 성질이 있고 나는 없다
            a, b = who.split("-")
            out.append(has(a, trait) and not has(b, trait))
        else:
            out.append(all(has(c, trait) for c in who.split("+")))
    return out


def item4(it: dict) -> list[bool]:
    """문화 태도: 대화에서 읽은 갑·을·병의 성질(facts)로 선지를 가린다."""
    s = it["facts"]["stance"]
    return [s["갑"]["맥락이해"],
            s["을"]["자문화우월"] and s["을"]["배척"],
            s["병"]["자문화기준"] and s["병"]["타문화낮춤"],
            (not s["갑"]["자문화기준"]) and s["을"]["자문화기준"],
            s["갑"]["우열"] and s["병"]["우열"]]


def item5(it: dict) -> list[bool]:
    """금융 자산: 수익률 표에서 평균 수익률, 변동 폭, 현금화 기간을 계산한다(문항에 정의된 기준).
    ㄱ은 음수인 해가 있는 병의 평균이 실제로는 더 높아야 함정이 된다(그 조건도 본다)."""
    rows = it["facts"]["rows"]
    avg = {k: Fraction(sum(r["rate"]), len(r["rate"])) for k, r in rows.items()}
    spread = {k: max(r["rate"]) - min(r["rate"]) for k, r in rows.items()}
    days = {k: r["days"] for k, r in rows.items()}
    assert min(rows["병"]["rate"]) < 0 <= min(rows["을"]["rate"]), "ㄱ의 함정(병에만 음수인 해)이 작동하지 않음"
    return [avg["을"] > avg["병"],
            spread["병"] >= 8 * spread["을"],
            avg["을"] > avg["갑"] and days["을"] < days["갑"],                 # 현금화 기간이 짧을수록 유동성이 높다
            spread["병"] > spread["갑"] and avg["병"] > avg["갑"]]


def item6(it: dict) -> list[bool]:
    """도시 내부 구조: 표 값(상주·주간 인구, 상업 용지 비율, 지가)으로 지역을 판별하고(개념은 CONCEPT), 다섯 선지를 계산한다."""
    r = it["facts"]["rows"]
    net = lambda k: r[k][1] - r[k][0]                                        # 순유입 인구 = 주간 − 상주  # noqa: E731
    center = max(r, key=lambda k: r[k][3])
    assert center == max(r, key=lambda k: r[k][2]) == max(r, key=lambda k: Fraction(r[k][1], r[k][0])), "도심이 하나로 정해지지 않음"
    outer = [k for k in r if net(k) < 0]
    assert len(outer) == 1 and outer[0] != center, "주변 주거 지역(주간 인구 < 상주 인구)이 하나로 정해지지 않음"
    role = {k: "도심" if k == center else "주변 주거 지역" if k == outer[0] else "부도심" for k in r}
    access = {"도심": 3, "부도심": 2, "주변 주거 지역": 1}                         # 개념: 접근성 순서
    acc = lambda k: access[role[k]]                                          # noqa: E731
    print(f"참고 6번 지역 판별: {role}")
    return [acc("가") > acc("나") and net("가") > net("나"),
            r["나"][3] > r["다"][3] and r["나"][0] > r["다"][0],
            r["가"][1] >= 7 * r["가"][0],
            net("다") > 0,
            acc("다") > acc("가")]


def item7(it: dict) -> list[bool]:
    """분배: 지급액이 업무 성과에 비례하면 업적, 부양가족 수에 비례하면 필요(개념 매핑은 CONCEPT)."""
    f = it["facts"]
    rows = f["rows"]
    for col in (2, 3):
        assert sum(v[col] for v in rows.values()) == f["total"], f"{col}열 합계가 총액과 다름"

    def proportional(col: int, base: int) -> bool:
        return len({Fraction(v[col], v[base]) for v in rows.values()}) == 1

    a_is_merit = proportional(2, 0) and not proportional(2, 1)               # (가)는 성과에 비례하고 부양가족 수에는 비례하지 않는다
    b_is_need = proportional(3, 1) and not proportional(3, 0)
    assert a_is_merit and b_is_need, "(가)·(나)가 업적/필요로 정해지지 않음"
    kind = {"가": "업적" if a_is_merit else "필요", "나": "필요" if b_is_need else "업적"}
    more = sum(1 for v in rows.values() if v[3] > v[2])
    # 개념 판정(교과서 수준, CONCEPT 7): 업적 분배는 생산 의욕을 높이지만 약자를 배려하지 못한다는 비판을, 필요 분배는 약자를 배려하지만 생산 의욕을 떨어뜨린다는 비판을 받는다
    motivates = {"업적": True, "필요": False}
    criticized_for_ignoring_weak = {"업적": True, "필요": False}
    # (가)·(나)를 거꾸로 가리면 ㄴ·ㄹ이 모두 뒤집혀 ⑤가 되는 함정이 작동하는지
    swapped = {"가": kind["나"], "나": kind["가"]}
    assert motivates[swapped["나"]] and criticized_for_ignoring_weak[swapped["나"]], "ㄴ·ㄹ의 함정(분배 방식을 거꾸로 가리면 판정이 뒤집힘)이 작동하지 않음"
    return [kind["가"] == "업적",
            motivates[kind["나"]] and not motivates[kind["가"]],
            more == 2,
            criticized_for_ignoring_weak[kind["나"]]]


def item8(it: dict) -> list[bool]:
    """교역: 수출 행렬에서 무역 수지와 수출 비중을 계산하고, ㄹ은 생산 요소의 분포로 가린다(풍부한 요소를 많이 쓰는 상품이 싸다)."""
    x = it["facts"]["export"]
    total_export = {k: sum(v.values()) for k, v in x.items()}
    total_import = {k: sum(x[o][k] for o in x if o != k) for k in x}
    share_to_gap = lambda k: Fraction(x[k]["갑"], total_export[k])           # 총수출액 중 갑국 비중  # noqa: E731
    balance = {k: total_export[k] - total_import[k] for k in x}
    assert (total_export["갑"] > total_export["병"]) != (total_import["갑"] > total_import["병"]), "ㄱ의 함정(행·열을 바꿔 읽으면 판정이 뒤집힘)이 작동하지 않음"
    swapped = {k: -b for k, b in balance.items()}                           # 행과 열을 바꿔 읽으면 수지의 부호가 뒤집힘
    assert [k for k in x if swapped[k] < 0] != [k for k in x if balance[k] < 0], "ㄷ의 함정(행·열을 바꿔 읽으면 판정이 뒤집힘)이 작동하지 않음"
    return [total_import["갑"] > total_import["병"],
            share_to_gap("병") < share_to_gap("을"),
            [k for k in x if balance[k] < 0] == ["병"],
            it["facts"]["abundant"]["갑"] == it["facts"]["intensive"]["의류"]]   # ㄹ: 갑국이 의류를 직접 만들면 더 싼가


def item9(it: dict) -> list[bool]:
    """인구 구조: 구성비 × 총인구로 인구를 구하고 노년부양비를 계산한다."""
    rows = {(r["nation"], r["year"]): r for r in it["facts"]["rows"]}
    for r in rows.values():
        assert r["young"] + r["work"] + r["old"] == 100, f"{r['nation']} {r['year']} 구성비 합이 100이 아님"
    pop = lambda nation, year, k: Fraction(rows[(nation, year)][k] * rows[(nation, year)]["total"], 100)  # noqa: E731
    dep = lambda nation, year: Fraction(rows[(nation, year)]["old"], rows[(nation, year)]["work"]) * 100  # noqa: E731
    share_ratio = Fraction(rows[("갑국", 2060)]["old"], rows[("갑국", 2020)]["old"])
    assert share_ratio >= Fraction(5, 2), "ㄷ의 함정(구성비로는 2.5배 이상처럼 보임)이 작동하지 않음"
    return [pop("을국", 2060, "work") < pop("을국", 2020, "work"),
            dep("갑국", 2060) > dep("을국", 2060),
            pop("갑국", 2060, "old") >= Fraction(5, 2) * pop("갑국", 2020, "old")]


def item10(it: dict) -> list[bool]:
    """산점도: 점의 값에서 반례 유무, 기준(cut) 이상 국가의 순서, 구간별 1천 달러당 증가량을 계산한다.
    함정 조건도 본다: ㄴ은 모든 국가로 보면 깨져야 하고, ㄷ은 증가 폭으로는 반대로 보여야 한다."""
    pts = {k: (num(x), num(y)) for k, (x, y) in it["facts"]["pts"].items()}
    cut = num(it["facts"]["cut"])
    cx, cy = pts["C"]

    def rising(keys: list[str]) -> bool:
        ys = [pts[k][1] for k in sorted(keys, key=lambda k: pts[k][0])]
        return all(a < b for a, b in zip(ys, ys[1:]))

    high = [k for k in pts if pts[k][0] >= cut]
    assert all(abs(pts[k][0] - cut) >= 4 for k in pts), "기준(20천 달러) 가까이에 점이 있어 그림으로 가르기 어려움"
    assert not rising(list(pts)), "ㄴ의 함정(모든 국가로 보면 성립하지 않음)이 작동하지 않음"
    rise = lambda a, b: pts[b][1] - pts[a][1]                                 # noqa: E731
    slope = lambda a, b: rise(a, b) / (pts[b][0] - pts[a][0])                 # noqa: E731
    assert rise("E", "G") > rise("A", "B"), "ㄷ의 함정(증가 폭은 E→G가 큼)이 작동하지 않음"
    assert slope("D", "E") > slope("E", "F") > slope("F", "G") > 0, "소득이 높은 구간일수록 증가가 둔해진다는 단원 내용과 어긋남"
    return [any(x > cx and y < cy for x, y in pts.values()),
            rising(high),
            slope("A", "B") > slope("E", "G")]


MODELS = {1: item1, 2: item2, 3: item3, 4: item4, 5: item5, 6: item6, 7: item7, 8: item8, 9: item9, 10: item10}


# ---------------------------------------------------------------- 그림(SVG)·표와 facts가 같은지

TEXT = re.compile(r'<text x="([\d.]+)" y="([\d.]+)" fill="#000000" text-anchor="(\w+)"[^>]*>([^<]*)</text>')
LINE = re.compile(r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)" stroke="#000000" stroke-width="([\d.]+)"( stroke-dasharray="[^"]*")?>')


def numeric_ticks(svg: str, anchor: str) -> dict[int, tuple[float, float]]:
    """눈금 글자(숫자만) {값: (x, y)}."""
    return {int(s): (float(x), float(y)) for x, y, a, s in TEXT.findall(svg) if a == anchor and s.isdigit()}


def extra_fig_climate(it: dict) -> tuple[bool, str]:
    """2번: 두 그림의 막대 높이·꺾은선 점을 눈금으로 되돌려 facts의 강수량·기온과 견준다."""
    svgs = figs_of(it)
    ok, notes = len(svgs) == 2, []
    for svg, key in zip(svgs, ("가", "나")):
        left, right = numeric_ticks(svg, "end"), numeric_ticks(svg, "start")
        y0, y100 = left[0][1], left[100][1]
        r0, r30 = right[0][1], right[30][1]
        bars = [float(h) for _, h in re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="[\d.]+" height="([\d.]+)" fill="#BDBDBD"', svg)]
        prec = [round(h / (y0 - y100) * 100) for h in bars]
        pts = re.search(r'<polyline points="([^"]+)"', svg)[1].split()
        temp = [round((r0 - float(p.split(",")[1])) / (r0 - r30) * 30) for p in pts]
        want = it["facts"][key]
        good = prec == want["prec"] and temp == want["temp"]
        ok &= good
        notes.append(f"({key}) 강수량 {'같음' if prec == want['prec'] else prec} 기온 {'같음' if temp == want['temp'] else temp}")
    return ok, "; ".join(notes)


def extra_fig_scatter(it: dict) -> tuple[bool, str]:
    """10번: 점의 위치를 눈금으로 되돌려 이름표(A~G)와 함께 facts의 점과 견준다."""
    svg = figs_of(it)[0]
    left, below = numeric_ticks(svg, "end"), numeric_ticks(svg, "middle")
    ky0, ky8 = left[4][1], left[8][1]
    kx0, kx80 = below[0][0], below[80][0]
    circles = [(float(x), float(y)) for x, y in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="3.2"', svg)]
    got = {}
    for x, y, a, s in TEXT.findall(svg):
        if a == "middle" and re.fullmatch(r"[A-Z]", s):
            lx, ly = float(x), float(y)
            cx, cy = min(circles, key=lambda c: (c[0] - lx) ** 2 + (c[1] - ly) ** 2)      # 이름표에서 가장 가까운 점
            got[s] = (round((cx - kx0) / (kx80 - kx0) * 80, 1), round(4 + (ky0 - cy) / (ky0 - ky8) * 4, 1))
    want = {k: (float(x), float(y)) for k, (x, y) in it["facts"]["pts"].items()}
    return got == want and len(circles) == len(want), f"그림 {got}, facts {want}"


def extra_grid(it: dict) -> tuple[bool, str]:
    """6~9번: 학생이 보는 표를 읽어 facts의 수와 견준다."""
    rows, no, f = grid_of(it), it["no"], it["facts"]
    if no == 5:
        f5 = f["rows"]
        got = {r[0]: {"rate": sints(r[1:6]), "days": int(r[6])} for r in rows[1:]}
        return got == f5 and [h for h in rows[0][1:6]] == [f"{y}년" for y in f["years"]], f"표 {got}"
    if no == 6:
        got = {r[0].strip("()"): ints(r[1:]) for r in rows[1:]}
        return got == f["rows"], f"표 {got}"
    if no == 7:
        got = {r[0]: ints(r[1:]) for r in rows[1:]}
        return got == f["rows"], f"표 {got}"
    if no == 8:
        names = [c.rstrip("국") for c in rows[0][1:]]
        got = {r[0].rstrip("국"): {n: int(c) for n, c in zip(names, r[1:]) if c not in ("-", "－")} for r in rows[1:]}
        return got == f["export"], f"표 {got}"
    if no == 9:
        want = [[r["nation"], r["year"], r["young"], r["work"], r["old"], r["total"]] for r in f["rows"]]
        got = [[r[0], *ints(r[1:])] for r in rows[1:]]
        return got == want, f"표 {got}"
    return False, "표 검사 없음"


EXTRA = {2: ("그림 막대·꺾은선 = facts", extra_fig_climate), 5: ("표 = facts", extra_grid),
         6: ("표 = facts", extra_grid), 7: ("표 = facts", extra_grid), 8: ("표 = facts", extra_grid), 9: ("표 = facts", extra_grid),
         10: ("그림 점 = facts", extra_fig_scatter)}


# ---------------------------------------------------------------- 견주기

class Report:
    def __init__(self) -> None:
        self.failed = 0

    def check(self, name: str, ok: bool, detail: object = "") -> None:
        self.failed += not ok
        print(f"{'맞음' if ok else '틀림'} {name} {detail}")


def is_bogi(it: dict) -> bool:
    return all(re.fullmatch(r"[ㄱ-ㄹ](, [ㄱ-ㄹ])*", c) for c in it["choices"])


def labels_of(it: dict) -> str:
    return "ㄱㄴㄷㄹ" if any("ㄹ" in c for c in it["choices"]) else "ㄱㄴㄷ"


def choice_of(it: dict, truth: list[bool]) -> str:
    if is_bogi(it):
        picked = ", ".join(lab for lab, ok in zip(labels_of(it), truth) if ok)
        return CIRCLED[it["choices"].index(picked)] if picked in it["choices"] else f"(선지에 없음: {picked})"
    trues = [i for i, ok in enumerate(truth) if ok]
    return CIRCLED[trues[0]] if len(trues) == 1 else f"(옳은 선지가 {len(trues)}개: {[CIRCLED[i] for i in trues]})"


def solution_marks(it: dict) -> dict[str, bool]:
    lab = labels_of(it)
    out = {}
    for line in it["solution"]:
        m = MARK.search(line)
        head = re.split(r"[.:]", line, maxsplit=1)[0].strip()
        if m and head and head in lab:
            out[head] = m[1] == "옳음"
    return out


def check_item(rep: Report, it: dict) -> None:
    no = it["no"]
    try:
        truth = MODELS[no](it)
    except (KeyError, ValueError, StopIteration, AssertionError, TypeError, IndexError, ZeroDivisionError) as e:
        rep.check(f"{no}번 계산", False, f"자료를 읽거나 계산하지 못함: {type(e).__name__} {e}")
        return
    for lab, val, why in CONCEPT.get(no, []):
        print(f"참고 {no}번 {lab} 개념 판정(계산 아님): {'옳음' if val else '옳지 않음'} - {why}")
    rep.check(f"{no}번 정답", choice_of(it, truth) == it["answer"], f"계산 {choice_of(it, truth)}, 자료 {it['answer']}")
    if is_bogi(it):
        want = dict(zip(labels_of(it), truth))
        rep.check(f"{no}번 해설 표시", solution_marks(it) == want, f"해설 {solution_marks(it)}, 계산 {want}")
    wrong = [w[0] for w in it["why"]]
    rep.check(f"{no}번 오답 풀이 번호", sorted(wrong) == [c for c in CIRCLED if c != it["answer"]], wrong)
    rep.check(f"{no}번 선지 다섯", len(set(it["choices"])) == 5)
    if no in EXTRA:
        name, fn = EXTRA[no]
        try:
            ok, detail = fn(it)
        except (KeyError, ValueError, IndexError, TypeError) as e:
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
    rep.check("배점 구성(1.5점 3문항, 2점 4문항, 2.5점 3문항)",
              sorted(it["score"] for it in data["items"]) == [1.5] * 3 + [2] * 4 + [2.5] * 3)
    rep.check("발문에 배점 표시를 쓰지 않음", all("점]" not in json.dumps(it["stem"], ensure_ascii=False) for it in data["items"]))
    print(f"틀린 것 {rep.failed}개")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
