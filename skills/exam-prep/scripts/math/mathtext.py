r"""수식 조판: 글 속 $…$(LaTeX 꼴의 작은 부분집합)를 MathML로 바꾼다.

분수·첨자·괄호의 크기와 자리는 브라우저가 수학 글꼴(STIX Two Math)의 규칙대로 정한다. 손으로 크기를 맞추지 않는다. 모르는 명령은 조용히 넘기지 않고 ValueError.
쓸 수 있는 것: 글자·수(1,000 포함), + - = < > , ( ) [ ] |, ^ _ {…}, \frac \sqrt \sqrt[3]{…} \abs \overline \vec \binom
  \log \ln \sin \cos \tan \lim \sum \int, \begin{cases} … & … \\ … \end{cases}, \pt{P}·\mathrm{P}(곧은 글자), \text{한글 띄어쓰기}
  집합·관계·화살표·그리스 글자(아래 표), \left \right(크기는 안의 분수를 보고 저절로), \, \quad
  왼쪽 첨자는 {}_nC_r, 조건의 세로줄은 | 하나 또는 \mid, 겹친 절댓값은 \abs{…}
"""
from __future__ import annotations

import re
from typing import NamedTuple

from sheet_page import esc

FONT = "'STIX Two Math', 'Cambria Math', math"
GREEK = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "theta": "θ", "lambda": "λ", "mu": "μ", "pi": "π",
         "rho": "ρ", "sigma": "σ", "phi": "φ", "omega": "ω", "Delta": "Δ", "Sigma": "Σ", "Omega": "Ω"}
WORDS = {"log", "ln", "sin", "cos", "tan", "sec", "csc", "cot"}
RELATION = {"=": "=", "<": "<", ">": ">", "\\le": "≤", "\\leq": "≤", "\\ge": "≥", "\\geq": "≥", "\\ne": "≠", "\\neq": "≠", "\\to": "→",
            "\\so": "⇒", "\\Rightarrow": "⇒", "\\Leftrightarrow": "⇔", "\\in": "∈", "\\notin": "∉", "\\subset": "⊂", "\\mid": "|",
            "\\perp": "⊥", "\\parallel": "//", "\\approx": "≈", "\\equiv": "≡", "\\sim": "∽"}
BINARY = {"+": "+", "-": "−", "\\pm": "±", "\\mp": "∓", "\\times": "×", "\\cdot": "·", "\\div": "÷", "\\cap": "∩", "\\cup": "∪", "\\circ": "∘"}
SIGN = {"\\infty": "∞", "\\tri": "△", "\\triangle": "△", "\\angle": "∠", "\\,": '<mspace width="0.167em"></mspace>', "\\quad": '<mspace width="1em"></mspace>', "\\cdots": "⋯", "\\ldots": "…",
        "\\therefore": "∴", "\\because": "∵", "\\prime": "′", "\\degree": "°", "\\emptyset": "∅"}
SPACES = {"\\,", "\\quad"}
PRIME = "'"
FORBIDDEN = set("#&~`\"$")                     # 한글 수식(hwpx)에서 명령이 되는 글자
IGNORED = {"\\left", "\\right", "\\displaystyle"}
DIRECT = {"\\%": "%", "≤": "\\le", "≥": "\\ge", "≠": "\\ne", "×": "\\times", "÷": "\\div", "·": "\\cdot", "−": "-", "±": "\\pm", "→": "\\to", "∞": "\\infty", "′": "'"}          # 바로 적은 기호
HANGUL = re.compile(r"[가-힣]")
OPEN, CLOSE = {"(": "(", "[": "[", "\\{": "{"}, {")": ")", "]": "]", "\\}": "}"}
PAIR = {"(": ")", "[": "]", "{": "}", "|": "|"}
TOKEN = re.compile(r"\d{1,3}(?:\{,\}\d{3})+|\\(?:text|pt|mathrm)\{[^{}]*\}|\\[A-Za-z]+|\\\\|\\[,{}%]|(?!(?<=[(\[{])\d{1,3}(?:,\d{3})+\s*\\?[)\]}])\d{1,3}(?:,\d{3})+(?!\d)|\d+(?:\.\d+)?|[A-Za-z]|\s+|.")
RAW = re.compile(r"\\(?:text|pt|mathrm)\{([^{}]*)\}")


