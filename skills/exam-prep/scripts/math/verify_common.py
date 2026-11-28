r"""수학 검산의 공통: 대조 기록, 정답 읽기, 해설 글 속 식의 계산(등식과 부등식이 맞는지), 그림의 글자.

식 계산(evaluate)은 해설에 쓰는 작은 LaTeX 꼴만 읽는다. 값을 모르는 글자가 들면 Unknown을 내고 그 식은 견주지 않는다.
이름표(env): {"x": 값, "a_": n → 값(첨자), "f": x → 값(함수), "f'": …}. 자유 문자(FREE)가 든 식은 양쪽에 모두 들었을 때만 항등식으로 본다.
"""
from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterable
from fractions import Fraction

Num = Fraction | float
Env = dict[str, object]
CIRCLED = "①②③④⑤"
TOL = 1e-4
FREE = {"x": Fraction(103, 10), "t": Fraction(103, 10), "n": Fraction(7)}          # 항등식을 확인할 때 넣어 보는 값
TOKEN = re.compile(r"\\[A-Za-z]+|\\[{},]|\d+(?:\.\d+)?|[A-Za-z]'?|\s+|.")
SKIPPED = {"\\,", "\\quad", "\\left", "\\right"}
RELATIONS = {"=", "<", ">", "\\le", "\\ge", "\\leq", "\\geq", "\\ne"}
GIVEN = re.compile(r"^\s*(이면|이라\s?하|라\s?하|이라\s?할|라\s?할|라면|이라면|에 어긋|로 봐|로 둬|으로 둬|로 두|을 풀|를 풀|\s?또는|의 |에서 \$|인 )")
OR_BEFORE = re.compile(r"(또는|이면서)\s*$")


class Unknown(Exception):
    """값을 정할 수 없는 식."""


class Report:
    def __init__(self) -> None:
        self.failed = 0

    def check(self, name: str, ok: bool, detail: object = "") -> None:
        self.failed += not ok
        print("맞음" if ok else "틀림", name, detail)


def num(text: str) -> Fraction:
    """'$-\\frac{7}{2}$', '31' → 분수."""
    s = str(text).strip("$")
    m = re.fullmatch(r"(-?)\\frac\{(\d+)\}\{(\d+)\}", s)
    return Fraction(int(f"{m[1]}{m[2]}"), int(m[3])) if m else Fraction(s)


def stated(item: dict) -> Fraction:
    """자료에 적힌 정답의 값."""
    answer = item["answer"]
    if not item["choices"]:
        return num(answer)
    index = answer - 1 if isinstance(answer, int) else CIRCLED.index(answer)
    return num(item["choices"][index])


# ---------------------------------------------------------------- 식 계산

