"""수능 꼴 문항 조판: 발문, 지문, 상자, 선지(1열·2열·한 줄), 각주. 값은 과목별 수능 시험지에서 잰 것."""
from __future__ import annotations

import html
import re

NAVY, ORANGE, INK, GRAY, TINT = "#1F2F5C", "#E07A2E", "#141414", "#555555", "#EEF1F7"
SERIF_KR = "'Noto Serif KR', 'Batang', serif"
SANS = "'Noto Sans KR', 'Malgun Gothic', sans-serif"
W, H = 794, 1123
PAD_X, PAD_TOP, PAD_BOTTOM = 40, 34, 70
CIRCLED = "①②③④⑤"
MARK_W = 19          # 선지 원숫자 칸 폭(px): 영어·한글 선지 모두 같은 자리에서 글이 시작하게

# ---------------------------------------------------------------- 과목별 수능 조판 값
# 영어 (평가원 6회차 실측, em = 지문 글자 크기 배수):
#   지문 12.2pt Times 계열, 줄 간격 1.39, 양쪽 정렬, 첫 줄 들여쓰기 0.84em, 문단 사이 없음, 하이픈 없음
#   발문 한글 0.92배 명조, 왼쪽 정렬 / 번호 1.08배 굵은 명조, 본문 왼쪽으로 내어 씀
#   각주 0.9배 지문 바로 아래 오른쪽 / 상자는 주어진 글·세트 지문에만, 0.36pt 실선
#   선지: 1열 5줄 기본, 짧은 영어 선지 2열(둘째 열은 단의 절반), 수·낱말은 한 줄 5칸
#   어법·삽입 표지 문항은 선지 목록 없음 / 빈칸은 정답 길이와 무관한 고정 길이
SUBJECTS = {
    "영어": {
        "area": "영어 영역",
        "body_font": "'Tinos', 'Times New Roman', 'Noto Serif KR', serif",
        "body_px": 13.5, "body_lh": 1.39, "indent_em": 0.84,
        "stem_px": 12.4, "stem_lh": 1.62, "num_px": 14.6,
        "note_px": 12.2, "choice_gap_em": 0.0,
        "two_col_em": 11.5,        # 2열 선지 칸(단의 절반)에 한 줄로 들어가는 글 폭, 여유를 둔 값
        "blank_em": 9,
        "item_gap": 24,            # 문항 사이 최소 (실측 중앙값 21.9pt ≈ 1.8em)
    },
}


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def text_em(s: str) -> float:
    """글 폭 어림 (글자 크기 배수): 한글 1, 영문 소문자·숫자 0.5, 대문자 0.68, 빈칸 0.25, 그 밖 0.4."""
    def w(ch: str) -> float:
        if "가" <= ch <= "힣":
            return 1.0
        if ch == " ":
            return 0.25
        if ch.isupper():
            return 0.68
        if ch.isalnum():
            return 0.5
        return 0.4
    return sum(w(ch) for ch in s)


