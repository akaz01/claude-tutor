"""쪽 나무(extract.py) → 한글 문단·표·수식·글상자 XML. 글자는 모두 한글에서 고칠 수 있는 글자로 들어간다."""
from __future__ import annotations

import itertools
from html import escape
from pathlib import Path
from typing import Any, NamedTuple

from styles import BASE_FILL, NO_EDGE, Char, Para, Styles, edge, face_of, u
from texeq import script

Node = dict[str, Any]
ALIGN = {"center": "CENTER", "-webkit-center": "CENTER", "right": "RIGHT", "end": "RIGHT", "justify": "JUSTIFY"}
EMPTY_BD = [None, None, None, None]
TINY = 100                                       # 표가 든 문단·빈 칸의 글자 크기(1pt)
GLOSS_ROWS = (12, 20, 13)                        # 영어 문장 한 줄: 위 성분, 글, 아래 뜻의 높이(px)
SPACE_EM = {"맑은 고딕": 0.28, "함초롬바탕": 0.3, "Times New Roman": 0.25}          # 빈칸 하나의 너비(글자 크기에 대한 비)
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
POS = ('<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" vertRelTo="PARA" horzRelTo="PARA" '
       'vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>')
NO_MARGIN = '<hp:outMargin left="0" right="0" top="0" bottom="0"/>'
MATRIX = "".join(f'<hc:{t} e1="1" e2="0" e3="0" e4="0" e5="1" e6="0"/>' for t in ("transMatrix", "scaMatrix", "rotMatrix"))
ENDS = 'endCap="FLAT" headStyle="NORMAL" tailStyle="NORMAL" headfill="1" tailfill="1" headSz="MEDIUM_MEDIUM" tailSz="MEDIUM_MEDIUM" outlineStyle="NORMAL" alpha="0"'
SPREAD = 10                                      # 제목의 벌린 자간으로 볼 너비(글자 크기의 %)
THICK = 10                                       # 왼쪽 선이 이보다 두꺼운 가는 상자는 두 색 띠(px)
NEAR = 4                                         # 위아래 여백 차이가 이보다 작으면 가운데로 본다(px)
ZERO = (0.0, 0.0, 0.0, 0.0)


class Cell(NamedTuple):
    c: int
    r: int
    cs: int
    rs: int
    fill: int
    pad: tuple[float, float, float, float]       # 위·오른·아래·왼 안쪽 여백(px)
    valign: str
    content: str
    fit: bool = False                            # 줄을 바꾸지 않는 칸(한 줄로 입력)


def boxed(n: Node) -> bool:
    return bool(n["bg"] and n["bg"] != "#FFFFFF") or any(n["bd"])


def bottom(n: Node) -> float:
    return n["y"] + n["h"]


def bare(n: Node) -> Node:
    """테두리와 바탕을 뗀 것."""
    return {**n, "bd": EMPTY_BD, "bg": None}


def flat(nodes: list[Node]) -> list[Node]:
    """바탕도 테두리도 없는 묶음은 풀어 차례로 늘어놓는다."""
    return [x for n in nodes for x in (flat(n["kids"]) if n["k"] == "stack" and not boxed(n) else [n])]


def half(n: Node) -> float:
    """줄 높이에서 글자 위에 남는 절반(한글은 이 자리를 모두 글자 아래에 둔다)."""
    return max(0.0, (n["lh"] - n["fs"]) / 2) if n.get("fs") and n["lh"] else 0.0


def content_box(n: Node) -> tuple[float, float]:
    """보이는 글·그림의 위와 아래(칸 안 세로 자리를 정할 때)."""
    if n["k"] == "text":
        return n["y"] + n["pad"][0], bottom(n) - n["pad"][2]
    if n["k"] in ("pic", "float", "rule", "gloss") or boxed(n) or not n.get("kids"):
        return n["y"], bottom(n)
    spans = [content_box(x) for x in n["kids"]]
    return min(a for a, _ in spans), max(b for _, b in spans)


