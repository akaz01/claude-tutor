r"""수식: mathtext가 읽는 작은 LaTeX 꼴 → 한글 수식 문법(한글에서 더블클릭해 고칠 수 있는 수식).

모르는 명령은 조용히 넘기지 않고 ValueError."""
from __future__ import annotations

import re

TOKEN = re.compile(r"\d{1,3}(?:\{,\}\d{3})+|\\(?:text|pt|mathrm)\{[^{}]*\}|\\[A-Za-z]+|\\\\|\\[,{}%]|\d{1,3}(?:,\d{3})+(?!\d)|\d+(?:\.\d+)?|[A-Za-z]|\s+|.")
RAW = re.compile(r"\\(text|pt|mathrm)\{([^{}]*)\}")
PLAIN = {"\\le": "<=", "\\leq": "<=", "\\ge": ">=", "\\geq": ">=", "\\ne": "!=", "\\neq": "!=", "\\to": "->", "\\so": "RARROW", "\\Rightarrow": "RARROW",
         "\\Leftrightarrow": "LRARROW", "\\in": "in", "\\notin": "notin", "\\subset": "subset", "\\mid": "|", "\\perp": "bot", "\\parallel": "//",
         "\\approx": "approx", "\\equiv": "equiv", "\\sim": "∽", "\\pm": "+-", "\\mp": "-+", "\\times": "times", "\\cdot": "cdot", "\\div": "div",
         "\\cap": "SMALLINTER", "\\cup": "SMALLUNION", "\\circ": "circ", "\\infty": "inf", "\\tri": "△", "\\triangle": "△", "\\angle": "angle",
         "\\cdots": "cdots", "\\ldots": "ldots", "\\therefore": "therefore", "\\because": "because", "\\prime": "'", "\\degree": "°",
         "\\emptyset": "emptyset", "\\,": "`", "\\quad": "~~", "\\displaystyle": "", "\\left": "", "\\right": "",
         "\\log": "log", "\\ln": "ln", "\\sin": "sin", "\\cos": "cos", "\\tan": "tan", "\\sec": "sec", "\\csc": "csc", "\\cot": "cot",
         "\\sum": "sum", "\\int": "int", "\\lim": "lim", "|(": "left |", "|)": "right |"}
GREEK = {"alpha", "beta", "gamma", "delta", "epsilon", "theta", "lambda", "mu", "pi", "rho", "sigma", "phi", "omega"}
CAPITAL = {"Delta": "DELTA", "Sigma": "SIGMA", "Omega": "OMEGA"}
DIRECT = {"\\%": "%", "≤": "<=", "≥": ">=", "≠": "!=", "×": "times", "÷": "div", "·": "cdot", "−": "-", "±": "+-", "→": "->", "∞": "inf", "′": "'"}
OPEN, CLOSE = {"(": "left (", "[": "left [", "\\{": "left lbrace"}, {")": "right )", "]": "right ]", "\\}": "right rbrace"}
TALL = ("\\frac", "\\dfrac", "\\binom", "\\begin", "\\int", "\\sum")
COMMAND = set("#&~`\"}$")                       # 한글 수식에서 명령이 되는 글자


def tall_bars(tokens: list[str]) -> list[str]:
    """같은 괄호 안의 | 를 둘씩 짝지어, 사이에 높은 것(분수)이 있으면 함께 늘어나는 세로줄(|( 와 |) )로."""
    out, levels = list(tokens), [[]]

    def settle(at: list[int]) -> None:
        for a, b in zip(at[::2], at[1::2]) if len(at) % 2 == 0 else ():
            if any(t in TALL for t in tokens[a:b]):
                out[a], out[b] = "|(", "|)"
    for k, t in enumerate(tokens):
        if t in OPEN or t == "{":
            levels.append([])
        elif (t in CLOSE or t == "}") and len(levels) > 1:
            settle(levels.pop())
        elif t == "|":
            levels[-1].append(k)
    for at in levels:
        settle(at)
    return out




class Reader:
    def __init__(self, text: str) -> None:
        self.tokens = tall_bars([t for t in (g.replace("{,}", ",") for g in TOKEN.findall(text)) if not t.isspace()])
        self.at = 0

    def peek(self) -> str:
        return self.tokens[self.at] if self.at < len(self.tokens) else ""

    def take(self) -> str:
        if self.at >= len(self.tokens):
            raise ValueError("수식이 덜 끝남")
        self.at += 1
        return self.tokens[self.at - 1]