class Parser:
    def __init__(self, text: str, env: Env) -> None:
        self.tokens = [t for t in TOKEN.findall(text) if not t.isspace() and t not in SKIPPED]
        self.at, self.env, self.bars = 0, env, 0

    def peek(self) -> str:
        return self.tokens[self.at] if self.at < len(self.tokens) else ""

    def take(self) -> str:
        self.at += 1
        return self.tokens[self.at - 1]

    def expect(self, token: str) -> None:
        if self.peek() != token:
            raise Unknown(f"'{token}' 자리에 '{self.peek()}'")
        self.take()

    def expr(self) -> Num:
        total = self.term()
        while self.peek() in ("+", "-"):
            total = total + self.term() if self.take() == "+" else total - self.term()
        return total

    def term(self) -> Num:
        value = self.signed()
        while True:
            if self.peek() in ("\\times", "\\cdot"):
                self.take()
                value = value * self.signed()
            elif self.starts_atom():
                value = value * self.power()
            else:
                return value

    def starts_atom(self) -> bool:
        t = self.peek()
        return bool(t) and (t[0].isalnum() or t in ("(", "\\{", "[", "\\frac", "\\abs", "\\sqrt", "\\log", "\\lim") or (t == "|" and not self.bars))

    def signed(self) -> Num:
        if self.peek() in ("-", "+"):
            return -self.signed() if self.take() == "-" else self.signed()
        return self.power()

    def power(self) -> Num:
        base = self.atom()
        if self.peek() != "^":
            return base
        self.take()
        up = self.group()
        if up.denominator == 1 if isinstance(up, Fraction) else False:
            return base ** int(up)
        if base <= 0:
            raise Unknown("음수의 분수 제곱")
        return float(base) ** float(up)

    def group(self) -> Num:
        if self.peek() != "{":
            t = self.peek()
            if t.isdigit() and len(t) > 1:                    # \frac12, x^23의 첫 숫자만
                self.tokens[self.at:self.at + 1] = [t[0], t[1:]]
            return self.atom()
        self.take()
        value = self.expr()
        self.expect("}")
        return value

    def closed(self, end: str) -> Num:
        value = self.expr()
        self.expect(end)
        return value

    def atom(self) -> Num:
        if self.at >= len(self.tokens):
            raise Unknown("식이 덜 끝남")
        t = self.take()
        if t[0].isdigit():
            return Fraction(t)
        if t in ("(", "\\{", "["):
            return self.closed({"(": ")", "\\{": "\\}", "[": "]"}[t])
        if t == "|":
            self.bars += 1
            value = self.closed("|")
            self.bars -= 1
            return abs(value)
        if t == "\\frac":
            top = self.group()
            return self.divided(top, self.group())
        if t == "\\abs":
            return abs(self.group())
        if t == "\\sqrt":
            return math.sqrt(self.group())
        if t == "\\log":
            return self.logarithm()
        if t == "\\lim":
            return self.limit()
        if t[0].isalpha():
            return self.named(t)
        raise Unknown(t)

    @staticmethod
    def divided(a: Num, b: Num) -> Num:
        if b == 0:
            raise Unknown("0으로 나눔")
        return a / b

    def logarithm(self) -> Num:
        base: Num = Fraction(10)
        if self.peek() == "_":
            self.take()
            base = self.group()
        value = self.power()
        if value <= 0 or base <= 0 or base == 1:
            raise Unknown("로그의 범위")
        return math.log(value) / math.log(base)

    def limit(self) -> Num:
        """\\lim_{x\\to c} 식: c의 양쪽에서 같은 값."""
        self.expect("_")
        self.expect("{")
        name = self.take()
        self.expect("\\to")
        at = self.expr()
        if self.peek() != "}":
            raise Unknown("한쪽 극한")
        self.take()
        rest = self.tokens[self.at:]
        values = []
        for step in (Fraction(1, 10 ** 7), -Fraction(1, 10 ** 7)):
            inner = Parser("", {**self.env, name: at + step})
            inner.tokens = list(rest)
            values.append(inner.power())
        self.at += inner.at
        if abs(values[0] - values[1]) > TOL:
            raise Unknown("양쪽 극한이 다름")
        return values[0]

    def named(self, t: str) -> Num:
        if self.peek() == "_":
            self.take()
            index = self.group()
            return self.call(f"{t}_", index)
        if callable(self.env.get(t)) and self.peek() == "(":
            self.take()
            return self.call(t, self.closed(")"))
        value = self.env.get(t)
        if value is None or callable(value):
            raise Unknown(t)
        return value

    def call(self, name: str, at: Num) -> Num:
        f = self.env.get(name)
        if not callable(f):
            raise Unknown(name)
        return f(int(at) if name.endswith("_") else at)


def evaluate(text: str, env: Env) -> Num:
    p = Parser(text, env)
    value = p.expr()
    if p.peek():
        raise Unknown(f"남은 글자 {p.peek()}")
    return value


# ---------------------------------------------------------------- 글 속 식

