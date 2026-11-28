"""지문 줄 채우기: 덩어리를 실제 폭대로 줄에 채우고, 줄 끝에 자리가 많이 남으면 다음 덩어리를 낱말 사이에서 나눠 올린다.

사용자 2026-11-25 "첫줄 오른쪽에 내용이 더 올 수 있을 것 같은데 이렇게 뚝 아래로 떨어지니 이상함".
한두 낱말이 모자라면 줄의 자간을 조금 줄여 한 줄에 넣는다.
결과(문장의 lines): 줄마다 {squeeze(줄인 자간), pieces}. 조각 = {chunk, words(낱말 자리 시작·끝), gloss(위 뜻), pad(뜻이 길 때 양옆 여백)}
"""
from __future__ import annotations


import edge
import parts
from parts import FS_EN, GLOSS_LINE, esc

from sheet_page import FONTS  # noqa: E402

WIDTH = 680                 # 문장 카드 안 너비(714 - 테두리 2 - 좌우 여백 32)
SLACK = 2                   # 글꼴 폭 반올림 여유
SQUEEZE = (0.0, 0.1, 0.2, 0.3)          # 한 줄에 넣으려고 줄여 볼 자간(px)
MIN_FILL = 60               # 줄 끝에 이만큼 넘게 남으면 다음 덩어리를 나눠 올린다
MIN_REST = 2                # 나눈 덩어리가 다음 줄에 남기는 낱말 수
WEAK_END = {"a", "an", "the", "to", "of", "in", "on", "at", "by", "for", "with", "from", "and", "or", "but", "that", "which", "who", "than", "as",
            "is", "are", "was", "were", "be", "been", "being", "has", "have", "had", "will", "can", "should", "must", "may", "his", "her", "their", "its", "our", "your", "my", "no", "not"}       # 이 낱말 뒤에서는 끊지 않는다


def _measure(p: dict) -> tuple[list, list, float]:
    """낱말 폭(문장 → 덩어리 → 낱말), 뜻의 낱말 폭, 빈칸 폭."""
    words = [[parts.chunk_words(t, r, marks.get(i, [])) for i, (t, r) in enumerate(s["chunks"])]
             for s in p["sentences"] for marks in [parts.grammar_marks(s)]]
    glosses = [[g.replace("|", " ").split() for g in s["lit"].split(" / ")] for s in p["sentences"]]
    body = "".join(f'<span class="w" style="{parts.chunk_weight(r)}">{w}</span><br>' for s, ws in zip(p["sentences"], words)
                   for (_, r), chunk in zip(s["chunks"], ws) for w in chunk)
    body += "".join(f'<span class="g">{esc(w)}</span><br>' for s in glosses for g in s for w in g)
    doc = (f"<!doctype html><html><head><meta charset=\"utf-8\">{FONTS}</head><body style=\"margin: 0; font-family: 'Noto Sans KR', 'Malgun Gothic', sans-serif; "
           f'white-space: nowrap; font-size: {FS_EN}px; font-weight: 500"><style>.g {{ font-size: {GLOSS_LINE}px; letter-spacing: -0.2px }}</style>'
           f'{body}<span id="a">a b</span><br><span id="b">ab</span></body></html>')
    got = edge.measure(doc, "() => { const w = c => [...document.querySelectorAll(c)].map(e => e.getBoundingClientRect().width); "
                            "return {w: w('.w'), g: w('.g'), space: w('#a')[0] - w('#b')[0]}; }")
    wi, gi = iter(got["w"]), iter(got["g"])
    return ([[[next(wi) for _ in c] for c in s] for s in words], [[[(w, next(gi)) for w in g] for g in s] for s in glosses], got["space"])


def _lines(s: dict, ww: list, gw: list, space: float) -> list[dict]:
    gap = parts.CHUNK_GAP_W + space
    lines: list[list[dict]] = [[]]
    tight: list[float] = [0.0]
    chars = 0
    used = 0.0

    def piece(c: int, a: int, b: int, gloss: str) -> tuple[dict, float]:
        text = sum(ww[c][a:b]) + space * (b - a - 1)
        widths = dict(gw[c])
        over = sum(widths.get(w, 0) for w in gloss.split()) + 3 * max(0, len(gloss.split()) - 1)
        pad = max(0.0, (over - text) / 2 + 2) if gloss else 0.0
        return {"chunk": c, "words": (a, b), "gloss": gloss, "pad": pad}, text + 2 * pad

    for c, (text, _) in enumerate(s["chunks"]):
        gloss = s["lit"].split(" / ")[c].strip()
        tokens = text.split()
        start = 0
        while True:
            whole, width = piece(c, start, len(tokens), gloss.replace("|", " "))
            lead = gap if lines[-1] else 0.0
            room = WIDTH - SLACK - used - lead
            size = len(" ".join(tokens[start:]))
            squeeze = next((q for q in SQUEEZE if q >= tight[-1] and width <= room + q * (chars + size)), None)
            if squeeze is not None:
                lines[-1].append(whole)
                tight[-1] = squeeze
                used, chars = used + lead + width, chars + size
                break
            best = None
            for k in range(len(tokens) - MIN_REST, start, -1):
                if tokens[k - 1].lower().strip(",.;:") in WEAK_END:
                    continue
                g1, g2 = parts.split_gloss(gloss, [" ".join(tokens[start:k]), " ".join(tokens[k:])])
                one, w1 = piece(c, start, k, g1)
                if w1 <= room:
                    best = (k, one, g2)
                    break
            room += tight[-1] * chars
            if best and (not lines[-1] or room > MIN_FILL):
                k, one, gloss = best
                lines[-1].append(one)
                start = k
            elif not lines[-1]:
                raise ValueError(f'{s["n"]}번 문장: 한 줄에 들어가지 않는 덩어리 "{text}"')
            lines.append([])
            tight.append(0.0)
            used, chars = 0.0, 0
    return [{"squeeze": q, "pieces": x} for q, x in zip(tight, lines)]


def laid(p: dict) -> dict:
    """문장마다 줄 나눔을 붙인 새 지문 자료."""
    for s in p["sentences"]:
        if (n := len(s["lit"].split(" / "))) != len(s["chunks"]):
            raise ValueError(f'{s["n"]}번 문장: 끊어 읽기 뜻 {n}개, 덩어리 {len(s["chunks"])}개')
    ww, gw, space = _measure(p)
    return {**p, "sentences": [{**s, "lines": _lines(s, a, b, space)} for s, a, b in zip(p["sentences"], ww, gw)]}
