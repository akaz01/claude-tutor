"""영어 지문분석 — 쪽 조립과 캔버스 출력 (claude-tutor 고유 디자인, UI 정비판).

지문마다: 지문분석 n쪽(지문 개요·글의 흐름 → 문장 분석 [왼쪽 분석 | 오른쪽 어법·어휘·출제 해설] → 문항 풀이)
        → 원본 문제 쪽(문제 | 정답·전체 해석, 어휘 정리, 출제 가능 유형)
        → 한 장 요약(주제·핵심어·글의 흐름·핵심 문장·요약·생각 지도·출제 포인트)
모든 구역 제목은 parts.sec_head 하나, 글자 크기는 parts.FS_* 7단계만 쓴다.
쪽 나누기는 브라우저(Edge)로 조각마다 실제 높이를 재서 정한다.
사용법: python gen_english.py data/<시험>.json <캔버스 루트> [번호,번호]
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / d) for d in ("common", "english", "korean", "math")]

import lines  # noqa: E402
from card import GAP as CARD_GAP, sentence_row  # noqa: E402
from parts import (band, LICENSE, license_mark, FS_TEXT, FS_NOTE, ACC, ACC_TEXT, ACC_TINT, FS_ANNOT, SUBJECT, CIRCLED, CONTENT_W, FS_BODY, FS_CAP, FS_EN, FS_SEC, FS_SMALL, FS_TITLE, GRAY, INK,
                   LINE, MAIN, MAIN_SOFT, MAIN_TINT, RADIUS, SEC_HEAD_H, esc, flow_line,
                   sec_head, TD, TH, ROW_HEAD, TABLE_TOP, ROW_LABEL_W)

from sheet_page import A4_H, A4_W, FONTS, page  # noqa: E402
import edge  # noqa: E402
import digest  # noqa: E402
from type_basis import grade_of, judge  # noqa: E402
from variants import build as build_item, typeset_class  # noqa: E402

PAD_TOP, PAD_BOTTOM, PAD_X = 90, 54, 40
SPARE = 8                                         # 쪽을 나눌 때 남겨 두는 여유
ROOM = A4_H - PAD_TOP - PAD_BOTTOM - SPARE
ROOT = f"padding: {PAD_TOP}px {PAD_X}px {PAD_BOTTOM}px; display: flex; flex-direction: column"
TEXT_FLOW = "text-align: justify; word-break: normal; text-wrap: pretty"      # 지문분석의 여러 줄 글: 양쪽 정렬, 한글은 글자 단위(가운데 칸과 지문 줄은 따로 정함)
MAX_SPREAD = 12                                   # 문장 사이에 더 벌릴 수 있는 최대 간격(px)


# ---------------------------------------------------------------- 쪽 틀

STAGES: list[str] = []                           # 단계 표시줄(국어는 지문마다 정한다)


def stepper(active: set[str], stages: list[str]) -> str:
    """머리 오른쪽 단계 표시줄: 이 쪽이 세트의 어디인지. 지금 단계는 주색으로 채우고 나머지는 옅게."""
    cells = []
    tight = len(stages) > 6                          # 단계가 일곱이면 칸을 좁힌다
    for k, name in enumerate(stages):
        on = name in active
        style = (f"background: {MAIN}; color: #FFFFFF; font-weight: 700" if on
                 else f"color: {GRAY}; background: {MAIN_TINT}")
        cells.append(f'<span style="{style}; font-size: {FS_CAP}px; padding: 3px {5 if tight else 8}px; border-radius: {RADIUS}px; '
                     f'white-space: nowrap">{k + 1} {esc(name)}</span>')
    arrow = f'<span style="color: {MAIN_SOFT}; font-size: {FS_CAP}px">›</span>'
    return f'<div style="margin-left: auto; display: flex; align-items: center; gap: {3 if tight else 4}px">{("" if tight else arrow).join(cells)}</div>'


def head(meta: dict, p: dict, active: set[str]) -> str:
    """머리: 과목 표(과목 이름 + 큰 지문 번호) · 유형과 시험 · 단계 표시줄. 아래는 강조색→주색 두 색 띠."""
    badge = (f'<div style="width: 52px; height: 52px; background: {MAIN}; color: #FFFFFF; display: flex; '
             f'flex-direction: column; align-items: center; justify-content: center; line-height: 1; '
             f'border-radius: {RADIUS}px {RADIUS}px {RADIUS}px 0"><span style="font-size: {FS_ANNOT}px; '
             f'font-weight: 700; opacity: .85; margin-bottom: 3px">{esc(SUBJECT)}</span>'
             f'<span style="font-size: {p.get("badge_px", FS_TITLE)}px; font-weight: 900">{p["no"]}</span></div>')
    title = (f'<div style="line-height: 1.3; white-space: nowrap"><div style="font-size: {FS_SEC}px; font-weight: 900; color: {INK}">'
             f'{esc(p.get("doc") or p["type"])}</div><div style="font-size: {FS_CAP}px; color: {GRAY}">{esc(meta["exam"])} · '
             f'{esc(meta["grade"])}{" · " + esc(p["side"]) if p.get("side") else ""}</div></div>')
    rule = (f'<div style="position: absolute; left: 0; right: 0; bottom: -4px; height: 4px; '
            f'{band(52)}"></div>')
    return (f'<header style="position: absolute; left: {PAD_X}px; right: {PAD_X}px; top: 20px; display: flex; '
            f'align-items: center; gap: 12px; padding-bottom: 8px">{badge}{title}{p.get("right_html") or stepper(active, p.get("stages") or STAGES)}{rule}</header>')


def foot(no: int, meta: dict, p: dict) -> str:
    return (f'<footer style="position: absolute; left: {PAD_X}px; right: {PAD_X}px; bottom: 24px; display: flex; '
            f'justify-content: space-between; align-items: center; font-size: {FS_CAP}px; color: {GRAY}; '
            f'border-top: 1px solid {MAIN_SOFT}; padding-top: 4px">{license_mark()}'
            f'<span><span style="display: inline-block; width: 8px; height: 8px; background: {ACC}; margin-right: 6px">'
            f'</span><b style="color: {MAIN}">{esc(SUBJECT)} {p["no"]}번</b> · {no}쪽</span></footer>')


def make_page(title: str, meta: dict, p: dict, active: set[str], no: int, body: str) -> str:
    body = lines.fit([body], CONTENT_W, FONTS, TEXT_FLOW)[0]          # 마지막 줄에 몇 글자만 남는 곳을 다듬는다
    return page(title, A4_W, A4_H, f"{ROOT}; {TEXT_FLOW}", head(meta, p, active) + body + foot(no, meta, p))


# ---------------------------------------------------------------- 실제 높이 재기와 쪽 나누기

def measure(blocks: list[str], flow: str = "word-break: keep-all") -> list[float]:
    body = "".join(f'<div class="m" style="width: {CONTENT_W}px; display: flow-root">{b}</div>' for b in blocks)
    doc = (f'<!doctype html><html><head><meta charset="utf-8">{FONTS}</head><body style="margin: 0; '
           f"font-family: 'Noto Sans KR', 'Malgun Gothic', sans-serif; {flow}; "
           f'overflow-wrap: break-word">{body}</body></html>')
    # 줄바꿈 없는 표(data-fit)가 쪽 너비를 넘으면 쓸 수 없게 아주 큰 높이로 돌려준다
    return edge.measure(doc, "() => [...document.querySelectorAll('.m')].map(e => e.querySelector('[data-fit]') && "
                             "e.scrollWidth > e.clientWidth + 1 ? 99999 : e.getBoundingClientRect().height)")


def measure_flow(blocks: list[str]) -> list[float]:
    """지문분석 쪽과 같은 정렬로 잰 높이."""
    return measure(blocks, TEXT_FLOW)


Block = tuple[str, str, int]


def tidy_blocks(blocks: list[Block]) -> list[Block]:
    """문장 카드에서 마지막 줄에 몇 글자만 남는 곳을 다듬는다."""
    fixed = iter(lines.fit([h for h, kind, _ in blocks if kind == "sentence"], CONTENT_W, FONTS, TEXT_FLOW))
    return [(next(fixed), kind, n) if kind == "sentence" else (h, kind, n) for h, kind, n in blocks]


def group_height(blks: list[tuple[str, str, int]], hs: list[float]) -> float:
    """한 쪽에 넣을 조각들의 높이 + 문장 분석 구역 제목."""
    kinds = {b[1] for b in blks}
    tail = CARD_GAP if blks and blks[-1][1] == "sentence" else 0          # 쪽 끝 네모 아래 여백은 세지 않는다
    return sum(hs) - tail + (SEC_HEAD_H if "sentence" in kinds else 0)


def pick_spacing(p: dict, blocks: list[Block], hs: list[float]) -> tuple[list[Block], list[float]]:
    """문장 네모의 여백: 촘촘한 벌이 지문분석 쪽수를 줄일 때만 촘촘하게."""
    at = [i for i, b in enumerate(blocks) if b[1] == "sentence"]
    html = lines.fit([sentence_row(s, "촘촘") for s in p["sentences"]], CONTENT_W, FONTS, TEXT_FLOW)
    heights = measure_flow(html)
    tight = [*blocks[:at[0]], *[(h, "sentence", s["n"]) for h, s in zip(html, p["sentences"])], *blocks[at[-1] + 1:]]
    tight_h = [*hs[:at[0]], *heights, *hs[at[-1] + 1:]]
    return (tight, tight_h) if len(paginate(tight, tight_h)) < len(paginate(blocks, hs)) else (blocks, hs)


def paginate(blocks: list[tuple[str, str, int]], heights: list[float]) -> list[tuple[list, float]]:
    """(쪽에 넣을 조각들, 남는 높이). 앞에서부터 쪽을 꽉 채운다(한 쪽에 최대한 많이)."""
    pages: list[tuple[list, float]] = []
    start = 0
    while start < len(blocks):
        end = start + 1
        while end < len(blocks) and group_height(blocks[start:end + 1], heights[start:end + 1]) <= ROOM:
            end += 1
        pages.append((blocks[start:end], ROOM - group_height(blocks[start:end], heights[start:end])))
        start = end
    return pages


def page_body(group: list[tuple[str, str, int]], left: float) -> str:
    """문장 분석 구역 제목(문장 범위)을 붙이고, 남는 높이 일부(문장 사이 최대 MAX_SPREAD px)를 문장 사이 여백으로 준다."""
    nums = [n for _, kind, n in group if kind == "sentence"]
    rng = (f"{nums[0]}~{nums[-1]}번째 문장" if len(nums) > 1 else (f"{nums[0]}번째 문장" if nums else ""))
    gap = min(MAX_SPREAD, max(0.0, left) / max(1, len(nums)))
    out, rows = [], []

    def flush(last: bool = False) -> None:
        if rows:
            out.append(f'<div>{sec_head("문장 분석", rng)}'
                       + "".join(f'<div style="margin-bottom: {0 if last and k == len(rows) - 1 else gap:.0f}px">'
                                 f'{r.replace(f"padding-bottom: {CARD_GAP}px", "padding-bottom: 0", 1) if last and k == len(rows) - 1 else r}</div>'
                                 for k, r in enumerate(rows)) + "</div>")
            rows.clear()

    for html_text, kind, _ in group:
        if kind == "sentence":
            rows.append(html_text)
            continue
        flush()
        out.append(html_text if out else html_text.replace("padding-top: 14px", "padding-top: 0", 1).replace("margin-top: 24px", "margin-top: 0", 1))
    flush(last=True)
    return "".join(out)


# ---------------------------------------------------------------- 먼저 풀기 쪽(분석을 보기 전에 혼자 푼다)

SOLVE_LH = 1.95                                    # 먼저 풀기 지문의 줄 간격(표시하며 읽는 자리)


def solve_body(p: dict) -> str:
    """문제만. 줄 간격을 넓혀 표시하며 읽고, 남는 자리는 비워 둔다."""
    item = original_left(p) or problem_left(p)
    roomy = re.sub(r"line-height: 1[.](?:39|58)", f"line-height: {SOLVE_LH}", item)
    return f'<div style="padding-top: 10px">{roomy}</div>'


# ---------------------------------------------------------------- 단어 리스트 쪽

def digest_pages(d: dict) -> list[tuple[str, str]]:
    """(단계, 본문) 목록: 단어 리스트(유의어·반의어)."""
    words, start, out = d["words"], 0, []
    while start < len(words):
        counts = range(len(words) - start, 0, -1)          # 한 쪽에 들어가는 가장 많은 수
        heights = measure_flow([digest.word_table(words[start:start + n], start + 1) for n in counts])
        n = next((n for n, h in zip(counts, heights) if h <= ROOM - SEC_HEAD_H), 1)
        title = sec_head("단어 리스트", f"{len(words)}개" if not out else f"{start + 1}번부터")
        out.append(("단어", title + digest.word_table(words[start:start + n], start + 1)))
        start += n
    return out


# ---------------------------------------------------------------- 원본 문제 쪽

def passage_text(p: dict) -> str:
    answer = next(t for t, ok, _ in p["question"]["choices"] if ok)
    out = []
    for s in p["sentences"]:
        text = esc(" ".join(c[0] for c in s["chunks"]).replace(" 'll", "'ll"))     # they 'll → they'll
        if p["type"] == "빈칸" and "빈칸" in s["tags"]:
            text = re.sub(rf"\b{re.escape(answer)}\b", '<span style="display: inline-block; width: 120px; '
                          'border-bottom: 1px solid #14181F"></span>', text, count=1)
        out.append(text)
    return " ".join(out)


ANSWER_PANEL_W = 250   # 정답·전체 해석 판 폭(모든 지문 같음 — 사용자: 오른쪽 배치로 통일, 10지문이 모두 한 쪽에 들어가는 너비)


PROBLEM_SIZES = {"body_px": FS_EN, "stem_px": FS_BODY, "num_px": 15, "note_px": FS_SMALL}


class ProblemTypeset(typeset_class()):
    """원본 문제를 왼쪽 칸 폭에 맞춰 시험지 꼴로 조판한다."""

    def __init__(self, subject: str) -> None:
        super().__init__(subject)
        self.s = {**self.s, **PROBLEM_SIZES}

    width = CONTENT_W - ANSWER_PANEL_W - 12

    def column_width(self) -> float:
        return self.width - self.s["num_px"] * 0.95


def original_left(p: dict) -> str | None:
    """시험지 꼴 원본 문제(밑줄·빈칸·(A)(B)(C)·삽입 자리를 문장 번호로 조립). 자료(meta의 originals)에 없으면 None."""
    spec = p.get("original")
    if not spec:
        return None
    built = {**build_item({**spec, "no": p["no"]}, p, spec), "source": p.get("source")}
    return f'<div>{ProblemTypeset("영어").item(built)}</div>'


def problem_left(p: dict) -> str:
    """시험지 꼴 자료가 없을 때의 문제."""
    q = p["question"]
    choices = "".join(f'<div style="display: flex; gap: 6px; white-space: nowrap"><span>{CIRCLED[k]}</span><span>{esc(t)}</span></div>'
                      for k, (t, _, _) in enumerate(q["choices"]))
    return (f'<div><div style="font-size: {FS_BODY}px; font-weight: 700; margin-bottom: 8px">{p["no"]}. '
            f'{esc(q["ask"])}</div><div style="border: 1px solid {INK}; padding: 8px 12px; font-size: {FS_EN}px; '
            f'line-height: 1.58; text-align: justify; text-indent: 1em">{passage_text(p)}</div>'
            f'<div style="font-size: {FS_EN}px; line-height: 1.6; margin-top: 8px">{choices}</div></div>')


def problem_block(p: dict, right: str | None = None) -> str:
    """원본 문제를 시험지처럼 왼쪽에, 정답과 전체 해석은 오른쪽 회색 판에(양쪽 정렬). right: 오른쪽 판을 바꿔 넣을 때."""
    q = p["question"]
    left = original_left(p) or problem_left(p)
    if right is not None:
        return (f'<section>{sec_head("원본 문제", f"{p['no']}번 · {p['score']}점")}<div style="display: grid; '
                f'grid-template-columns: 1fr {ANSWER_PANEL_W}px; gap: 12px">{left}{right}</div></section>')
    full_ko = " ".join(s["ko"] for s in p["sentences"])
    right = (f'<div style="background: {MAIN_TINT}; border: 1px solid {MAIN_SOFT}; border-radius: {RADIUS}px; padding: 12px; font-size: {FS_TEXT}px; '
             f'line-height: 1.5"><div style="font-size: {FS_BODY}px; font-weight: 900; color: {ACC_TEXT}; '
             f'margin-bottom: 8px">정답 {q["answer"]}</div><div style="font-weight: 700; color: {MAIN}; '
             f'margin-bottom: 4px">전체 해석</div><div style="text-align: justify; word-break: normal; line-break: strict">'
             f'{esc(full_ko)}</div></div>')
    return (f'<section>{sec_head("원본 문제", f"{p['no']}번 · {p['score']}점")}<div style="display: grid; '
            f'grid-template-columns: 1fr {ANSWER_PANEL_W}px; gap: 12px">{left}{right}</div></section>')


VOCAB_COLS = (2, 3)      # 어휘 정리 묶음 수 후보: 두 묶음이 기본, 세 묶음은 쪽수가 줄 때만


def vocab_block(p: dict, cols: int = VOCAB_COLS[0]) -> str:
    """어휘 정리: 공통 표 규격, 두(세) 묶음 나란히. 번호(가운데) | 단어(내용 폭, 굵게) | 뜻."""
    n = -(-len(p["vocab"]) // cols)
    wide = cols == 2
    sizes = "44px minmax(112px, max-content) 1fr" if wide else "26px max-content max-content"
    narrow = "" if wide else "; padding-left: 4px; padding-right: 4px; white-space: nowrap"
    cell = f"padding: 4px {8 if wide else 4}px; border-bottom: 1px solid {LINE}; white-space: nowrap"

    def table(items: list, start: int) -> str:
        rows = (f'<div style="{TH}; text-align: center{narrow}">번호</div><div style="{TH}; text-align: center{narrow}">단어</div>'
                f'<div style="{TH}; text-align: center{narrow}">뜻</div>')
        for k, (w, m) in enumerate(items):
            rows += (f'<div style="{cell}; text-align: center; color: {GRAY}">{start + k:02d}</div>'
                     f'<div style="{cell}; font-weight: 700">{esc(w)}</div><div style="{cell}">{esc(m)}</div>')
        return (f'<div style="display: grid; grid-template-columns: {sizes}; '
                f'align-content: start; {TABLE_TOP}">{rows}</div>')
    return (f'<section data-fit="1" style="margin-top: 24px">{sec_head("어휘 정리", f"{len(p['vocab'])}개")}<div style="display: grid; '
            f'grid-template-columns: {"1fr 1fr" if wide else "repeat(3, auto)"}; gap: {24 if wide else 10}px; '
            f'font-size: {FS_SMALL}px; line-height: 1.5">'
            + "".join(table(p["vocab"][i:i + n], i + 1) for i in range(0, len(p["vocab"]), n)) + "</div></section>")


# 출제 포인트 대비 순서(사용자 2026-11-24: 알약 모양 구분은 무슨 뜻인지 모름 → 이름 붙은 줄). 색은 이름 글자에만.
# (이름, 이 줄에 드는 조건, 왜 이 줄인지, 이름 글자색)
POINT_GROUPS = [
    ("A", lambda r: grade_of(r) == "A", "지문에 자리가 뚜렷하고 학교 시험에 자주 나옴", ACC_TEXT),
    ("B", lambda r: grade_of(r) == "B", "어느 설명문에서나 나옴", MAIN),
    ("C", lambda r: grade_of(r) == "C", "자리는 있으나 학교 시험 예시에는 드묾", MAIN),
    ("D", lambda r: grade_of(r) == "D", "갈래가 맞지 않거나 이 지문에 자리가 약함", GRAY),
]


def point_groups(rows: list[dict]) -> list[tuple[str, list[dict], str, str]]:
    """판정 결과를 대비 순서 네 줄로 나눈다: [(이름, 해당 유형들, 이유, 이름 글자색)]."""
    return [(name, [r for r in rows if test(r)], why, fg) for name, test, why, fg in POINT_GROUPS]


def group_row(name: str, items: list[dict], why: str, fg: str) -> str:
    """대비 단계 한 줄: 이름 칸 | 유형들(굵게) | 이유(회색). 이유는 따로 칸이라 모든 줄이 같은 선에서 왼쪽 정렬."""
    dim = name == "D"
    names = " · ".join(r["type"] for r in items) or "없음"
    head = f"{ROW_HEAD}; color: {fg}" + (f"; background: {ACC_TINT}" if name == "A" else "")
    return (f'<div style="{head}">{name}</div><div style="{TD}; font-weight: {400 if dim else 700}; '
            f'color: {GRAY if dim else INK}">{esc(names)}</div>'
            f'<div style="{TD}; font-size: {FS_NOTE}px; color: {GRAY}; white-space: nowrap">{esc(why)}</div>')


def type_pills(p: dict) -> str:
    """출제 포인트: 대비 순서대로 네 줄(A → B → C → D)."""
    rows = "".join(group_row(*g) for g in point_groups(judge(p)))
    return (f'<div style="display: grid; grid-template-columns: {ROW_LABEL_W}px 1fr max-content; font-size: {FS_SMALL}px; '
            f'line-height: 1.5; {TABLE_TOP}">{rows}</div>')


BASIS_COLS = "128px 1fr 84px 176px"   # 유형 | 이 지문의 근거 + 성취기준 | 교육청 예시 수 | 기출 단서


def stat_lines(r: dict) -> list[str]:
    """기출 단서를 한 줄에 하나씩: '재진술 연결어 19% (전체 15%)'. 쪼개져 외톨이 줄이 생기지 않게."""
    parts = re.sub(r"^기출 \S+ 지문 중 ", "", r["stat"]).split(", ")
    return [re.sub(r"\(전체", " (전체", x) for x in parts if x]


def basis_block(p: dict) -> str:
    """출제 포인트 판정표: 'A' 유형별 근거. 나머지 단계(기본·추가·제외)는 한 장 요약 쪽 표에만(같은 내용 두 번 싣지 않음)."""
    rows = judge(p)
    used = [r for r in rows if r["common"] and r["level"] in ("강함", "가능")]
    has_stat = any(stat_lines(r) for r in used)             # 기출 단서가 하나도 없으면 그 열을 두지 않는다
    head = (f'<div style="{TH}; text-align: center">유형</div><div style="{TH}; text-align: center">이 지문의 근거 · 성취기준</div>'
            f'<div style="{TH}; text-align: center; white-space: nowrap">교육청 예시</div>'
            + (f'<div style="{TH}; text-align: center">기출 단서</div>' if has_stat else ""))
    body = ""
    for r in used:
        name = esc(r["type"]) + ("" if r["level"] == "강함" else f' ({esc(r["level"])})')
        rule = f'<span style="font-size: {FS_ANNOT}px; color: {ACC_TEXT}">규정상 필수</span>' if r["rule"] else ""
        stats = "".join(f'<span style="white-space: nowrap">{esc(x)}</span>' for x in stat_lines(r)) or "—"
        count = f'{r["official_n"]}문항' if r["official_n"] else "—"
        body += (f'<div style="{ROW_HEAD}; color: {MAIN}; white-space: nowrap">{name}{rule}</div>'
                 f'<div style="{TD}"><span>{esc(r["where"])}</span>'
                 f'<span style="font-size: {FS_CAP}px; color: {GRAY}">{esc(r["std"])}</span></div>'
                 f'<div style="{TD}; align-items: center; font-weight: 700">{count}</div>'
                 + (f'<div style="{TD}; font-size: {FS_CAP}px">{stats}</div>' if has_stat else ""))
    cols = BASIS_COLS if has_stat else BASIS_COLS.rsplit(" ", 1)[0]
    note = "기출 단서 = 이 유형 기출 지문 중 비율 (전체 평균)" if has_stat else ""
    return (f'<section style="margin-top: 16px">{sec_head("출제 포인트 판정 · A등급", note)}'
            f'<div style="display: grid; grid-template-columns: {cols}; font-size: {FS_SMALL}px; '
            f'line-height: 1.5; {TABLE_TOP}">{head}{body}</div>'
            f'</section>')





def original_bodies(p: dict) -> list[str]:
    """원본 문제 쪽. 긴 지문이라 판정표가 한 쪽에 안 들어가면 판정표를 다음 쪽으로 넘긴다."""
    problem, basis = problem_block(p), basis_block(p)
    room = ROOM + 6                      # 쪽 안쪽 높이(바닥글 위 여유 8 중 2만 남김)
    return [problem + basis] if sum(measure_flow([problem, basis])) <= room else [problem, basis]


# ---------------------------------------------------------------- 한 장 요약

def qa_table(branches: list) -> str:
    """핵심 질문과 답: 왼쪽 질문(이름 칸), 오른쪽 답(가리고 스스로 답해 보는 용도)."""
    rows = "".join(f'<div style="{ROW_HEAD}; color: {MAIN}">{esc(q)}</div>'
                   f'<div style="{TD}">{esc(" · ".join(items))}</div>' for q, items in branches)
    return (f'<div style="display: grid; grid-template-columns: {ROW_LABEL_W}px 1fr; font-size: {FS_SMALL}px; '
            f'line-height: 1.5; {TABLE_TOP}">{rows}</div>')


KEYWORD_COLS_MAX = 5


def keyword_grid(words: list) -> str:
    """핵심어: 같은 너비 칸에 고르게(줄마다 칸 수가 같아 한 개만 아래로 처지지 않음). 칸마다 위 우리말 · 아래 영어."""
    rows_n = -(-len(words) // KEYWORD_COLS_MAX)
    cols = -(-len(words) // rows_n)
    cells = "".join(
        f'<div style="padding: 8px; text-align: center; border-bottom: 1px solid {LINE}; line-height: 1.35">'
        f'<div style="font-size: {FS_BODY}px; font-weight: 700; color: {MAIN}">{esc(ko)}</div>'
        f'<div style="font-size: {FS_CAP}px; color: {GRAY}; margin-top: 2px">{esc(en)}</div></div>'
        for k, (ko, en) in enumerate(words))
    return (f'<div style="display: grid; grid-template-columns: repeat({cols}, 1fr); '
            f'border-top: 1.5px solid {MAIN}">{cells}</div>')


def recap_top(p: dict) -> str:
    r = p["recap"]
    title = (f'<div style="font-size: {FS_TITLE}px; font-weight: 900; color: {INK}; line-height: 1.3">'
             f'{esc(p["title_ko"])}</div><div style="display: flex; justify-content: space-between; '
             f'font-size: {FS_SMALL}px; color: {GRAY}; margin: 4px 0 16px; padding-bottom: 8px; '
             f'border-bottom: 1px solid {LINE}"><span>{esc(p["title_en"])}</span>'
             f'<span>공부한 날 &nbsp;20 &nbsp;&nbsp;&nbsp;.&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;.</span></div>')
    subject = (f'{sec_head("주제")}<div style="font-size: {FS_EN}px; font-weight: 700; line-height: 1.55; '
               f'">{esc(p["gist"])}</div>')
    keywords = f'{sec_head("핵심어", top=16)}{keyword_grid(r["keywords"])}'
    flow = f'{sec_head("글의 흐름", top=16)}{flow_line(p["flow"])}'
    return title + subject + keywords + flow




MID_COLS = ("0.8fr 1.2fr", "1fr 1fr", "1.2fr 0.8fr")      # 핵심 문장 : 요약 너비 후보(실제 높이가 가장 짧은 것을 고름)


def recap_core(p: dict, cols: str = MID_COLS[0]) -> str:
    """한 장 요약의 메모 앞까지(주제 → 핵심어 → 흐름 → 핵심 문장·요약 → 핵심 질문과 답 → 출제 포인트)."""
    r = p["recap"]
    qs = p["sentences"][r["quote"] - 1]
    quote = (f'<div>{sec_head("핵심 문장", f"{qs['n']}번째 문장")}<div style="font-size: {FS_BODY}px; line-height: 1.6; '
             f'font-style: italic">“{esc(" ".join(c[0] for c in qs["chunks"]))}”</div>'
             f'<div style="font-size: {FS_SMALL}px; line-height: 1.6; color: {GRAY}; margin-top: 8px">'
             f'{esc(qs["ko"])}</div></div>')
    summary = (f'<div>{sec_head("요약")}' + "".join(
        f'<div style="display: flex; gap: 8px; font-size: {FS_SMALL}px; line-height: 1.6; margin-bottom: 4px">'
        f'<b style="color: {ACC_TEXT}; flex: none">{k + 1:02d}</b><span>{esc(x)}</span></div>'
        for k, x in enumerate(r["bullets"])) + "</div>")
    mid = f'<div style="display: grid; grid-template-columns: {cols}; gap: 24px; margin-top: 16px">{quote}{summary}</div>'
    qa = (f'<div style="margin-top: 16px">{sec_head("핵심 질문", "오른쪽을 가리고 답해 보기")}'
          f'{qa_table(r["map"]["branches"])}</div>')
    points = f'<div style="margin-top: 16px">{sec_head("출제 포인트", "A부터 대비 순서 · 근거는 원본 문제 쪽 판정표")}{type_pills(p)}</div>'
    return f'{recap_top(p)}{mid}{qa}{points}'


def recap_body(p: dict) -> str:
    """복습용 한 장: 높이가 가장 짧은 너비 비율."""
    heights = measure_flow([recap_core(p, c) for c in MID_COLS])
    best = min(range(len(heights)), key=lambda i: heights[i])
    if heights[best] > ROOM + SPARE:
        raise ValueError(f'{p["no"]}번 한 장 요약이 한 쪽을 {heights[best] - ROOM - SPARE:.0f}px 넘음(요약이나 핵심 질문을 줄일 것)')
    return f'<section style="display: flex; flex-direction: column; flex: 1">{recap_core(p, MID_COLS[best])}</section>'


# ---------------------------------------------------------------- 캔버스

def check_original(p: dict, spec: dict) -> None:
    """원본 문제 꼴이 이 지문의 것인지: 지문의 문장을 빠짐없이 한 번씩 쓰는지 본다(다른 시험의 같은 번호를 막는다)."""
    made = spec.get("build", {})
    groups = [n for ns in made.get("groups", {}).values() for n in ns]
    used = [n for n in [*made.get("given", []), *(groups or made.get("order", []))] if n not in made.get("extra", {})]
    if made and sorted(used) != [s["n"] for s in p["sentences"]]:
        raise ValueError(f'{p["no"]}번 원본 문제 꼴: 문장 {sorted(used)}, 지문 문장 {[s["n"] for s in p["sentences"]]} (meta의 originals가 이 시험의 것인지 확인)')


def prepare(data: dict, folder: Path) -> tuple[dict, dict]:
    """(출처·원본 문제 꼴을 붙인 자료, 번호 → 문장 정리 자료). folder: 지문 자료가 있는 폴더."""
    meta = data["meta"]
    nos = [str(p["no"]) for p in data["passages"]]
    if twice := sorted({n for n in nos if nos.count(n) > 1}):
        raise ValueError(f"같은 번호의 지문이 둘: {twice}")
    originals = json.loads((folder / meta["originals"]).read_text(encoding="utf-8")) if meta.get("originals") else {}
    digests = {p["no"]: d for p in data["passages"] if (d := digest.load_digest(folder, p["no"]))}
    passages = []
    for p in data["passages"]:
        spec = originals.get(str(p["no"]))
        if spec:
            check_original(p, spec)
        passages.append({**p, "source": f'{meta["exam"]} {p["no"]}번', "original": spec})
    return {**data, "passages": passages}, digests


def main(data_path: str, root: str, only: str = "") -> None:
    """only: 쉼표로 이은 지문 번호(비우면 모두)."""
    path = Path(data_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if only:
        wanted = only.split(",")
        data = {**data, "passages": [p for p in data["passages"] if str(p["no"]) in wanted]}
        if len(data["passages"]) != len(wanted):
            raise ValueError(f"자료에 없는 번호가 있음: {only}")
    from docs import build
    files, rows, docs = build(data, path.resolve().parent)
    write_canvas(files, rows, data["meta"], root, docs)


def write_canvas(files: dict[str, tuple[str, str]], rows: list[list[str]], meta: dict, root: str, docs: list[dict] | None = None) -> None:
    """쪽 파일들과 canvas.json을 캔버스 폴더에 쓴다(rows: 캔버스에 놓을 줄마다 파일 이름, docs: 줄마다 {문서 이름, 지문 차례, 파일}. 없으면 줄마다 이름을 준다)."""
    proj = Path(root) / "project"
    proj.mkdir(parents=True, exist_ok=True)
    old = proj / "canvas.json"
    created = (json.loads(old.read_text(encoding="utf-8"))["createdOnFiles"] if old.exists() else
               {"v": 1, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    boards = {name: {"x": c * (A4_W + 80), "y": r * (A4_H + 120), "w": A4_W, "h": A4_H,
                     "title": files[name][0], "paper": "a4"}
              for r, names in enumerate(rows) for c, name in enumerate(names)}
    width = max(len(r) for r in rows) * (A4_W + 80) - 80
    index = {"v": 3, "createdOnFiles": created, "title": meta["canvas_title"], "launch": {"view": "canvas"},
             "pages": [], "boards": boards, "order": list(files),
             "notes": {"heading": {"x": 0, "y": -300, "text": meta["canvas_note"], "kind": "title1", "maxW": width}},
             "designSystems": [], **({"docs": docs} if docs else {})}
    for f in proj.glob("*.dc.html"):
        if f.name not in files:
            f.unlink()
    (proj / "canvas.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    for name, (_, text) in files.items():
        (proj / name).write_text(text, encoding="utf-8")
    print("만듦:", ", ".join(["canvas.json", *files]))


if __name__ == "__main__":
    main(*sys.argv[1:4])