class Emitter:
    def __init__(self, styles: Styles) -> None:
        self.styles = styles
        self.ids = itertools.count(1)
        self.v = self.f = 1.0                    # 세로 간격·줄 높이와 글자 크기를 줄이는 배율(한 쪽에 맞출 때)
        self.pictures: list[tuple[str, Path]] = []
        self.files: dict[str, str] = {}

    # ------------------------------------------------------------ 작은 것
    def vu(self, px: float) -> int:
        return u(px * self.v)

    def tiny(self) -> int:
        return self.styles.char(Char(TINY, False, False, "#000000", face_of("")))

    def char(self, r: Node, **more: Any) -> int:
        size = r["s"] * (1.45 if r.get("v") else 1) * self.f
        under = r["u"][0] if r.get("u") else None
        wide = -100 * (r.get("ls") or 0) / (r["s"] or 1)          # 자간: 줄인 것은 그대로, 넓힌 것은 눈에 띄게 벌린 제목만
        squeeze = max(-50, min(20, round(wide))) if wide > 0 or wide < -SPREAD else 0
        key = Char(max(100, round(u(size) / 5) * 5), bool(r.get("b")), bool(r.get("i")), r.get("c") or "#000000", face_of(r.get("f", "")),
                   r.get("sh"), under, bool(r.get("bx")), r.get("v"), squeeze)
        return self.styles.char(key._replace(**more))

    def para(self, align: str = "LEFT", line: float = 0, left: float = 0, right: float = 0, indent: float = 0, prev: float = 0, next: float = 0, word: bool = True) -> int:
        return self.styles.para(Para(align, self.vu(line), u(left), u(right), u(indent), self.vu(prev), self.vu(next), word))

    def p(self, runs: str, para: int) -> str:
        return f'<hp:p id="{next(self.ids)}" paraPrIDRef="{para}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">{runs}</hp:p>'

    def empty(self) -> str:
        return self.p(f'<hp:run charPrIDRef="{self.tiny()}"><hp:t/></hp:run>', self.para())

    def holder(self, obj: str, left: float = 0, prev: float = 0) -> str:
        """표·그림 하나가 든 문단."""
        return self.p(f'<hp:run charPrIDRef="{self.tiny()}">{obj}<hp:t/></hp:run>', self.para(left=left, prev=prev))

    # ------------------------------------------------------------ 글
    def run(self, r: Node) -> str:
        if "br" in r:
            return f'<hp:run charPrIDRef="{self.tiny()}"><hp:t><hp:lineBreak/></hp:t></hp:run>'
        if "tex" in r:
            return f'<hp:run charPrIDRef="{self.char(r)}">{self.equation(r)}<hp:t/></hp:run>'
        if "blank" in r:
            n = max(2, round(r["blank"] / ((r["s"] or 1) * SPACE_EM[face_of(r.get("f", "")).name])))
            return f'<hp:run charPrIDRef="{self.char(r, under=r.get("c") or "#000000")}"><hp:t>{" " * n}</hp:t></hp:run>'
        if "ring" in r:
            return self.ring(r)
        if "auto" in r:                          # 꼬리말의 쪽 번호: auto는 번호가 있는 자리
            a, b = r["auto"]
            number = '<hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar="" supscript="0"/>'
            return (f'<hp:run charPrIDRef="{self.char(r)}"><hp:t>{escape(r["t"][:a], quote=False)}</hp:t><hp:ctrl><hp:autoNum num="1" numType="PAGE">{number}</hp:autoNum></hp:ctrl>'
                    f'<hp:t>{escape(r["t"][b:], quote=False)}</hp:t></hp:run>')
        return f'<hp:run charPrIDRef="{self.char(r)}"><hp:t>{escape(r["t"], quote=False)}</hp:t></hp:run>'

    def ring(self, r: Node) -> str:
        """동그라미 안의 글자: 수는 ①, 나머지는 글자 겹침."""
        if r["ring"].isdigit() and 1 <= int(r["ring"]) <= len(CIRCLED):
            big = {**r, "s": r["s"] + 2, "b": False}
            return f'<hp:run charPrIDRef="{self.char(big)}"><hp:t>{CIRCLED[int(r["ring"]) - 1]}</hp:t></hp:run>'
        big = {**r, "s": r["s"] + 3.5}
        marks = '<hp:charPr prIDRef="4294967295"/>' * 10
        return (f'<hp:run charPrIDRef="{self.char(big)}"><hp:compose circleType="SHAPE_CIRCLE" charSz="-3" composeType="SPREAD" charPrCnt="10" '
                f'composeText="{escape(r["ring"])}">{marks}</hp:compose><hp:t/></hp:run>')

    def equation(self, r: Node) -> str:
        base = max(400, round(u(r["s"] * self.f) / 10) * 10)
        w, h = u(r["w"] * self.f) + 60, u(r["h"] * self.f)
        source = f"bold {{{script(r['tex'])}}}" if r.get("b") else script(r["tex"])
        return (f'<hp:equation id="{next(self.ids)}" zOrder="0" numberingType="EQUATION" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" '
                f'version="Equation Version 60" baseLine="66" textColor="{r.get("c") or "#000000"}" baseUnit="{base}" lineMode="CHAR" font="HancomEQN">'
                f'<hp:sz width="{w}" widthRelTo="ABSOLUTE" height="{h}" heightRelTo="ABSOLUTE" protect="0"/>{POS}'
                f'<hp:outMargin left="28" right="28" top="0" bottom="0"/><hp:shapeComment>수식입니다.</hp:shapeComment><hp:script>{escape(source, quote=False)}</hp:script></hp:equation>')

    def text(self, n: Node, left: float = 0, right: float = 0, prev: float = 0, next: float = 0, align: str = "") -> str:
        hang = min(0.0, n.get("indent", 0))      # 내어쓰기: 한글의 왼쪽 여백은 첫 줄의 자리
        left = max(0.0, left + hang)
        runs = "".join(self.run(r) for r in n["runs"]) or f'<hp:run charPrIDRef="{self.tiny()}"><hp:t/></hp:run>'
        return self.p(runs, self.para(align or ALIGN.get(n["align"], "LEFT"), n["lh"], left, right, n.get("indent", 0), prev, next, n["brk"] == "keep-all"))

    # ------------------------------------------------------------ 표
    def fill(self, bg: str | None, bd: list) -> int:
        """바탕과 테두리(화면 차례: 위·오른·아래·왼)."""
        top, right, low, left = (edge(x) for x in bd)
        if not bg and all(e == NO_EDGE for e in (top, right, low, left)):
            return BASE_FILL
        return self.styles.fill((bg, (left, right, top, low)))

    def table(self, cols: list[float], rows: list[float], cells: list[Cell]) -> str:
        widths, heights = [max(1, u(c)) for c in cols], [max(1, self.vu(h)) for h in rows]
        spots = [(c.r + i, c.c + j) for c in cells for i in range(c.rs) for j in range(c.cs)]
        taken = set(spots)
        if len(taken) < len(spots):
            raise ValueError("표의 칸이 겹침(칸 안의 글이 옆 칸까지 넘쳤는지 확인)")
        blank = [Cell(c, r, 1, 1, BASE_FILL, ZERO, "CENTER", self.empty()) for r in range(len(rows)) for c in range(len(cols)) if (r, c) not in taken]
        trs = ""
        for r in range(len(rows)):
            line = sorted((x for x in [*cells, *blank] if x.r == r), key=lambda x: x.c)
            trs += "<hp:tr>" + "".join(self.cell(x, sum(widths[x.c:x.c + x.cs]), sum(heights[x.r:x.r + x.rs])) for x in line) + "</hp:tr>"
        return (f'<hp:tbl id="{next(self.ids)}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" '
                f'pageBreak="CELL" repeatHeader="0" rowCnt="{len(rows)}" colCnt="{len(cols)}" cellSpacing="0" borderFillIDRef="{BASE_FILL}" noAdjust="0">'
                f'<hp:sz width="{sum(widths)}" widthRelTo="ABSOLUTE" height="{sum(heights)}" heightRelTo="ABSOLUTE" protect="0"/>{POS}{NO_MARGIN}'
                f'<hp:inMargin left="0" right="0" top="0" bottom="0"/>{trs}</hp:tbl>')

    def cell(self, c: Cell, w: int, h: int) -> str:
        top, right, low, left = (max(0.0, x) for x in c.pad)
        return (f'<hp:tc name="" header="0" hasMargin="1" protect="0" editable="0" dirty="0" borderFillIDRef="{c.fill}"><hp:subList id="" textDirection="HORIZONTAL" '
                f'lineWrap="{"SQUEEZE" if c.fit else "BREAK"}" vertAlign="{c.valign}" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">{c.content}</hp:subList>'
                f'<hp:cellAddr colAddr="{c.c}" rowAddr="{c.r}"/><hp:cellSpan colSpan="{c.cs}" rowSpan="{c.rs}"/><hp:cellSz width="{w}" height="{h}"/>'
                f'<hp:cellMargin left="{u(left)}" right="{u(right)}" top="{self.vu(top)}" bottom="{self.vu(low)}"/></hp:tc>')

    # ------------------------------------------------------------ 쌓기
    def flow(self, nodes: list[Node], x: float, w: float, y: float) -> str:
        """세로로 쌓인 것들을 문단으로. x·w: 놓일 자리, y: 지금까지 쓴 곳."""
        out = ""
        for n in flat(nodes):
            made = self.block(n, x, w, max(0.0, n["y"] - y))
            if made:                             # 빈 자리(풀이 자리)는 다음 것의 위 간격이 된다
                out, y = out + made, max(y, bottom(n)) + (half(n) if n["k"] == "text" and not boxed(n) else 0)
        return out or self.empty()

    def block(self, n: Node, x: float, w: float, gap: float) -> str:
        left, right = max(0.0, n["x"] - x), max(0.0, x + w - n["x"] - n["w"])
        if n["k"] == "text" and not boxed(n):
            left, right = self.loosened(n, left, right)
            return self.text(n, left + n["pad"][3], right + n["pad"][1], gap + n["pad"][0] + half(n), n["pad"][2])
        if n["k"] == "text" and n.get("round"):
            mark = {**n["runs"][0], "ring": n["runs"][0].get("t", ""), "s": n["w"] * 0.62}
            return self.text({**n, "runs": [mark], "lh": 0}, left, right, gap)
        if n["k"] == "gloss":
            return self.gloss(n, left, gap)
        if n["k"] == "pic":
            return self.holder(self.picture(n), left, gap)
        if n["k"] == "float":
            return self.float(n, left, gap)
        if n["k"] == "rule" and not boxed(n):
            return ""
        if n["k"] == "rule" and n["bd"][3] and n["bd"][3][0] > THICK:          # 두 색 띠
            return self.band(n, left, gap)
        return self.holder(self.object(n), left, gap)

    @staticmethod
    def loosened(n: Node, left: float, right: float) -> tuple[float, float]:
        """글자만큼만 잡힌 칸은 옆의 빈 자리까지 넓힌다(글꼴이 달라도 줄이 꺾이지 않게)."""
        kind = ALIGN.get(n["align"], "LEFT")
        if kind == "CENTER" and abs(left - right) < NEAR:
            return 0.0, 0.0
        if kind == "RIGHT":
            return 0.0, right
        one = n["h"] - n["pad"][0] - n["pad"][2] <= n["lh"] * 1.5
        return (left, 0.0) if kind == "LEFT" and one else (left, right)

    def object(self, n: Node) -> str:
        """표로 만드는 것: 상자, 격자, 가로줄, 바탕 있는 글."""
        if n["k"] in ("rule", "text"):
            return self.table([n["w"]], [max(n["h"], 1)], [self.filled(n, 0, 0, n["h"])])
        if n["k"] in ("grid", "row") and not n["bg"] and not n["bd"][1] and not n["bd"][3]:          # 위아래 선만 있는 것은 표의 첫 줄·끝줄 선으로
            return self.grid(n) if n["k"] == "grid" else self.row(n)
        return self.box(n, flat(n["kids"]) if n["k"] == "stack" else [self.inner(n)])

    @staticmethod
    def inner(n: Node) -> Node:
        """상자 안쪽만(바탕·테두리·여백을 뗀 것)."""
        t, r, b, left = n["pad"]
        return {**bare(n), "pad": [0, 0, 0, 0], "x": n["x"] + left, "w": n["w"] - left - r, "y": n["y"] + t, "h": n["h"] - t - b}

    def box(self, n: Node, kids: list[Node]) -> str:
        """테두리·바탕이 있는 상자: 안의 것마다 한 줄. 너비를 꽉 채운 바탕 띠는 줄의 바탕이 된다."""
        cells, heights, y = [], [], n["y"]
        for k, kid in enumerate(kids):
            last = k == len(kids) - 1
            end = bottom(n) if last else bottom(kid)
            gap = max(0.0, kid["y"] - y)
            bd = [n["bd"][0] if k == 0 else None, n["bd"][1], n["bd"][2] if last else None, n["bd"][3]]
            wide = kid["w"] >= n["w"] - 4
            if wide and kid["bg"] and not any(kid["bd"]) and gap <= NEAR:          # 띠(띠 사이의 흰 틈은 흰 선으로)
                bd = [[2, "solid", "#FFFFFF"] if k and gap > 1 else bd[0], *bd[1:]]
                cells.append(self.filled({**kid, "h": end - kid["y"]}, 0, k, end - kid["y"], bd=bd))
                heights.append(end - y)
            else:
                if k and wide and kid["bd"][0] and not any(kid["bd"][1:]):          # 위에만 선이 있는 영역
                    bd, kid = [kid["bd"][0], *bd[1:]], {**kid, "bd": EMPTY_BD}
                body = self.flow([self.inner(kid) if kid["k"] == "stack" and not boxed(kid) else kid], n["x"], n["w"], kid["y"])
                low = end - bottom(kid) + (kid["pad"][2] if kid["k"] == "stack" and not boxed(kid) else 0)
                cells.append(Cell(0, k, 1, 1, self.fill(n["bg"], bd), (gap, 0.0, low, 0.0), "TOP", body))
                heights.append(end - y)
            y = end
        return self.table([n["w"]], heights, cells)

    def filled(self, n: Node, c: int, r: int, height: float, cs: int = 1, rs: int = 1, offset: tuple[float, float] = (0.0, 0.0), bd: list | None = None) -> Cell:
        """한 칸. height: 칸 높이, offset: 칸 왼쪽 위에서 떨어진 거리(여백으로 바꾼다)."""
        dx, dy = offset
        fill = self.fill(n["bg"], bd or n["bd"])
        if n["k"] == "rule":
            if n["bg"] and n["w"] <= 2 and not any(n["bd"]):          # 세로줄
                fill = self.fill(None, [None, None, None, [n["w"], "solid", n["bg"]]])
            return Cell(c, r, cs, rs, fill, (0.0, 0.0, 0.0, dx), "CENTER", self.empty())
        a, b = content_box(n)
        top, low = a - n["y"] + dy, height - (b - n["y"]) - dy
        middle = abs(top - low) < NEAR and (top > 1 or bool(n.get("mid")))          # 칸을 꽉 채운 글은 위부터(이웃 칸과 첫 줄이 맞는다)
        if n["k"] == "text":
            _, right, _, left = n["pad"]
            if n.get("round"):
                return Cell(c, r, cs, rs, BASE_FILL, (0.0 if middle else top, 0.0, 0.0, 0.0), "CENTER" if middle else "TOP", self.block(n, n["x"], n["w"], 0))
            return Cell(c, r, cs, rs, fill, (0.0 if middle else top + half(n), right, 0.0, left + dx), "CENTER" if middle else "TOP", self.text(n), bool(n.get("fit")))
        kids = flat(n["kids"]) if n["k"] == "stack" else [self.inner(n) if boxed(n) else n]
        body = self.flow(kids, n["x"], n["w"], min(k["y"] for k in kids))
        start = min(k["y"] for k in kids) - n["y"] + dy
        return Cell(c, r, cs, rs, fill, (0.0 if middle else start, 0.0, 0.0, dx), "CENTER" if middle else "TOP", body)

    def grid(self, n: Node) -> str:
        """격자 → 표. 사이 간격은 빈 칸(칸에 바탕·선이 있을 때)이나 높이로."""
        gx, gy = n["gapx"], n["gapy"]
        split = gy >= 1 and any(boxed(k) or k["bg"] for k in n["kids"])
        cols = [w for k, c in enumerate(n["cols"]) for w in ([gx] if k and gx > 0 else []) + [c]]
        count = len(n["rows"])
        rows = ([h for k, r in enumerate(n["rows"]) for h in ([gy] if k else []) + [r]] if split else
                [r + (gy if k < count - 1 else 0) for k, r in enumerate(n["rows"])])
        step, rstep = 2 if gx > 0 else 1, 2 if split else 1
        starts = [0.0, *itertools.accumulate(r + gy for r in n["rows"])]
        top, low = n["pad"][0], n["pad"][2]
        rows = [r + (top if k == 0 else 0) + (low if k == len(rows) - 1 else 0) for k, r in enumerate(rows)]
        line = n["bd"][0][0] if n["bd"][0] else 0
        cells = []
        for kid in n["kids"]:
            c, r = kid["c"] * step, kid["r"] * rstep
            cs, rs = (kid["cs"] - 1) * step + 1, (kid["rs"] - 1) * rstep + 1
            at = (kid["x"] - n["x"] - n["pad"][3] - sum(cols[:c]), kid["y"] - n["y"] - line - (starts[kid["r"]] + top if kid["r"] else 0))
            cells.append(self.filled(kid, c, r, sum(rows[r:r + rs]), cs, rs, at, self.framed(n, kid["bd"], r == 0, r + rs == len(rows))))
        if n.get("vrule") and gx > 0:            # 두 단 사이의 세로줄: 사이 칸을 둘로 나눈 왼쪽 칸의 오른선
            cols = [cols[0], gx / 2, gx / 2, *cols[2:]]
            cells = [c._replace(c=c.c + 1) if c.c >= 2 else c for c in cells]
            line = self.fill(None, [None, n["vrule"], None, None])
            cells += [Cell(1, r, 1, 1, line, ZERO, "TOP", self.empty()) for r in range(len(rows))]
        if n["pad"][3] > 1:
            cols, cells = [n["pad"][3], *cols], [c._replace(c=c.c + 1) for c in cells]
        return self.table(cols, rows, self.with_lines(n, cells, len(cols), len(rows)))

    @staticmethod
    def framed(n: Node, bd: list, first: bool, last: bool) -> list:
        """칸의 선에 바깥 틀의 윗선·아랫선을 더한다."""
        return [(n["bd"][0] if first else None) or bd[0], bd[1], (n["bd"][2] if last else None) or bd[2], bd[3]]

    def with_lines(self, n: Node, cells: list[Cell], cols: int, rows: int) -> list[Cell]:
        """틀의 윗선·아랫선이 빈 칸에서도 이어지게 첫 줄·끝줄의 빈 칸을 채운다."""
        if not n["bd"][0] and not n["bd"][2]:
            return cells
        taken = {(c.r + i, c.c + j) for c in cells for i in range(c.rs) for j in range(c.cs)}
        extra = [Cell(c, r, 1, 1, self.fill(None, self.framed(n, EMPTY_BD, r == 0, r == rows - 1)), ZERO, "CENTER", self.empty())
                 for r in {0, rows - 1} for c in range(cols) if (r, c) not in taken]
        return [*cells, *extra]

    def row(self, n: Node) -> str:
        """가로로 늘어놓은 것 → 한 줄 표. 사이 빈 곳은 빈 칸."""
        cols: list[float] = []
        cells = []
        at = n["x"]
        for kid in sorted(n["kids"], key=lambda k: k["x"]):
            if kid["x"] - at > 0.5:
                cols.append(kid["x"] - at)
            fill = self.framed(n, EMPTY_BD, True, True)
            if boxed(kid) and kid["h"] < n["h"] - 3 or kid["k"] == "rule":          # 줄보다 낮은 막대·알약은 칸 안의 작은 표로
                body = self.holder(self.object(kid)) if boxed(kid) else self.empty()
                cells.append(Cell(len(cols), 0, 1, 1, self.fill(None, fill), ZERO, self.side(kid, n), body))
            else:
                cells.append(self.filled(kid, len(cols), 0, n["h"], offset=(0.0, kid["y"] - n["y"]), bd=self.framed(n, kid["bd"], True, True)))
            cols.append(max(1.0, kid["w"]))
            at = kid["x"] + kid["w"]
        if n["x"] + n["w"] - at > 1:
            cols.append(n["x"] + n["w"] - at)
        return self.table(cols, [n["h"]], self.with_lines(n, cells, len(cols), 1))

    @staticmethod
    def side(kid: Node, n: Node) -> str:
        top, low = kid["y"] - n["y"], bottom(n) - bottom(kid)
        return "CENTER" if abs(top - low) < NEAR else "TOP" if top < low else "BOTTOM"

    # ------------------------------------------------------------ 영어 문장, 그림, 도식
    def gloss(self, n: Node, left: float, gap: float) -> str:
        """줄마다 세 줄짜리 표: 위 성분 | 글 | 아래 뜻."""
        out, spare = "", max(0.0, n["lh"] - sum(GLOSS_ROWS))
        start, end = n["x"] + n["pad"][3], n["x"] + n["w"] - n["pad"][1]
        for k, line in enumerate(n["lines"]):
            ps = line["pieces"]
            stop = ps[-1]["x"] + ps[-1]["w"] + 4
            xs = [start, *(p["x"] for p in ps[1:]), stop, *([end] if end - stop > 4 else [])]          # 끝에 남는 자리는 빈 칸
            cols = [max(2.0, b - a) for a, b in zip(xs, xs[1:])]
            cells = []
            for c, p in enumerate(ps):
                tail = max(0.0, cols[c] - p["w"])
                for r, mark in ((0, p["gloss"]), (2, p["role"])):
                    if mark:
                        label = {"runs": [{"t": mark["t"], "b": mark["b"], "s": mark["s"], "c": mark["c"], "ls": -0.2}], "align": "center", "lh": 0, "brk": "keep-all"}
                        cells.append(Cell(c, r, 1, 1, BASE_FILL, (0.0, tail, 0.0, 0.0), "BOTTOM" if r == 0 else "TOP", self.text(label)))
                cells.append(Cell(c, 1, 1, 1, BASE_FILL, ZERO, "CENTER", self.text({"runs": p["runs"], "align": "left", "lh": 0, "brk": "keep-all"})))
            out += self.holder(self.table(cols, list(GLOSS_ROWS), cells), left + n["pad"][3], gap + n["pad"][0] + spare / 2 if k == 0 else spare)
        return out

    def picture(self, n: Node) -> str:
        path = Path(self.files[str(n["shot"])])
        name = f"image{len(self.pictures) + 1}"
        self.pictures.append((name, path))
        w, h, no = u(n["w"]), u(n["h"]), next(self.ids)
        return (f'<hp:pic id="{no}" zOrder="{no}" numberingType="PICTURE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" href="" groupLevel="0" '
                f'instid="{no}" reverse="0"><hp:offset x="0" y="0"/><hp:orgSz width="{w}" height="{h}"/><hp:curSz width="{w}" height="{h}"/><hp:flip horizontal="0" vertical="0"/>'
                f'<hp:rotationInfo angle="0" centerX="{w // 2}" centerY="{h // 2}" rotateimage="1"/><hp:renderingInfo>{MATRIX}</hp:renderingInfo>'
                f'<hc:img binaryItemIDRef="{name}" bright="0" contrast="0" effect="REAL_PIC" alpha="0"/><hp:imgRect><hc:pt0 x="0" y="0"/><hc:pt1 x="{w}" y="0"/>'
                f'<hc:pt2 x="{w}" y="{h}"/><hc:pt3 x="0" y="{h}"/></hp:imgRect><hp:imgClip left="0" right="0" top="0" bottom="0"/><hp:inMargin left="0" right="0" top="0" bottom="0"/>'
                f'<hp:imgDim dimwidth="0" dimheight="0"/><hp:effects/><hp:sz width="{w}" widthRelTo="ABSOLUTE" height="{h}" heightRelTo="ABSOLUTE" protect="0"/>'
                f'{POS}{NO_MARGIN}<hp:shapeComment>{escape(n.get("alt", ""))}</hp:shapeComment></hp:pic>')

    def float(self, n: Node, left: float, gap: float) -> str:
        """선 그림 위에 글상자를 제자리에 얹은 도식(글상자의 글은 고칠 수 있다)."""
        boxes = "".join(self.text_box(k, k["x"] - n["x"], k["y"] - n["y"] + gap) for k in n["kids"])          # 글상자 자리는 문단 위 간격까지 친다
        return self.p(f'<hp:run charPrIDRef="{self.tiny()}">{boxes}{self.picture(n["pic"])}<hp:t/></hp:run>', self.para(left=left, prev=gap))

    def text_box(self, n: Node, x: float, y: float) -> str:
        w, h, no = u(n["w"] + 4), self.vu(n["h"] + 2), next(self.ids)
        side = next((s for s in n["bd"] if s), None)
        line = (f'<hp:lineShape color="{side[2]}" width="{u(side[0])}" style="SOLID" {ENDS}/>' if side else
                f'<hp:lineShape color="#FFFFFF" width="0" style="NONE" {ENDS}/>')
        fill = f'<hc:fillBrush><hc:winBrush faceColor="{n["bg"] or "#FFFFFF"}" hatchColor="#000000" alpha="0"/></hc:fillBrush>'
        kids = flat(n["kids"]) if n["k"] == "stack" else [n]
        body = "".join(self.text({**k, "lh": 0}, align="CENTER") if k["k"] == "text" else self.flow([k], k["x"], k["w"], k["y"]) for k in kids)
        return (f'<hp:rect id="{no}" zOrder="{no + 100}" numberingType="PICTURE" textWrap="IN_FRONT_OF_TEXT" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" href="" groupLevel="0" '
                f'instid="{no}" ratio="0"><hp:offset x="0" y="0"/><hp:orgSz width="{w}" height="{h}"/><hp:curSz width="{w}" height="{h}"/><hp:flip horizontal="0" vertical="0"/>'
                f'<hp:rotationInfo angle="0" centerX="{w // 2}" centerY="{h // 2}" rotateimage="1"/><hp:renderingInfo>{MATRIX}</hp:renderingInfo>{line}{fill}'
                f'<hp:shadow type="NONE" color="#B2B2B2" offsetX="0" offsetY="0" alpha="0"/><hp:drawText lastWidth="{w}" name="" editable="0"><hp:subList id="" textDirection="HORIZONTAL" '
                f'lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">{body}</hp:subList>'
                f'<hp:textMargin left="0" right="0" top="0" bottom="0"/></hp:drawText><hc:pt0 x="0" y="0"/><hc:pt1 x="{w}" y="0"/><hc:pt2 x="{w}" y="{h}"/><hc:pt3 x="0" y="{h}"/>'
                f'<hp:sz width="{w}" widthRelTo="ABSOLUTE" height="{h}" heightRelTo="ABSOLUTE" protect="0"/>'
                '<hp:pos treatAsChar="0" affectLSpacing="0" flowWithText="0" allowOverlap="1" holdAnchorAndSO="0" vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" '
                f'vertOffset="{max(0, self.vu(y - 1))}" horzOffset="{max(0, u(x - 2))}"/>{NO_MARGIN}</hp:rect>')

    # ------------------------------------------------------------ 쪽
    def page(self, page: Node, first_runs: str, page_break: bool, top: float, left: float, width: float) -> str:
        """쪽 하나의 문단들. first_runs: 첫 문단 맨 앞에 넣을 것(구역 설정)."""
        self.files = page["files"]
        out, y = "", top
        if page["head"]:
            head = page["head"]                  # 가로줄 머리는 아래 띠가 따로 있다. 여러 줄이거나 격자인 머리는 본문처럼
            out += self.holder(self.row(bare(head))) if head["k"] == "row" else self.flow([head], left, width, y)
            y = bottom(head)
            for b in page["band"]:
                out += self.band(b)
                y = max(y, bottom(b))
        out += self.flow(page["body"], left, width, y)
        opening = out.index(">") + 1
        return out[:opening].replace('pageBreak="0"', f'pageBreak="{int(page_break)}"') + first_runs + out[opening:]

    def band(self, b: Node, left: float = 0, gap: float = 0) -> str:
        """머리의 두 색 띠."""
        accent = b["bd"][3]
        parts = [(accent[0], accent[2]), (b["w"] - accent[0], b["bg"])] if accent else [(b["w"], b["bg"])]
        cells = [Cell(k, 0, 1, 1, self.fill(color, EMPTY_BD), ZERO, "CENTER", self.empty()) for k, (_, color) in enumerate(parts)]
        return self.holder(self.table([w for w, _ in parts], [b["h"]], cells), left, gap)