def split_top(text: str, marks: Iterable[str]) -> list[tuple[str, str]]:
    """괄호 밖의 marks에서 나눈다. (앞의 기호, 조각) 목록."""
    out, sign, part, depth = [], "", "", 0
    for t in TOKEN.findall(text):
        depth += (t in "({[" or t == "\\{") - (t in ")}]" or t == "\\}")
        if depth == 0 and t in marks:
            out, sign, part = [*out, (sign, part)], t, ""
        else:
            part += t
    return [*out, (sign, part)]


def is_true(sign: str, a: Num, b: Num) -> bool:
    near = abs(a - b) <= TOL * max(1, abs(b))
    return {"=": near, "\\ne": not near, "<": a < b, ">": a > b, "\\le": a < b or near, "\\leq": a < b or near,
            "\\ge": a > b or near, "\\geq": a > b or near}[sign]


def free_in(text: str, env: Env) -> set[str]:
    bound = set(re.findall(r"\\lim_\{([a-z])", text))          # 극한의 문자는 자유 문자가 아니다
    names = {t for t in TOKEN.findall(text) if t in FREE} - bound
    return {n for n in names if n not in env}


def claim_errors(claim: str, env: Env) -> tuple[int, list[str]]:
    """(견준 수, 틀린 것). claim: 'A=B=C', 'A<B' 꼴 하나."""
    sides = split_top(claim, RELATIONS)
    if len(sides) < 2:
        return 0, []
    values: list[Num | None] = []
    free = [free_in(s, env) for _, s in sides]
    for _, s in sides:
        try:
            values.append(evaluate(s, {**FREE, **env}))
        except (Unknown, TypeError, ValueError, ZeroDivisionError, OverflowError):
            values.append(None)
    done, bad = 0, []
    all_equal = all(sign == "=" for sign, _ in sides[1:])
    pairs = [(i, j) for j in range(len(sides)) for i in range(j) if (all_equal or j == i + 1)]
    for i, j in pairs:
        if values[i] is None or values[j] is None or free[i] != free[j]:
            continue
        sign = "=" if all_equal else sides[j][0]
        if free[i] and sign != "=":
            continue
        done += 1
        if not is_true(sign, values[i], values[j]):
            bad.append(f"{sides[i][1].strip()} {sign} {sides[j][1].strip()} (계산 {float(values[i]):.6g}, {float(values[j]):.6g})")
    return done, bad


def text_errors(text: str, env: Env, skip: Iterable[str] = ()) -> tuple[int, list[str]]:
    """글 속 $…$의 등식과 부등식. 조건으로 놓은 식('…이면', '또는')과 skip에 든 식은 견주지 않는다."""
    parts = text.split("$")
    done, bad = 0, []
    for k in range(1, len(parts), 2):
        if GIVEN.match(parts[k + 1]) or OR_BEFORE.search(parts[k - 1]):
            continue
        for _, claim in split_top(parts[k], {","}):
            if claim.strip() in skip:
                continue
            n, wrong = claim_errors(claim, env)
            done, bad = done + n, [*bad, *wrong]
    return done, bad


POINT = re.compile(r"\\pt\{([A-Z])\}\(((?:[^(),]|\\,)+?),((?:[^(),]|\\,)+?)\)")


def point_errors(text: str, points: dict[str, tuple[Num, Num]], env: Env) -> tuple[int, list[str]]:
    r"""'\pt{Q}(-1,2)' 꼴의 좌표."""
    done, bad = 0, []
    for m in POINT.finditer(text.replace("\\,", "")):
        for part, want in zip(m.groups()[1:], points.get(m[1], ())):
            try:
                got = evaluate(part, env)
            except (Unknown, TypeError):
                continue
            done += 1
            if not is_true("=", got, want):
                bad.append(f"{m[0]}: {part} (계산 {float(want):.6g})")
    return done, bad


def check_lines(rep: Report, name: str, texts: list[str], env: Env, points: dict[str, tuple[Num, Num]] | None = None, skip: Iterable[str] = (), least: int = 1) -> None:
    """해설 줄들의 식이 모두 맞는지(견준 식이 least개보다 적으면 틀림: 읽지 못한 검산은 검산이 아니다)."""
    done, bad = 0, []
    for t in texts:
        for n, wrong in (text_errors(t, env, skip), point_errors(t, points or {}, env)):
            done, bad = done + n, [*bad, *wrong]
    rep.check(f"{name} 글의 식", not bad and done >= least, f"견준 식 {done}개 {bad}" if bad or done < least else f"견준 식 {done}개")


