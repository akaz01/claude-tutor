"""문장 카드 — 문장 하나의 지문과 풀이를 한 묶음으로.

짜임: 번호표와 요약(오른쪽에 출제 유형과 ★) → 지문(찍어 줄 말에 바탕색) → 해석 띠 → 흐름 띠 → 단어 → 문법 → 출제 띠 (부품: soft.py)
"""
from __future__ import annotations

from parts import ACC_TEXT, FS_EN, FS_TEXT, GRAY, INK, esc, head_bold, num_badge, pos_badge, sentence_line
from soft import GAP, PAD, SOFT_LINE, band, card, head, named, pill, zone

WORD_GAP = 16               # 단어·뜻·유의어·반의어 칸 사이
SPACING = {                 # 보통 / 촘촘(쪽수가 줄 때만)
    "보통": {"zone": 9, "band": 6, "item": 4, "line": 51, "lead": 1.6},
    "촘촘": {"zone": 7, "band": 4, "item": 2, "line": 49, "lead": 1.55},
}


def shown(v: str) -> str:
    return "" if v == "–" else esc(v)


def word_grid(words: list, sp: dict) -> str:
    """단어 ⓟ | 뜻 | = 유의어 | ↔ 반의어. 칸 너비는 글자만큼(카드보다 넓으면 뜻부터 줄이 바뀐다), 칸 안은 가운데."""
    def sign(mark: str, text: str, color: str) -> str:
        return f'<span style="color: {GRAY}">{mark}</span> <span style="color: {color}">{text}</span>' if text else ""

    cells = "".join(
        f'<span style="white-space: nowrap"><b>{esc(w)}</b>&nbsp;{pos_badge(pos)}</span>'
        f'<span>{esc(ko)}</span><span>{sign("=", shown(syn), INK)}</span><span>{sign("↔", shown(ant), ACC_TEXT)}</span>'
        for w, pos, ko, syn, ant in words)
    return (f'<div style="display: grid; grid-template-columns: max-content repeat(3, minmax(0, max-content)); align-items: center; row-gap: {sp["item"]}px; column-gap: {WORD_GAP}px; line-height: 1.45; '
            f'text-align: center">{cells}</div>')


def grammar_list(items: list, sp: dict) -> str:
    return (f'<div style="display: flex; flex-direction: column; gap: {sp["item"]}px; line-height: 1.55">' + "".join(
        f'<div style="display: grid; grid-template-columns: 22px 1fr; align-items: baseline"><span>{num_badge(k)}</span><span>{head_bold(g)}</span></div>'
        for k, g in enumerate(items)) + '</div>')


STARS = 3


def stars(level: int) -> str:
    return "★" * level + "☆" * (STARS - level)


def exam_rows(s: dict) -> str:
    """찍어 줄 말(→ 표시하게 할 것) | 나올 문제와 답."""
    level, say, do = s["hit"]
    kind, ask, answer = s["expect"]
    rows = (("찍기", f'<b style="color: {ACC_TEXT}">{stars(level)}</b>&nbsp; <b>{esc(say)}</b> <span style="color: {GRAY}">→ {esc(do)}</span>'),
            ("출제", f'<b style="color: {ACC_TEXT}">{esc(kind)}</b>&nbsp; {esc(ask)} <b style="color: {ACC_TEXT}">→ 답</b> {esc(answer)}'))
    return "".join(band(name, text, "acc", 4, 1.55, k == 0) for k, (name, text) in enumerate(rows))


def exam(s: dict) -> str:
    if s.get("hit"):
        return exam_rows(s)
    if not s["tags"] and not s["writing"]:
        return ""
    kinds = f'<b style="color: {ACC_TEXT}">{esc(" · ".join(s["tags"]))}</b>' if s["tags"] else ""
    text = f'<span style="margin-left: {12 if kinds else 0}px">{esc(" · ".join(s["writing"]))}</span>' if s["writing"] else ""
    return band("출제", kinds + text, "acc", 5)


def sentence_card(s: dict, spacing: str = "보통") -> str:
    sp = SPACING[spacing]
    passage = (f'<div style="padding: 0 {PAD}px 10px; font-size: {FS_EN}px; font-weight: 500; color: {INK}; text-align: left; '
               f'line-height: {sp["line"]}px">{sentence_line(s)}</div>')
    body = passage + band("해석", esc(s["ko"]), "main", sp["band"], sp["lead"])
    if s.get("read"):
        body += band("흐름", esc(s["read"]), "neutral", sp["band"], sp["lead"], first=False)
    words = s.get("words", [])
    if words:
        body += zone(named("단어", word_grid(words, sp), sp["lead"]), sp["zone"])
    if s["grammar"]:
        body += zone(named("문법", grammar_list(s["grammar"], sp), sp["lead"]), sp["zone"], SOFT_LINE if words else "")
    role = pill(s["role"], s["role"] == "주제문") if s.get("role") else ""
    top = s["hit"][0] if s.get("hit") else 0
    kind = pill(f'{s["expect"][0]} {stars(top)}', top == STARS) if top else ""
    return card(head(f'{s["n"]:02d}', esc(s.get("sum", "")), kind + role), body + exam(s), FS_TEXT - 1, top == STARS)


def sentence_row(s: dict, spacing: str = "보통") -> str:
    return f'<section style="padding-bottom: {GAP}px">{sentence_card(s, spacing)}</section>'