class Node(NamedTuple):
    """kind: ord 글자 · bin 더하기꼴 · rel 관계 · open/close 괄호 · bar 세로줄 · punct 쉼표 · op log·sin · big ∑·lim · int ∫.
    tall: 분수처럼 높은 것. prime: 닫는 괄호 뒤의 ′."""
    kind: str
    html: str
    tall: bool = False
    sub: str = ""
    sup: str = ""
    prime: str = ""




class Reader:
    def __init__(self, text: str) -> None:
        self.tokens = [DIRECT.get(t, t) for t in (g.replace("{,}", ",") for g in TOKEN.findall(text)) if not t.isspace()]
        if any(HANGUL.search(t) and not RAW.fullmatch(t) for t in self.tokens):
            raise ValueError("수식 속 한글은 \\text{…}로")
        self.at = 0

    def peek(self) -> str | None:
        return self.tokens[self.at] if self.at < len(self.tokens) else None

    def take(self) -> str:
        if self.at >= len(self.tokens):
            raise ValueError("수식이 덜 끝남(뒤에 올 것이 없음)")
        self.at += 1
        return self.tokens[self.at - 1]

    def put_back(self, token: str) -> None:
        self.tokens = [*self.tokens[:self.at], token, *self.tokens[self.at:]]


# ---------------------------------------------------------------- 조각 그리기

def row(body: str) -> str:
    return f"<mrow>{body}</mrow>"


def letter(ch: str) -> str:
    return f"<mi>{esc(ch)}</mi>"


def operator(sign: str, extra: str = "") -> str:
    return f"<mo{extra}>{esc(sign)}</mo>"


def fence(sign: str, tall: bool) -> str:
    """괄호·절댓값. tall이면 안의 높이에 맞춰 늘어난다."""
    return operator(sign, f' fence="true" lspace="0" rspace="0" stretchy="{"true" if tall else "false"}"')


def fraction(top: str, bottom: str, line: bool = True) -> str:
    thin = "" if line else ' linethickness="0"'
    return f"<mfrac{thin}>{row(top)}{row(bottom)}</mfrac>"


def root(body: Node, index: str = "") -> str:
    return f"<mroot>{row(body.html)}{row(index)}</mroot>" if index else f"<msqrt>{body.html}</msqrt>"


def overline(body: str) -> str:
    return f'<mover>{row(body)}<mo stretchy="true">‾</mo></mover>'


def vector(body: str) -> str:
    return f'<mover accent="true">{row(body)}<mo stretchy="false">→</mo></mover>'


def scripted(base: str, sub: str, sup: str, under: bool = False) -> str:
    """첨자. under: ∑·lim처럼 위아래에 놓는다."""
    if not sub and not sup:
        return base
    both, low, high = ("munderover", "munder", "mover") if under else ("msubsup", "msub", "msup")
    base = base or "<mrow></mrow>"
    if sub and sup:
        return f"<{both}>{base}{row(sub)}{row(sup)}</{both}>"
    return f"<{low}>{base}{row(sub)}</{low}>" if sub else f"<{high}>{base}{row(sup)}</{high}>"


def cases(rows: list[list[str]]) -> str:
    if any(len(r) > 2 for r in rows):
        raise ValueError("조각 함수의 한 줄은 '식 & 조건' 두 칸까지")
    cells = "".join("<mtr>" + "".join(f"<mtd>{c}</mtd>" for c in [*r, ""][:2]) + "</mtr>" for r in rows)
    return (f'<mrow><mo fence="true" form="prefix" stretchy="true" rspace="0.2em">{{</mo>'
            f'<mtable columnalign="left" style="text-align: left">{cells}</mtable></mrow>')


# ---------------------------------------------------------------- 읽기