class Typeset:
    """한 과목의 수능 양식으로 문항을 조판한다."""

    def __init__(self, subject: str) -> None:
        self.s = SUBJECTS[subject]

    # ---------- 글 안의 표기
    def inline(self, text: str) -> str:
        """**부정어** → 밑줄(평가원 꼴), ①__낱말__ → "① 낱말"(밑줄은 낱말에만),
        ______ → 실선 빈칸. 빈칸 길이는 밑줄 수에 비례(밑줄 하나 0.6em, 최소 4em)이고 정답 길이와 무관하다."""
        def blank(m: re.Match) -> str:
            width = max(4.0, len(m.group(0)) * 0.6)
            return (f'<span style="display: inline-block; width: {width:.1f}em; border-bottom: 1px solid {INK}; '
                    'height: 1em; vertical-align: -0.2em"></span>')
        blanks: list[str] = []
        out = re.sub(r"_{6,}", lambda m: blanks.append(blank(m)) or "\x00", esc(text))
        out = re.sub(r"([①-⑤])(?=__)", r"\1 ", out)
        out = re.sub(r"\*\*(.+?)\*\*", r'<span style="text-decoration: underline; text-underline-offset: 3px">\1</span>', out)
        out = re.sub(r"__(.+?)__", r'<span style="text-decoration: underline; text-underline-offset: 3px; '
                     r'text-decoration-thickness: 1px">\1</span>', out)
        for b in blanks:
            out = out.replace("\x00", b, 1)
        return out

    # ---------- 문두
    def stem(self, item: dict) -> str:
        s = self.s
        text = item.get("stem_override") or item["stem"]
        hang = s["num_px"] * 0.95
        points = " [3점]" if item.get("points") == 3 else ""          # 평가원 꼴: 3점 문항만 표시
        return (f'<p style="margin: 0 0 0 {hang:.1f}px; text-indent: -{hang:.1f}px; font-family: {SERIF_KR}; '
                f'font-size: {s["stem_px"]}px; line-height: {s["stem_lh"]}; text-align: left">'
                f'<b style="font-size: {s["num_px"]}px; font-weight: 900">{item["no"]}.</b>&#160;{self.inline(text)}'
                f'{points}</p>')

    # ---------- 지문
    def body_style(self, extra: str = "") -> str:
        s = self.s
        return (f'font-family: {s["body_font"]}; font-size: {s["body_px"]}px; line-height: {s["body_lh"]}; '
                f'text-align: justify; hyphens: none; {extra}')

    def box(self, inner: str, extra: str = "") -> str:
        return f'<div style="border: 1px solid {INK}; padding: 7px 10px; {extra}">{inner}</div>'

    def labeled(self, label: str, text: str, label_w: str, extra: str = "", align: str = "justify") -> str:
        """표지 칸 + 글 칸 격자: 둘째 줄이 첫 줄 글 시작 자리에 정확히 맞는다."""
        return (f'<div style="display: grid; grid-template-columns: {label_w} minmax(0, 1fr); {extra}">'
                f'<span>{esc(label)}</span><span style="text-align: {align}">{self.inline(text)}</span></div>')

    def para(self, line: str) -> str:
        m = re.match(r"^(\([A-C]\))\s+(.*)$", line)
        if m:                                                     # (A)(B)(C) 단락
            return self.labeled(m.group(1), m.group(2), "1.75em", "margin-bottom: 4px")
        m = re.match(r"^([A-Z]:)\s+(.*)$", line)
        if m:                                                     # 대화: 화자 표지
            return self.labeled(m.group(1), m.group(2), "1.5em")
        return f'<p style="margin: 0; text-indent: {self.s["indent_em"]}em">{self.inline(line)}</p>'

    def notice(self, n: dict) -> str:
        """안내문: 상자, 제목·부제 가운데, 항목(•)과 하위 항목(–)은 표지 뒤 내어쓰기, 왼쪽 정렬."""
        rows = []
        for r in n["rows"]:
            mark, text = r[0], r[1:].strip()
            sub = mark == "–"
            rows.append(self.labeled(mark, text, "1em", "padding-left: 1em" if sub else "", align="left"))
        head = (f'<p style="margin: 0; text-align: center; font-weight: 700; font-size: 1.12em">{esc(n["title"])}</p>'
                f'<p style="margin: 0 0 4px; text-align: center; font-style: italic">{esc(n.get("subtitle", ""))}</p>')
        end = (f'<p style="margin: 4px 0 0; text-align: center; font-style: italic">{esc(n["end"])}</p>'
               if n.get("end") else "")
        return self.box(head + "".join(rows) + end, self.body_style("text-align: left"))

    def passage(self, item: dict) -> str:
        if "notice" in item:
            return self.notice(item["notice"])
        lines = list(item["passage"])
        flat = 'margin: 0; text-indent: 0'
        salute = f'<p style="{flat}">{esc(item["salute"])}</p>' if item.get("salute") else ""
        # 편지 맺음말("Sincerely," + 이름): 두 줄을 한 덩어리로 오른쪽에 두고, 덩어리 안에서는 왼쪽 끝을 맞춘다
        closing = "".join(f'<p style="{flat}; text-align: left">{esc(c)}</p>' for c in item.get("closing", []))
        if closing:
            closing = (f'<div style="display: flex; justify-content: flex-end; margin-top: 4px; padding-right: 3px">'
                       f'<div>{closing}</div></div>')
        summary = next((l for l in lines if l.startswith("→")), None)
        if summary:                                                           # 요약문: 지문 → ↓ → 요약 상자
            body = "".join(self.para(l) for l in lines if l is not summary)
            arrow = (f'<div aria-hidden="true" style="text-align: center; font-size: 15px; line-height: 1; '
                     f'margin: 6px 0">↓</div>')
            sentence = self.boxed_text(summary.lstrip("→ ").strip(), indent=False)
            return f'<div style="{self.body_style()}">{body}</div>{arrow}{self.box(sentence, self.body_style())}'
        body = "".join(self.para(l) for l in lines)
        return f'<div style="{self.body_style()}">{salute}{body}{closing}</div>'

    def column_width(self) -> float:
        """단 본문 폭(번호 내어쓰기 자리를 뺀 폭)."""
        return (W - 2 * PAD_X - 15) / 2 - self.s["num_px"] * 0.95

    def fits_one_line(self, text: str, inner_width: float) -> bool:
        return text_em(text) * self.s["body_px"] * 0.92 <= inner_width

    def boxed_text(self, text: str, indent: bool) -> str:
        """상자 안 글: 한 줄에 들어가면 상자 가운데, 여러 줄이면 양쪽 정렬(줄글은 첫 줄 들여쓰기)."""
        if self.fits_one_line(text, self.column_width() - 22):
            return f'<p style="margin: 0; text-align: center">{self.inline(text)}</p>'
        first = f"text-indent: {self.s['indent_em']}em" if indent else "text-indent: 0"
        return f'<p style="margin: 0; {first}">{self.inline(text)}</p>'

    def given(self, item: dict) -> str:
        if "given" not in item:
            return ""
        return self.box(self.boxed_text(item["given"], indent=True), self.body_style("margin-bottom: 9px"))

    def footnotes(self, item: dict) -> str:
        notes = item.get("footnotes")
        if not notes:
            return ""
        joined = "&#160;&#160;".join(esc(n).replace("  ", "&#160;&#160;") for n in notes)
        return (f'<p style="margin: 6px 3px 0 0; text-align: right; font-family: {self.s["body_font"]}; '
                f'font-size: {self.s["note_px"]}px; line-height: 1.3">{joined}</p>')

    # ---------- 선지
    def choice_kind(self, item: dict) -> str:
        chs = item["choices"]
        if all(c == CIRCLED[k] for k, c in enumerate(chs)):
            marks_in_text = any(CIRCLED[0] in l for l in item.get("passage", []))
            return "none" if marks_in_text else "row"             # 어법·삽입 표지 문항은 선지 목록 없음
        if all(" – " in c for c in chs) and "(A)" in (item.get("stem_override") or item["stem"]):
            return "pair"                                         # (A)(B) 조합: 머리 + …… 표 꼴
        return "two" if max(text_em(c) for c in chs) <= self.s["two_col_em"] else "list"

    def choices(self, item: dict) -> str:
        kind = self.choice_kind(item)
        chs = item["choices"]
        s = self.s
        if any(re.search(r"[가-힣]", c) for c in chs):    # 한국어 선지: 명조, 발문 크기, 줄 간격 1.52 (실측)
            font = (f"font-family: {SERIF_KR}; font-size: {s['stem_px']}px; line-height: 1.52; "
                    "text-align: left")
        else:
            font = self.body_style("text-align: left")
        if kind == "none":
            return ""
        if kind == "row":                                         # 한 줄 5칸, 칸은 단 폭의 1/5
            cells = "".join(f"<span>{CIRCLED[k]}</span>" for k in range(len(chs)))
            return f'<div style="display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); {font}">{cells}</div>'
        if kind == "pair":
            parts = [c.split(" – ") for c in chs]
            heads = "".join(f'<span style="text-align: center">({"ABC"[k]})</span>' + (
                "<span></span>" if k < len(parts[0]) - 1 else "") for k in range(len(parts[0])))
            cols = " auto ".join(["minmax(0, 1fr)"] * len(parts[0]))
            grid = f"display: grid; grid-template-columns: {MARK_W}px {cols}; column-gap: 6px; {font}"
            rows = f'<span></span>{heads}'
            for k, ps in enumerate(parts):
                cells = "".join(f'<span style="text-align: center">{self.inline(p)}</span>' + (
                    '<span aria-hidden="true">……</span>' if j < len(ps) - 1 else "") for j, p in enumerate(ps))
                rows += f"<span>{CIRCLED[k]}</span>{cells}"
            return f'<div style="{grid}">{rows}</div>'
        cols = "repeat(2, minmax(0, 1fr))" if kind == "two" else "minmax(0, 1fr)"
        text_style = "white-space: nowrap" if kind == "two" else "text-align: left"    # 선지는 평가원처럼 왼쪽 정렬
        cells = "".join(f'<div style="display: grid; grid-template-columns: {MARK_W}px 1fr; align-items: baseline">'
                        f'<span>{CIRCLED[k]}</span><span style="{text_style}">{self.inline(c)}</span></div>'
                        for k, c in enumerate(chs))
        return f'<div style="display: grid; grid-template-columns: {cols}; {font}">{cells}</div>'

    def item(self, item: dict) -> str:
        """번호는 왼쪽으로 내어 쓰고, 발문 둘째 줄·상자·지문·선지는 모두 같은 왼쪽 선에서 시작한다."""
        hang = self.s["num_px"] * 0.95
        parts = [self.given(item), self.passage(item), self.footnotes(item)]
        choices = self.choices(item)
        if choices:
            parts.append(f'<div style="margin-top: 9px">{choices}</div>')
        return (f'<section aria-label="{item["no"]}번 문항" style="display: flex; flex-direction: column; gap: 9px">'
                f'{self.stem(item)}<div style="padding-left: {hang:.1f}px">{"".join(parts)}</div></section>')


    # ---------- 높이 어림 (단 넘침 점검용, 화면 렌더링 없이 글 폭으로 줄 수를 셈)
    def estimate(self, item: dict) -> float:
        s = self.s
        width = (W - 2 * PAD_X - 15) / 2 - s["num_px"] * 0.95        # 단 본문 폭
        body_lh, stem_lh = s["body_px"] * s["body_lh"], s["stem_px"] * s["stem_lh"]

        def lines(text: str, px: float, avail: float, first_indent: float = 0) -> int:
            return max(1, -(-int(text_em(text) * px + first_indent) // int(avail)))

        stem = item.get("stem_override") or item["stem"]
        h = lines(stem, s["stem_px"] * 1.05, width) * stem_lh + 9
        if "given" in item:
            h += lines(item["given"], s["body_px"] * 0.92, width - 22) * body_lh + 18 + 9
        if "notice" in item:
            n = item["notice"]
            h += (2 + sum(lines(r, s["body_px"] * 0.92, width - 40) for r in n["rows"]) + bool(n.get("end"))) * body_lh + 24
        else:
            boxed = 22 if any(l.startswith("→") for l in item["passage"]) else 0
            for l in item["passage"]:
                h += lines(l, s["body_px"] * 0.92, width - boxed - (20 if l.startswith("(") else 0)) * body_lh
            h += (len(item.get("closing", [])) + bool(item.get("salute"))) * body_lh + (40 if boxed else 0)
        if item.get("footnotes"):
            h += 22
        kind = self.choice_kind(item)
        chs = item["choices"]
        if kind == "list":
            px = s["stem_px"] if re.search(r"[가-힣]", chs[0]) else s["body_px"] * 0.92
            h += sum(lines(c, px, width - 19) for c in chs) * body_lh + 9
        else:
            h += {"none": 0, "row": 1, "two": 3, "pair": 6}[kind] * body_lh + (9 if kind != "none" else 0)
        return h


# ---------------------------------------------------------------- 쪽 틀 (모든 과목 같음)