def group(r: Reader, split: bool = False) -> str:
    """{…} 묶음 또는 조각 하나. split: \\frac12처럼 붙은 수는 한 자리씩."""
    if r.peek() == "{":
        r.take()
        return "{" + until(r, {"}"})[0] + "}"
    t = r.take()
    if split and t.isdigit() and len(t) > 1:
        r.tokens[r.at:r.at] = [t[1:]]
        t = t[0]
    return "{" + piece(r, t) + "}"


def until(r: Reader, stops: set[str]) -> tuple[str, str]:
    out: list[str] = []
    while r.peek():
        t = r.take()
        if t in stops:
            return " ".join(x for x in out if x), t
        out.append(piece(r, t))
    raise ValueError("수식 묶음이 닫히지 않음")


def bracket_tall(r: Reader, start: int) -> bool:
    """여는 괄호(start)와 짝 사이에 높은 것(분수)이 있나."""
    depth, tall = 0, False
    for t in r.tokens[start:]:
        depth += (t in OPEN) - (t in CLOSE)
        if depth < 0:
            return tall
        tall = tall or t in TALL
    return False


def cases(r: Reader) -> str:
    name = "".join(iter(r.take, "}")).lstrip("{")
    if name != "cases":
        raise ValueError(f"모르는 수식 묶음: {name}")
    rows, cells, stop = [], [], ""
    while stop != "\\end":
        body, stop = until(r, {"&", "\\\\", "\\end"})
        cells.append(body)
        if stop != "&":
            rows, cells = [*rows, " & ".join(cells)], []
    while r.take() != "}":
        pass
    return "cases{" + " # ".join(rows) + "}"


def piece(r: Reader, t: str) -> str:
    raw = RAW.fullmatch(t)
    if raw:
        return '"' + raw[2].replace('"', "”") + '"' if raw[1] == "text" else f"rm {raw[2]} it"
    if t in ("\\frac", "\\dfrac"):
        return f"{group(r, True)} over {group(r, True)}"
    if t == "\\binom":
        top, low = group(r, True), group(r, True)
        return f"left ( {top} atop {low} right )"
    if t == "\\sqrt":
        if r.peek() == "[":
            r.take()
            return f"root {{{until(r, {']'})[0]}}} of {group(r)}"
        return f"sqrt {group(r)}"
    if t == "\\abs":
        return f"left | {group(r)} right |"
    if t in ("\\overline", "\\bar"):
        return f"bar {group(r)}"
    if t == "\\vec":
        return f"vec {group(r)}"
    if t == "\\begin":
        return cases(r)
    if t == "{":
        return "{" + until(r, {"}"})[0] + "}"
    if t in ("^", "_"):
        return t + group(r)
    if t in OPEN:
        return OPEN[t] if bracket_tall(r, r.at) else {"\\{": "lbrace"}.get(t, t)
    if t in CLOSE:
        return close(r, t)
    if t in PLAIN:
        return PLAIN[t]
    if t in DIRECT:
        return DIRECT[t]
    if t.startswith("\\"):
        name = t[1:]
        if name in GREEK or name in CAPITAL:
            return CAPITAL.get(name, name)
        raise ValueError(f"모르는 수식 명령: {t}")
    if t in COMMAND:
        raise ValueError(f"수식에 쓸 수 없는 글자: {t}")
    return t


def close(r: Reader, t: str) -> str:
    """닫는 괄호: 짝인 여는 괄호 뒤에 분수가 있었으면 함께 늘어나는 괄호로."""
    plain, depth = {"\\}": "rbrace"}.get(t, t), 0
    for k in range(r.at - 2, -1, -1):
        depth += (r.tokens[k] in CLOSE) - (r.tokens[k] in OPEN)
        if depth < 0:
            return CLOSE[t] if any(x in TALL for x in r.tokens[k:r.at]) else plain
    return plain


def script(source: str) -> str:
    """수식 하나 → 한글 수식 글."""
    if not source.strip():
        raise ValueError("빈 수식")
    r = Reader(source)
    out = []
    try:
        while r.peek():
            out.append(piece(r, r.take()))
    except (IndexError, ValueError) as e:
        raise ValueError(f"{e} — 수식: {source}") from e
    return re.sub(r" (?=[\^_'])", "", " ".join(x for x in out if x))