def group(r: Reader, split_number: bool = False) -> Node:
    """{…} 묶음 하나 또는 조각 하나. split_number: \\frac12처럼 붙은 수는 한 자리씩."""
    if r.peek() == "{":
        r.take()
        return sequence(r, "}")
    token = r.take()
    if split_number and token.isdigit() and len(token) > 1:
        r.put_back(token[1:])
        token = token[0]
    if token in ("}", "^", "_"):
        raise ValueError(f"수식이 덜 끝남: '{token}' 앞")
    return element(r, token)


def bracket_arg(r: Reader) -> str:
    """\\sqrt[3]의 [3]."""
    if r.peek() != "[":
        return ""
    r.take()
    return sequence(r, "]").html


def command(r: Reader, token: str) -> Node:
    name = token[1:]
    raw = RAW.fullmatch(token)
    if raw:
        return Node("ord", f"<mtext>{esc(raw.group(1))}</mtext>" if name.startswith("text") else f'<mi mathvariant="normal">{esc(raw.group(1))}</mi>')
    if name in ("frac", "dfrac"):
        return Node("ord", fraction(group(r, True).html, group(r, True).html), True)
    if name == "binom":
        return Node("ord", row(fence("(", True) + fraction(group(r, True).html, group(r, True).html, False) + fence(")", True)), True)
    if name == "sqrt":
        index = bracket_arg(r)
        body = group(r)
        return Node("ord", root(body, index), body.tall)
    if name == "abs":
        body = group(r)
        return Node("ord", row(fence("|", body.tall) + body.html + fence("|", body.tall)), body.tall)
    if name in ("overline", "bar"):
        return Node("ord", overline(group(r).html))
    if name == "vec":
        return Node("ord", vector(group(r).html))
    if name in WORDS:
        return Node("op", f"<mi>{name}</mi>")
    if name == "lim":
        return Node("big", "<mi>lim</mi>")
    if name == "sum":
        return Node("big", '<mo movablelimits="false">∑</mo>')
    if name == "int":
        return Node("int", "<mo>∫</mo>", True)
    if name in GREEK:
        return Node("ord", letter(GREEK[name]))
    raise ValueError(f"모르는 수식 명령: {token}")


def element(r: Reader, token: str) -> Node:
    if token in RELATION:
        return Node("rel", RELATION[token])
    if token in BINARY:
        return Node("bin", BINARY[token])
    if token in SIGN:
        return Node("space", SIGN[token]) if token in SPACES else Node("ord", f'<mi mathvariant="normal">{SIGN[token]}</mi>')
    if token in OPEN:
        return Node("open", OPEN[token])
    if token in CLOSE:
        return Node("close", CLOSE[token])
    if token == "|":
        return Node("bar", "|")
    if token == ",":
        return Node("punct", ",")
    if token == "{":
        return sequence(r, "}")
    if token == "}":
        raise ValueError("짝이 없는 }")
    if token == "\\begin":
        return environment(r)
    if token.startswith("\\"):
        return command(r, token)
    if token.isalpha() and token.isascii():
        return Node("ord", letter(token))
    if token in FORBIDDEN:
        raise ValueError(f"수식에 쓸 수 없는 글자: {token}")
    return Node("ord", f"<mn>{esc(token)}</mn>" if token[0].isdigit() else f"<mtext>{esc(token)}</mtext>")


def env_name(r: Reader) -> str:
    """\\begin·\\end 뒤의 {이름}."""
    if r.take() != "{":
        raise ValueError("\\begin과 \\end 뒤에는 {이름}")
    name = ""
    while r.peek() not in ("}", None):
        name += r.take()
    r.take()
    return name


def environment(r: Reader) -> Node:
    name = env_name(r)
    if name != "cases":
        raise ValueError(f"모르는 수식 묶음: {name}")
    rows: list[list[str]] = [[]]
    while True:
        body, stop = until(r, {"&", "\\\\", "\\end"})
        rows[-1] = [*rows[-1], body.html]
        if stop == "\\\\":
            rows = [*rows, []]
        if stop == "\\end":
            break
    if (end := env_name(r)) != name:
        raise ValueError(f"\\begin{{{name}}}을 \\end{{{end}}}로 닫음")
    return Node("ord", cases(rows), True)


