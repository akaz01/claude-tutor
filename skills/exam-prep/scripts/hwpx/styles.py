"""hwpx의 모양 모음: 글자 모양, 문단 모양, 테두리/배경을 쓰이는 만큼 모아 header.xml에 넣는다. 단위는 HWPUNIT(1px = 75)."""
from __future__ import annotations

import re
from typing import NamedTuple

UNIT = 75                                        # 1px(96dpi) = 75 HWPUNIT
BASE_FILL = 2                                    # 뼈대의 빈 테두리/배경 번호
ATTRS = "hangul latin hanja japanese other symbol user".split()


class Face(NamedTuple):
    """화면 글꼴 대신 쓸 한글 글꼴: 이름, 장평(화면 글꼴과 글자 너비를 맞춤), 자간(%)."""
    name: str
    ratio: int
    spacing: int


SANS, SERIF, ROMAN = Face("맑은 고딕", 92, -4), Face("함초롬바탕", 99, 0), Face("Times New Roman", 100, 0)
FACES = {"Noto Serif KR": SERIF, "Batang": SERIF, "Tinos": ROMAN, "Times New Roman": ROMAN}          # 나머지는 고딕
TYPE_INFO = ('<hh:typeInfo familyType="FCAT_GOTHIC" weight="6" proportion="4" contrast="0" strokeVariation="1" armStyle="1" letterform="1" '
             'midline="1" xHeight="1"/>')
WIDTHS = ((0.5, "0.12 mm"), (1.1, "0.25 mm"), (1.6, "0.4 mm"), (2.2, "0.5 mm"), (3.1, "0.7 mm"), (99, "1.0 mm"))
LINES = {"solid": "SOLID", "dashed": "DASH", "dotted": "DOT", "double": "DOUBLE_SLIM"}
NO_EDGE = ("NONE", "0.1 mm", "#000000")
Edge = tuple[str, str, str]
BOXED = (None, (("SOLID", "0.12 mm", "#000000"),) * 4)


def u(px: float) -> int:
    return round(px * UNIT)


def face_of(family: str) -> Face:
    return FACES.get(family, SANS)


def edge(side: list | None) -> Edge:
    """화면의 테두리 [너비, 꼴, 색] → 한글의 선."""
    if not side or not side[2]:
        return NO_EDGE
    return LINES.get(side[1], "SOLID"), next(w for limit, w in WIDTHS if side[0] <= limit), side[2]


def same(tag: str, values: dict[str, int] | int) -> str:
    table = values if isinstance(values, dict) else dict.fromkeys(ATTRS, values)
    return f"<hh:{tag} " + " ".join(f'{a}="{table[a]}"' for a in ATTRS) + "/>"


class Char(NamedTuple):
    """글자 모양의 열쇠."""
    size: int                                    # 1/100 pt
    bold: bool
    italic: bool
    color: str
    face: Face
    shade: str | None = None
    under: str | None = None
    boxed: bool = False
    up: str | None = None                        # sup·sub
    squeeze: int = 0                             # 자간을 더 줄인 값(%)


class Para(NamedTuple):
    align: str
    line: int                                    # 줄 높이(HWPUNIT, 0이면 글자 높이만)
    left: int
    right: int
    indent: int
    prev: int
    next: int
    word: bool                                   # 낱말 단위로 줄바꿈
    keep: bool = False