def check_final(rep: Report, name: str, line: str, answer: Num) -> None:
    """풀이 마지막 줄이 정답의 값으로 끝나는가."""
    ends = [s for part in line.split("$")[1::2] for _, s in split_top(part, {"=", ","})[-1:]]
    values = []
    for s in ends:
        try:
            values.append(evaluate(s, {}))
        except (Unknown, TypeError):
            continue
    rep.check(f"{name} 풀이 끝의 값", any(is_true("=", v, answer) for v in values), [str(v) for v in values])


def solution_lines(item: dict) -> list[str]:
    """대표 문항 해설에 인쇄되는 줄(풀이, 검산, 다른 풀이)."""
    return [*[x for _, rows, _ in item["steps"] for x in rows], *item["check"].split(" / "), *[v for _, v in item["other"]]]


# ---------------------------------------------------------------- 그림의 글자

LABEL_POINT = re.compile(r"\((−?\d+(?:/\d+)?), (−?\d+(?:/\d+)?)\)$")


def label_value(text: str) -> Fraction:
    return Fraction(text.replace("−", "-"))


def check_labels(rep: Report, name: str, art: dict) -> None:
    """점 이름에 적은 좌표가 점의 자리와 같은지, 'y = 31' 글자가 그려진 수평선과 맞는지."""
    bad, seen = [], 0
    for p in art["points"]:
        m = LABEL_POINT.search(p.get("name", ""))
        if m:
            seen += 1
            bad += [p["name"]] if any(abs(float(label_value(g)) - v) > 1e-3 for g, v in zip(m.groups(), (p["x"], p["y"]))) else []
    levels = {round(c["n"], 6) for c in art["curves"] if c["kind"] == "line" and c["m"] == 0}
    for lb in art.get("labels", []):
        m = re.fullmatch(r"y = (−?\d+)", lb["t"])
        if m:
            seen += 1
            bad += [lb["t"]] if float(label_value(m[1])) not in levels else []
    rep.check(f"{name} 그림의 글자", not bad, f"견준 글자 {seen}개 {bad}")


def check_clues(rep: Report, item: dict) -> None:
    """다른 변형의 발문과 서술형 물음에 이 변형의 답(단답형의 수)이 값으로 나오지 않는지."""
    vs, writing = item["variants"], " ".join([item["writing"].get("ask", ""), *item["writing"]["subs"]])
    shown = {**{v["no"]: " ".join(next(iter(s.values())) for s in v["stem"]) for v in vs}, "서술형": writing}
    for v in vs:
        if v["choices"]:
            continue
        answer = str(stated(v))
        leak = [k for k, text in shown.items() if k != v["no"] and any(x.split("=")[-1].strip() == answer for x in text.split("$")[1::2])]
        rep.check(f"변형 {v['no']}번 답이 다른 문항에 없음", not leak, leak)


def check_score(rep: Report, w: dict) -> None:
    total = sum(int(s[2].rstrip("점")) for s in w["scoring"])
    marks = sum(int(m) for s in w["subs"] for m in re.findall(r"\[(\d+)점\]", s))
    rep.check("서술형 배점", total == marks == w["score"], (total, marks))


def check_conditions(rep: Report, item: dict) -> None:
    used, marks = set("".join(s[2] for s in item["steps"])), {c[0] for c in item["conditions"]}
    rep.check("조건을 모두 씀", used == marks, "".join(sorted(used)))


def sample_errors(f: Callable[[float], Num], g: Callable[[float], Num], xs: Iterable[Num]) -> list[Num]:
    """두 함수가 다른 자리."""
    return [x for x in xs if abs(f(x) - g(x)) > TOL]