def until(r: Reader, stops: set[str]) -> tuple[Node, str]:
    nodes: list[Node] = []
    while r.peek() is not None:
        token = r.take()
        if token in stops:
            return join(nodes), token
        nodes = step(r, nodes, token)
    raise ValueError("수식 묶음이 닫히지 않음")


def step(r: Reader, nodes: list[Node], token: str) -> list[Node]:
    """조각 하나를 더 읽는다. ^ _ 는 앞 조각에 붙이고, 앞이 없으면 빈 조각에(왼쪽 첨자 _nC_r)."""
    if token in IGNORED:
        return nodes
    if token == PRIME:
        if not nodes:
            raise ValueError("프라임 앞에 글자가 없음")
        last, mark = nodes[-1], operator("′", ' lspace="0.04em" rspace="0"')          # 글꼴의 프라임은 이미 높이 놓인 꼴
        if last.kind in ("close", "bar"):
            return [*nodes[:-1], last._replace(prime=last.prime + mark)]
        return [*nodes[:-1], last._replace(html=row(last.html + mark))]
    if token not in ("^", "_"):
        return [*nodes, element(r, token)]
    mark = group(r).html
    attach = nodes and nodes[-1].kind in ("ord", "close", "op", "big", "int", "bar")
    base = nodes[-1] if attach else Node("ord", "")
    rest = nodes[:-1] if attach else nodes
    if base.sub if token == "_" else base.sup:
        raise ValueError(f"'{token}'가 같은 글자에 두 번(왼쪽 첨자는 {{}}_nC_r)")
    tall = base.tall or base.kind == "big"
    return [*rest, base._replace(sub=mark, tall=tall) if token == "_" else base._replace(sup=mark, tall=tall)]


def sequence(r: Reader, end: str | None) -> Node:
    if end is not None:
        return until(r, {end})[0]
    nodes: list[Node] = []
    while r.peek() is not None:
        nodes = step(r, nodes, r.take())
    return join(nodes)


# ---------------------------------------------------------------- 잇기(띄움과 괄호 크기)

def bar_kinds(at: list[int], nodes: list[Node]) -> dict[int, str]:
    """같은 괄호 안의 | 들: 둘씩 여닫고, 하나뿐이면 조건의 세로줄."""
    if len(at) == 1:
        n = nodes[at[0]]
        if n.sub or n.sup or n.prime:
            raise ValueError("| 하나에 첨자를 붙일 수 없음([F(x)]_0^1 꼴로)")
        return {at[0]: "rel"}
    if len(at) % 2:
        raise ValueError("| 의 짝이 안 맞음(절댓값은 \\abs, 조건은 \\mid)")
    if any(b - a == 1 for a, b in zip(at[::2], at[1::2])):
        raise ValueError("겹친 절댓값은 \\abs{…}로")
    if any(nodes[k].sub or nodes[k].sup or nodes[k].prime for k in at[::2]):
        raise ValueError("여는 | 에는 첨자를 붙일 수 없음")
    return {k: "open" if j % 2 == 0 else "close" for j, k in enumerate(at)}


def with_bars(nodes: list[Node]) -> list[Node]:
    """| 를 괄호 깊이마다 여는 것과 닫는 것(하나뿐이면 조건의 세로줄)으로."""
    kinds: dict[int, str] = {}
    levels: list[list[int]] = [[]]
    for k, n in enumerate(nodes):
        if n.kind == "open":
            levels = [*levels, []]
        elif n.kind == "close" and len(levels) > 1:
            kinds, levels = {**kinds, **bar_kinds(levels[-1], nodes)}, levels[:-1]
        elif n.kind == "bar":
            levels = [*levels[:-1], [*levels[-1], k]]
    for level in levels:
        kinds = {**kinds, **bar_kinds(level, nodes)}
    return [n._replace(kind=kinds[k]) if k in kinds else n for k, n in enumerate(nodes)]


def is_unary(nodes: list[Node], k: int) -> bool:
    return k == 0 or nodes[k - 1].kind in ("open", "punct", "rel", "bin", "op", "big", "int", "space")