class Styles:
    def __init__(self) -> None:
        self.chars: dict[Char, int] = {}
        self.paras: dict[Para, int] = {}
        self.fills: dict[tuple, int] = {}
        self.faces: dict[str, int] = {}
        self.start = {"char": 0, "para": 0, "fill": 0, "face": 0}

    def open(self, header: str) -> None:
        """뼈대의 다음 번호부터 쓴다."""
        for kind, tag in (("char", "charPr"), ("para", "paraPr"), ("fill", "borderFill")):
            self.start[kind] = max(int(n) for n in re.findall(rf'<hh:{tag} id="(\d+)"', header)) + 1
        self.start["face"] = int(re.search(r'<hh:fontface lang="HANGUL" fontCnt="(\d+)"', header)[1])

    def char(self, key: Char) -> int:
        self.faces.setdefault(key.face.name, self.start["face"] + len(self.faces))
        if key.boxed:
            self.fill(BOXED)
        return self.chars.setdefault(key, self.start["char"] + len(self.chars))

    def para(self, key: Para) -> int:
        return self.paras.setdefault(key, self.start["para"] + len(self.paras))

    def fill(self, key: tuple[str | None, tuple[Edge, Edge, Edge, Edge]]) -> int:
        """(바탕색, (왼·오른·위·아래 선)) → 번호."""
        return self.fills.setdefault(key, self.start["fill"] + len(self.fills))

    # ------------------------------------------------------------ header.xml
    def char_xml(self, key: Char, no: int) -> str:
        box = self.fills[BOXED] if key.boxed else BASE_FILL
        mark = {"sup": "<hh:supscript/>", "sub": "<hh:subscript/>"}.get(key.up or "", "")
        ratio = dict.fromkeys(ATTRS, key.face.ratio)
        return (f'<hh:charPr id="{no}" height="{key.size}" textColor="{key.color}" shadeColor="{key.shade or "none"}" useFontSpace="1" useKerning="0" '
                f'symMark="NONE" borderFillIDRef="{box}">{same("fontRef", self.faces[key.face.name])}{same("ratio", ratio)}'
                f'{same("spacing", key.face.spacing - key.squeeze)}{same("relSz", 100)}{same("offset", 0)}{"<hh:italic/>" if key.italic else ""}'
                f'{"<hh:bold/>" if key.bold else ""}<hh:underline type="{"BOTTOM" if key.under else "NONE"}" shape="SOLID" color="{key.under or "#000000"}"/>'
                '<hh:strikeout shape="NONE" color="#000000"/><hh:outline type="NONE"/>'
                f'<hh:shadow type="NONE" color="#C0C0C0" offsetX="10" offsetY="10"/>{mark}</hh:charPr>')

    @staticmethod
    def para_xml(key: Para, no: int) -> str:
        def margin(n: int) -> str:
            return (f'<hh:margin><hc:intent value="{key.indent * n}" unit="HWPUNIT"/><hc:left value="{key.left * n}" unit="HWPUNIT"/>'
                    f'<hc:right value="{key.right * n}" unit="HWPUNIT"/><hc:prev value="{key.prev * n}" unit="HWPUNIT"/><hc:next value="{key.next * n}" unit="HWPUNIT"/></hh:margin>'
                    + (f'<hh:lineSpacing type="AT_LEAST" value="{key.line * n}" unit="HWPUNIT"/>' if key.line else '<hh:lineSpacing type="PERCENT" value="100" unit="HWPUNIT"/>'))
        return (f'<hh:paraPr id="{no}" tabPrIDRef="0" condense="0" fontLineHeight="0" snapToGrid="0" suppressLineNumbers="0" checked="0" textDir="LTR">'
                f'<hh:align horizontal="{key.align}" vertical="BASELINE"/><hh:heading type="NONE" idRef="0" level="0"/>'
                f'<hh:breakSetting breakLatinWord="KEEP_WORD" breakNonLatinWord="{"BREAK_WORD" if key.word else "KEEP_WORD"}" widowOrphan="0" keepWithNext="{int(key.keep)}" '
                'keepLines="0" pageBreakBefore="0" lineWrap="BREAK"/><hh:autoSpacing eAsianEng="0" eAsianNum="0"/><hp:switch>'
                f'<hp:case hp:required-namespace="http://www.hancom.co.kr/hwpml/2016/HwpUnitChar">{margin(1)}</hp:case><hp:default>{margin(2)}</hp:default></hp:switch>'
                f'<hh:border borderFillIDRef="{BASE_FILL}" offsetLeft="0" offsetRight="0" offsetTop="0" offsetBottom="0" connect="0" ignoreMargin="0"/></hh:paraPr>')

    @staticmethod
    def fill_xml(key: tuple, no: int) -> str:
        color, sides = key
        lines = "".join(f'<hh:{s}Border type="{t}" width="{w}" color="{c}"/>' for s, (t, w, c) in zip(("left", "right", "top", "bottom"), sides))
        brush = f'<hc:fillBrush><hc:winBrush faceColor="{color}" hatchColor="#999999" alpha="0"/></hc:fillBrush>' if color else ""
        return (f'<hh:borderFill id="{no}" threeD="0" shadow="0" centerLine="NONE" breakCellSeparateLine="0"><hh:slash type="NONE" Crooked="0" isCounter="0"/>'
                f'<hh:backSlash type="NONE" Crooked="0" isCounter="0"/>{lines}<hh:diagonal type="SOLID" width="0.1 mm" color="#000000"/>{brush}</hh:borderFill>')

    def write(self, header: str) -> str:
        """모은 모양을 header.xml에 더한다."""
        chars = "".join(self.char_xml(k, n) for k, n in self.chars.items())
        header = append(header, "charProperties", chars, len(self.chars))
        header = append(header, "paraProperties", "".join(self.para_xml(k, n) for k, n in self.paras.items()), len(self.paras))
        header = append(header, "borderFills", "".join(self.fill_xml(k, n) for k, n in self.fills.items()), len(self.fills))
        fonts = "".join(f'<hh:font id="{n}" face="{name}" type="TTF" isEmbedded="0">{TYPE_INFO}</hh:font>' for name, n in self.faces.items())

        def more(m: re.Match) -> str:
            return f'{m[1]}{int(m[2]) + len(self.faces)}{m[3]}{m[4]}{fonts}{m[5]}'
        return re.sub(r'(<hh:fontface lang="[A-Z]+" fontCnt=")(\d+)(">)(.*?)(</hh:fontface>)', more, header, flags=re.S)


def append(header: str, container: str, items: str, count: int) -> str:
    m = re.search(rf'<hh:{container} itemCnt="(\d+)">', header)
    header = f'{header[:m.start()]}<hh:{container} itemCnt="{int(m[1]) + count}">{header[m.end():]}'
    end = header.index(f"</hh:{container}>")
    return header[:end] + items + header[end:]