def draw(nodes: list[Node], k: int) -> str:
    """괄호가 아닌 조각 하나. 띄움은 수학 글꼴의 규칙에 맡기고, 음의 부호와 함수 이름만 알려 준다."""
    n = nodes[k]
    after = nodes[k + 1].kind if k + 1 < len(nodes) else ""
    if n.kind == "rel":
        return operator(n.html)
    if n.kind == "bin":
        lone = is_unary(nodes, k) or not after
        return operator(n.html, ' form="prefix" lspace="0" rspace="0"' if lone else ' form="infix"')
    if n.kind == "punct":
        return operator(n.html, ' separator="true" lspace="0" rspace="0.25em"')
    body = scripted(n.html, n.sub, n.sup, n.kind == "big")
    if n.kind in ("op", "big"):
        before = '<mspace width="0.16em"></mspace>' if n.kind == "op" and k and nodes[k - 1].kind in ("ord", "close") else ""
        return before + body + ("" if n.kind == "op" and after == "open" else '<mspace width="0.16em"></mspace>')
    return body


def join(nodes: list[Node]) -> Node:
    """조각을 잇는다. 괄호는 짝끼리 한 묶음이 되어 안의 높이에 맞춰 늘어나고, 닫는 괄호의 첨자는 묶음에 붙는다."""
    listed = with_bars(nodes)
    frames: list[tuple[str, list[str], bool]] = [("", [], False)]          # (여는 괄호, 조각들, 높은 것이 있나)
    for k, n in enumerate(listed):
        if n.kind == "open":
            frames = [*frames, (n.html, [], False)]
            continue
        if n.kind == "close" and len(frames) > 1:
            sign, parts, tall = frames[-1]
            inner = row(fence(sign, tall) + "".join(parts) + fence(n.html, tall))
            body = scripted(row(inner + n.prime) if n.prime else inner, n.sub, n.sup)
            frames = frames[:-1]
        else:
            tall = n.tall
            body = scripted(row(fence(n.html, False) + n.prime), n.sub, n.sup) if n.kind == "close" else draw(listed, k)
        outer, parts, was = frames[-1]
        frames = [*frames[:-1], (outer, [*parts, body], was or tall)]
    while len(frames) > 1:                                                # 짝 없는 여는 괄호
        sign, parts, tall = frames[-1]
        outer, before, was = frames[-2]
        frames = [*frames[:-2], (outer, [*before, fence(sign, False), *parts], was or tall)]
    return Node("ord", row("".join(frames[0][1])), frames[0][2])


def tex(source: str) -> str:
    """수식 하나 → HTML(줄이 갈라지지 않는 한 덩이)."""
    try:
        node = sequence(Reader(source), None)
    except ValueError as e:
        raise ValueError(f"{e} — 수식: {source}") from e
    roomy = "; display: inline-block math; margin: .3em 0" if node.tall else ""          # 분수가 든 식은 위아래 줄과 닿지 않게
    return f'<math displaystyle="true" data-tex="{esc(source)}" style="font-family: {FONT}; white-space: nowrap{roomy}">{node.html}</math>'


def tail(text: str) -> str:
    """수식 바로 뒤에 붙은 글자(띄어쓰기 전까지)."""
    return re.match(r"[^\s_]*", text).group(0)


def mixed(text: str) -> str:
    """글 속 $…$를 수식으로. 빈칸 ____는 쓰는 줄로. 수식에 붙은 조사는 같은 줄에 둔다."""
    parts = str(text).split("$")
    if len(parts) % 2 == 0:
        raise ValueError(f"$ 짝이 안 맞음: {text}")
    out = ""
    for k, p in enumerate(parts):
        if k % 2 == 0:
            out += esc(p[len(tail(p)):] if k else p)
        else:                                             # 수식에 바로 붙은 조사·쉼표는 같은 줄에
            out += f'<span style="white-space: nowrap">{tex(p)}{esc(tail(parts[k + 1]))}</span>'
    out = re.sub(r"____ (?=[가-힣,.)])", "____", out)              # 빈칸 뒤 조사·쉼표는 붙인다
    return out.replace("____", '<span style="display: inline-block; width: 84px; border-bottom: 1px solid currentColor"></span>')
