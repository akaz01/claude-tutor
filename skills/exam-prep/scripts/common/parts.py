"""영어 지문분석 — 쪽을 이루는 조각들 (claude-tutor 고유 디자인).

들어가는 요소(학원 자료에서 확인한 구성): 지문 제목·요지·줄거리·글의 흐름, 문장마다 위 성분·아래 뜻·구절 괄호·
문법 번호, 해석, 문법 설명, 어법 선택, 어휘, 출제 표시·해설, 정답 근거와 선지 풀이.
겉모습은 참고 자료와 겹치지 않게 새로 그렸다(2026-11-24 사용자: "표절이나 카피 시비가 안걸리게",
"들어갈 요소들을 살려서 우리만의 것으로 재창조"):
  둥근 머리 상자·옆 탭·빨간 따옴표 뜻·빨간 틀 꼬리표·CHECK 칩·연필 아이콘·정답/오답 칩·체크박스 칸을 쓰지 않는다.
UI 정비(ui-ux-pro-max: 스위스 미니멀): 글자 크기 7단계(FS_*), 간격 4의 배수, 모든 구역 제목은 sec_head 하나로.
"""
from __future__ import annotations

import os
import random
import re

from sheet_page import esc
from theme import THEMES

# ---- 디자인 토큰 (색은 과목별 묶음 theme.py)
SUBJECT = os.environ.get("TUTOR_SUBJECT", "영어")      # 과목 바꾸기(국어·수학 생성기가 부품을 가져다 쓸 때)
_T = THEMES[SUBJECT]
MAIN, MAIN_SOFT, MAIN_TINT, PANEL = _T["main"], _T["soft"], _T["tint"], _T["panel"]
ACC, ACC_TEXT, ACC_TINT, ACC_SOFT = _T["acc"], _T["acc_text"], _T["acc_tint"], _T["acc_soft"]
INK, GRAY, LINE = "#14181F", "#4B5363", "#D7DCE4"
ROLE = ACC_TEXT                    # 아래 성분: 강조색 글자
# 쪽 아래 왼쪽의 업체명·라이선스 글. 사용자 2026-11-26 "아직 사이트명(업체명)을 정하지 않았어. 추후에 우리의 제작자료에 라이센스를 넣을 예정":
# 정해지면 여기 한 곳만 채운다(문구는 사용자 승인 뒤). 비어 있으면 아무것도 싣지 않는다.
LICENSE = ""


def license_mark() -> str:
    return f"<span>{esc(LICENSE)}</span>"
# 글자 크기는 다섯 단계뿐(사용자 2026-11-24 "텍스트 크기가 규칙이 없어"). 한 줄 안에서는 크기를 섞지 않고 굵기·색으로 나눈다.
FS_NOTE = 11      # 보조: 단어 위 뜻, 성분 기호, 표 머리, 회색 설명, 구역 메모
FS_TEXT = 13      # 본문: 해석, 문법 풀이, 표 내용, 해석·출제 띠
FS_EN, FS_SEC, FS_TITLE = 14, 17, 22     # 영어 지문 / 구역 이름·문장 번호 / 쪽 제목
FS_ANNOT = FS_CAP = FS_NOTE              # 예전 이름 → 보조 단계
FS_SMALL = FS_BODY = FS_TEXT             # 예전 이름 → 본문 단계
RADIUS = 4
CIRCLED = "①②③④⑤⑥⑦⑧⑨"
CONTENT_W = 714
SEC_HEAD_H = 32                    # 구역 제목 한 줄 높이(쪽 나누기 계산용)
# ---- 표·이름 칸 공통 규격(전문가 검토 2026-11-24: 표 머리·이름 칸 너비·여백을 문서 전체에서 하나로)
LABEL_W = 64                       # 짧은 이름 칸(정답·근거·요지·해석·출제)
ROW_LABEL_W = 144                  # 표의 첫 칸(유형·질문·대비 단계)
CELL_PAD = "5px 8px"               # 표 칸 안 여백
TABLE_TOP = f"border-top: 1.5px solid {MAIN}"
TD = f"padding: {CELL_PAD}; border-bottom: 1px solid {LINE}; display: flex; flex-direction: column; justify-content: center"
TH = (f"word-break: keep-all; padding: 5px 8px; background: {MAIN_TINT}; color: {MAIN}; font-weight: 700; font-size: {FS_CAP}px; "
      f"border-bottom: 1px solid {MAIN_SOFT}")
ROW_HEAD = f"{TD}; word-break: keep-all; align-items: center; text-align: center; background: {MAIN_TINT}; font-weight: 700"
CLAUSE_START = re.compile(r"^(which|that|who|whom|whose|where|when|if|because|so that|while|although|as|whether)\b",
                          re.I)
GLOSS_LINE = FS_NOTE                 # 지문 줄의 위 성분·아래 뜻


# ---------------------------------------------------------------- 공통 조각

def sec_head(text: str, note: str = "", top: int = 0) -> str:
    """모든 쪽이 같이 쓰는 구역 제목: 주황 짧은 막대 · 굵은 이름 · 가는 선 · 오른쪽 작은 설명."""
    note_html = (f'<span style="font-size: {FS_CAP}px; color: {GRAY}; white-space: nowrap">{esc(note)}</span>'
                 if note else "")
    return (f'<div style="display: flex; align-items: center; gap: 8px; height: 20px; margin: {top}px 0 12px">'
            f'<span style="flex: none; width: 4px; height: 14px; background: {ACC}"></span>'
            f'<b style="font-size: {FS_BODY}px; color: {MAIN}; white-space: nowrap">{esc(text)}</b>'
            f'<span style="flex: 1; border-top: 1px solid {MAIN_SOFT}"></span>{note_html}</div>')


def task_head(name: str, ask: str) -> str:
    """연습 구역 머리: 네모 이름표 + 바로 오른쪽에 발문(사용자 2026-11-25 "박스를 치고 오른쪽에 발문을 붙여서 잘보이게"). 높이는 SEC_HEAD_H."""
    return (f'<div style="display: flex; align-items: center; gap: 12px; height: 26px; margin-bottom: 6px">'
            f'<b style="flex: none; background: {MAIN}; color: #FFFFFF; font-size: {FS_EN}px; line-height: 26px; padding: 0 14px; border-radius: {RADIUS}px; '
            f'white-space: nowrap">{esc(name)}</b><b style="font-size: {FS_EN}px; color: {INK}; white-space: nowrap">{esc(ask)}</b></div>')


SHORT_CELL = 20                    # 열의 글이 모두 이 글자 수 이하이면 가운데, 긴 글이 있으면 왼쪽


def centered_cols(rows: list[list], plain=str) -> set[int]:
    """가운데로 맞출 열: 모든 칸의 글이 SHORT_CELL자 이하인 열. plain: 칸 → 보이는 글자."""
    width = min((len(r) for r in rows), default=0)
    return {k for k in range(1, width) if all(len(plain(r[k])) <= SHORT_CELL for r in rows)}


def band(width: int) -> str:
    """머리 아래 두 색 띠(강조색 width px + 주색)의 스타일."""
    return f"box-sizing: border-box; background: {MAIN}; border-left: {width}px solid {ACC}"


def date_name(width: int) -> str:
    """머리 오른쪽: 위 날짜, 아래 이름(사용자: 반·번호 칸은 두지 않음)."""
    line = f"border-bottom: 1px solid {INK}; width: {width}px; height: 18px"
    return (f'<div style="display: grid; grid-template-columns: auto auto; column-gap: 6px; row-gap: 4px; align-items: end; '
            f'font-size: {FS_NOTE}px; color: {GRAY}"><span>날짜</span><span style="{line}"></span><span>이름</span><span style="{line}"></span></div>')


def pill(text: str, filled: bool) -> str:
    style = (f"background: {MAIN}; color: #FFFFFF; border: 1px solid {MAIN}" if filled
             else f"background: #FFFFFF; color: {GRAY}; border: 1px solid {LINE}")
    return (f'<span style="display: inline-block; {style}; font-size: {FS_SMALL}px; padding: 2px 10px; '
            f'border-radius: 999px; white-space: nowrap">{esc(text)}</span>')


def kv_rows(rows: list[tuple[str, str, bool]]) -> str:
    """이름 | 내용 두 칸 줄(요지·줄거리·정답·근거). bold=True면 내용 굵게."""
    html = "".join(f'<b style="color: {MAIN}; font-size: {FS_SMALL}px">{esc(k)}</b>'
                   f'<span style="{"font-weight: 700; " if bold else ""}">{esc(v)}</span>' for k, v, bold in rows)
    return (f'<div style="display: grid; grid-template-columns: {LABEL_W}px 1fr; row-gap: 4px; column-gap: 0; '
            f'font-size: {FS_BODY}px; line-height: 1.6; align-items: baseline">{html}</div>')


def head_bold(item: str) -> str:
    """'제목: 설명' → 제목 굵게 + 줄표."""
    item = item.replace(" ×", " ×")          # ×만 다음 줄로 넘어가지 않게 앞말에 붙인다
    if ":" in item:
        title, rest = item.split(":", 1)
        return f'<b>{esc(title)}</b> —{esc(rest)}'
    return esc(item)


# ---------------------------------------------------------------- 문장: 위 성분 · 영어 · 아래 뜻

def grammar_marks(s: dict) -> dict[int, list[int]]:
    """문법 설명 앞부분의 영어 낱말로, 그 설명이 가리키는 덩어리를 찾는다."""
    marks: dict[int, list[int]] = {}
    texts = [c[0].lower() for c in s["chunks"]]
    for k, g in enumerate(s["grammar"]):
        run = re.search(r"[A-Za-z][A-Za-z'\-]*(?:\s+[A-Za-z'\-]+){0,2}", g)
        if not run:
            continue
        words = run.group(0).lower().split()
        cands = [" ".join(words[:2])] + words if len(words) > 1 else words
        for cand in cands:
            hit = next((i for i, t in enumerate(texts) if re.search(rf"(?<![a-z']){re.escape(cand)}(?![a-z'])", t)),
                       None)
            if hit is not None:
                marks.setdefault(hit, []).append(k)
                break
    return marks


def split_gloss(gloss: str, parts: list[str]) -> list[str]:
    """긴 덩어리의 뜻을 영어 조각 길이 비율대로 낱말 단위로 나눈다."""
    if "|" in gloss:                                    # 뜻에 나눌 자리(|)가 적혀 있으면 그대로 나눈다
        pieces = [x.strip() for x in gloss.split("|")]
        if len(pieces) == len(parts):
            return pieces
        gloss = " ".join(pieces)
    if len(parts) == 1:
        return [gloss]
    words = gloss.split()
    total_en = sum(len(x) for x in parts)
    total_ko = sum(len(w) for w in words)
    out, i, done_en = [], 0, 0
    for k, piece in enumerate(parts):
        done_en += len(piece)
        if k == len(parts) - 1:
            out.append(" ".join(words[i:]))
            break
        goal = total_ko * done_en / total_en
        take = []
        while i < len(words) and sum(len(w) for w in words[:i]) + len(words[i]) / 2 <= goal:
            take.append(words[i])
            i += 1
        out.append(" ".join(take))
    return out


def label(text: str, place: str, top: bool) -> str:
    edge = "top: -13px" if top else "bottom: -12px"
    color, weight = (ROLE, 700) if top else (MAIN, 500)          # 위 성분, 아래 뜻(사용자 2026-11-26)
    return (f'<span style="position: absolute; {place}; {edge}; font-size: {GLOSS_LINE}px; font-weight: {weight}; '
            f'color: {color}; line-height: 12px; letter-spacing: -0.2px">{esc(text)}</span>')


KEY_TINT = "#FBE3B5"                             # 찍어 줄 말의 바탕(흑백에서도 옅은 회색으로 보임)
NUM_BADGE = 15     # 문법 풀이 번호·품사 동그라미 지름(px)
POS_FS = 9.5       # 품사 동그라미 속 글자


def pos_badge(pos: str) -> str:
    """품사 한 글자를 동그라미 안에(명·동·형·부·구)."""
    return (f'<span style="display: inline-flex; align-items: center; justify-content: center; width: {NUM_BADGE}px; height: {NUM_BADGE}px; '
            f'border-radius: 50%; border: 1px solid {GRAY}; box-sizing: border-box; color: {GRAY}; font-size: {POS_FS}px; font-weight: 500; '
            f'line-height: 1; vertical-align: 1px">{esc(pos)}</span>')


def num_badge(n: int, lift: bool = False) -> str:
    """문법 풀이 번호: 강조색 테두리 동그라미 + 같은 색 숫자(채우지 않음 — 사용자: 원 안에 진한 색은 지저분). 문장 속 단어 앞과 아래 풀이 목록에 같은 모양으로 붙여 짝을 보인다."""
    raise_ = "vertical-align: 2px; " if lift else "vertical-align: 1px; "
    return (f'<span style="display: inline-flex; align-items: center; justify-content: center; width: {NUM_BADGE}px; '
            f'height: {NUM_BADGE}px; border-radius: 50%; border: 1px solid {ACC_TEXT}; box-sizing: border-box; background: #FFFFFF; '
            f'color: {ACC_TEXT}; font-size: {FS_NOTE}px; '
            f'font-weight: 700; line-height: 1; flex: none; {raise_}">{n + 1}</span>')


CHUNK_GAP_W = 8
CHUNK_GAP = f'<span style="display: inline-block; width: {CHUNK_GAP_W}px"></span> '


def chunk_weight(role: str | None) -> str:
    return f"font-weight: 900; color: {MAIN}; " if role == "V" else ""


def chunk_words(text: str, role: str | None, nums: list[int]) -> list[str]:
    """덩어리의 낱말 조각들: 첫 낱말에 문법 번호와 여는 괄호, 끝 낱말에 닫는 괄호."""
    sup = f'<span style="margin-right: 2px">{"".join(num_badge(n, lift=True) for n in nums)}</span>' if nums else ""
    clause = CLAUSE_START.match(text) and role not in ("S", "V")
    left, right = ("[", "]") if clause else ("(", ")") if role == "M" else ("", "")
    paren = lambda ch: f'<span style="color: {GRAY}">{ch}</span>' if ch else ""          # noqa: E731
    words = [esc(w) for w in text.split()]
    words = [sup + paren(left) + words[0], *words[1:]]
    return [*words[:-1], words[-1] + paren(right)]


def bare_word(w: str) -> str:
    return w.lower().replace("’", "'").strip(".,;:!?()[]\"“”—")


def key_words(s: dict) -> set[tuple[int, int]]:
    """찍어 줄 말(s["mark"])이 놓인 (덩어리, 낱말) 자리. 문장에 없는 말이면 멈춘다."""
    spots = [(c, k, bare_word(w)) for c, (text, _) in enumerate(s["chunks"]) for k, w in enumerate(text.split())]
    out: set[tuple[int, int]] = set()
    for phrase in s.get("mark", []):
        want = [bare_word(w) for w in phrase.split()]
        at = next((i for i in range(len(spots)) if [x[2] for x in spots[i:i + len(want)]] == want), None)
        if at is None:
            raise ValueError(f'{s["n"]}번 문장: 표시할 말 "{phrase}"이 문장에 없음')
        out |= {(c, k) for c, k, _ in spots[at:at + len(want)]}
    return out


def lit_words(words: list[str], lit: list[bool]) -> str:
    """찍어 줄 말은 이어서 한 바탕색으로(낱말 너비는 그대로)."""
    out, run = [], []

    def flush() -> None:
        if run:
            out.append(f'<span style="background: {KEY_TINT}; padding: 1px 2px; margin: 0 -2px">{" ".join(run)}</span>')
            run.clear()
    for w, on in zip(words, lit):
        if on:
            run.append(w)
        else:
            flush()
            out.append(w)
    flush()
    return " ".join(out)


def piece_html(s: dict, pc: dict, marks: dict[int, list[int]]) -> str:
    """줄 안의 조각 하나: 첫 조각 위에 성분, 아래에 뜻."""
    c, (start, end) = pc["chunk"], pc["words"]
    text, role = s["chunks"][c]
    keys = key_words(s)
    body = lit_words(chunk_words(text, role, marks.get(c, []))[start:end], [(c, k) in keys for k in range(start, end)])
    labels = label(pc["gloss"], "left: -20px; right: -20px; text-align: center; white-space: nowrap", False) if pc["gloss"] else ""
    if start == 0 and role in ("S", "V", "O", "C"):
        labels += label(role, "left: 0; right: 0; text-align: center", True)
    return f'<span style="position: relative; white-space: nowrap; {chunk_weight(role)}padding: 0 {pc["pad"]:.2f}px">{labels}{body}</span>'


def sentence_line(s: dict) -> str:
    """문장의 줄들(flowline.laid가 줄 나눔을 붙인 자료)."""
    glosses = s["lit"].split(" / ")
    if len(glosses) != len(s["chunks"]):
        raise ValueError(f'{s["n"]}번 문장: 끊어 읽기 뜻 {len(glosses)}개, 덩어리 {len(s["chunks"])}개')
    marks = grammar_marks(s)
    def one(line: dict) -> str:
        body = CHUNK_GAP.join(piece_html(s, pc, marks) for pc in line["pieces"])
        return f'<span style="letter-spacing: -{line["squeeze"]}px">{body}</span>' if line["squeeze"] else body
    return "<br>".join(one(line) for line in s["lines"])


# ---------------------------------------------------------------- 어법: 문장마다 하나씩 이어지는 목록

MARKS = "가나다라마"
CHOICE_SLOT = re.compile(r"\(\s*([^()]+?) / ([^()]+?)\s*\)([.,;:!?]*)")          # ( A / B ): 빗금 양쪽에 빈칸이 있어야 고르는 자리


def answers_of(check: dict) -> list[str]:
    return [a.strip() for a in check["a"].split("·")]


def slot_errors(check: dict) -> list[str]:
    """어법 문항의 꼴: 고르는 자리 수 = 답 수, 자리마다 보기 둘, 답은 보기 안에."""
    slots, answers = [m.groups()[:2] for m in CHOICE_SLOT.finditer(check["q"])], answers_of(check)
    bad = [] if 1 <= len(slots) <= len(MARKS) else [f"고르는 자리 {len(slots)}개(1~{len(MARKS)}개)"]
    bad += [f"고르는 자리 {len(slots)}개, 답 {len(answers)}개"] if len(slots) != len(answers) else []
    bad += [f'보기가 둘이 아님({" / ".join(pair)})' for pair in slots if any(" / " in o for o in pair)]
    return bad + [f'답 "{a}"이 보기에 없음' for pair, a in zip(slots, answers) if a not in pair]


def balanced(sentences: list[dict]) -> list[dict]:
    """정답이 ①과 ②에 고르게 놓이도록 보기 차례를 정한 새 문장들(자료가 같으면 늘 같은 차례)."""
    total = sum(len(answers_of(s["check"])) for s in sentences)
    spots = [k % 2 for k in range(total)]
    random.Random(" ".join(s["check"]["q"] for s in sentences)).shuffle(spots)
    places = iter(spots)
    out = []
    for s in sentences:
        if bad := slot_errors(s["check"]):
            raise ValueError(f'{s["n"]}번 문장 어법: ' + ", ".join(bad))
        answers = iter(answers_of(s["check"]))

        def put(m: re.Match) -> str:
            right, one, two = next(answers), m[1], m[2]
            wrong = two if right == one else one
            pair = (right, wrong) if next(places) == 0 else (wrong, right)
            return f"( {pair[0]} / {pair[1]} ){m[3]}"
        out.append({**s, "check": {**s["check"], "q": CHOICE_SLOT.sub(put, s["check"]["q"])}})
    return out


def point_text(ask: str) -> str:
    """묻는 점(여럿이면 쉼표로)."""
    return esc(", ".join(x.strip() for x in re.split(r"\s+/\s+|\s+·\s+", ask) if x.strip()))


def choice_lines(q: str) -> tuple[str, str]:
    """'( A / B )' 자리를 비운 문장과 고를 말 줄. 빈칸이 둘 이상일 때만 (가)·(나)를 붙인다."""
    options: list[list[str]] = []
    several = len(CHOICE_SLOT.findall(q)) > 1

    def mark(k: int, gap: int = 0) -> str:
        return f'<b style="color: {ACC_TEXT}; margin-right: {gap}px">({MARKS[k]})</b>' if several else ""

    def blank(m: re.Match) -> str:
        options.append([m.group(1), m.group(2)])
        return (f'<span style="white-space: nowrap">{mark(len(options) - 1)}'
                f'<span style="display: inline-block; width: {48 if several else 64}px; border-bottom: 1.5px solid {INK}; '
                f'margin: 0 3px 0 2px"></span>{m.group(3)}</span>')
    sentence = CHOICE_SLOT.sub(blank, esc(q))
    picks = "".join(f'<span style="white-space: nowrap">{mark(k, 8)}'
                    + "".join(f'<span style="margin-right: 18px"><span style="color: {GRAY}">{CIRCLED[n]}</span> {o}</span>' for n, o in enumerate(opts)) + "</span>"
                    for k, opts in enumerate(options))
    return sentence, picks


def practice_item(s: dict) -> str:
    """번호 | 문장 / 고를 말 …… 묻는 점."""
    sentence, picks = choice_lines(s["check"]["q"])
    return (f'<div style="display: grid; grid-template-columns: 34px 1fr; align-items: baseline; padding: 9px 0; border-bottom: 1px solid {LINE}; '
            f'font-size: {FS_TEXT}px; line-height: 1.6"><b style="color: {MAIN}; font-size: {FS_BODY}px">{s["n"]:02d}</b><div style="min-width: 0">'
            f'<div style="text-align: left; text-wrap: wrap">{sentence}</div>'
            f'<div style="display: flex; align-items: baseline; flex-wrap: wrap; column-gap: 10px; margin-top: 2px">{picks}'
            f'<span style="margin-left: auto; color: {GRAY}; font-size: {FS_CAP}px; white-space: nowrap">{point_text(s["check"]["ask"])}</span></div></div></div>')


PRACTICE_HEAD_H = 16 + SEC_HEAD_H     # 어법 연습 구역 제목(위 여백 포함) 높이


def practice_head(top: bool = False) -> str:
    return f'<div style="padding-top: {0 if top else 16}px">{task_head("어법", "빈칸에 알맞은 말을 고르세요.")}</div>'


def practice_rows(p: dict) -> list[str]:
    """지문의 어법 선택을 한 문제씩 이어서(쪽의 남는 자리부터 채우게 나눔). 정답은 practice_key가 원본 문제(정답) 쪽에."""
    return [f"<section>{practice_item(s)}</section>" for s in balanced(p["sentences"])]


def practice_key(p: dict) -> str:
    """어법 문제의 정답 한 줄(문제와 다른 쪽에 싣는다)."""
    sents = p["sentences"]
    keys = []
    for s in sents:
        answers = answers_of(s["check"])
        keys.append(f'<span style="white-space: nowrap"><b style="color: {MAIN}">{s["n"]:02d}</b> ' + " ".join(
            f'({MARKS[k]}) {esc(a)}' if len(answers) > 1 else esc(a) for k, a in enumerate(answers)))
    shown = [f'{k} &nbsp;·&nbsp;</span>' for k in keys[:-1]] + [f"{keys[-1]}</span>"]          # 가운뎃점이 줄 앞에 오지 않게 앞말에 붙인다
    return (f'<section style="padding-top: 14px">{sec_head("어법 정답")}<div style="font-size: {FS_TEXT}px; line-height: 1.7; text-align: left">'
            f'{" ".join(shown)}</div></section>')


# ---------------------------------------------------------------- 지문 개요: 제목·요지·줄거리·글의 흐름

def flow_line(flow: list, unit: str = "번째 문장") -> str:
    """번호 원을 가는 선으로 이은 흐름 도식(지문분석 첫 쪽·한 장 요약 공용)."""
    cols = len(flow)
    dots = "".join(
        f'<div style="text-align: center; word-break: keep-all; padding: 0 8px">'
        f'<div style="width: 24px; height: 24px; margin: 0 auto; border-radius: 50%; background: #FFFFFF; border: 1.5px solid {MAIN}; '
        f'color: {MAIN}; box-sizing: border-box; font-size: {FS_SMALL}px; font-weight: 700; display: flex; align-items: center; justify-content: center; '
        f'position: relative; z-index: 1">{k + 1}</div>'
        f'<div style="font-size: {FS_SMALL}px; font-weight: 700; color: {MAIN}; margin-top: 4px">{esc(stage)} '
        f'<span style="font-weight: 400; color: {GRAY}; font-size: {FS_CAP}px">{esc(rng)}{unit}</span></div>'
        f'<div style="font-size: {FS_SMALL}px; line-height: 1.5; margin-top: 2px">{esc(text)}</div></div>'
        for k, (stage, rng, text) in enumerate(flow))
    line = (f'<div style="position: absolute; top: 12px; left: calc(100% / {cols} / 2); '
            f'right: calc(100% / {cols} / 2); border-top: 2px solid {MAIN_SOFT}"></div>')
    return (f'<div style="position: relative; display: grid; grid-template-columns: repeat({cols}, 1fr)">'
            f'{line}{dots}</div>')


def overview(p: dict) -> str:
    title = (f'<div style="font-size: {FS_TITLE}px; font-weight: 900; color: {INK}; line-height: 1.3">'
             f'{esc(p["title_ko"])}</div><div style="font-size: {FS_SMALL}px; color: {GRAY}; margin: 2px 0 8px">'
             f'{esc(p["title_en"])}</div>')
    return (f'<section style="padding-bottom: 6px">{title}{sec_head("지문 개요")}'
            f'{kv_rows([("요지", p["gist"], True), ("줄거리", p["summary"], False)])}'
            f'{sec_head("글의 흐름", top=8)}{flow_line(p["flow"])}</section>')


# ---------------------------------------------------------------- 문항: 정답 근거와 선지 판정표

ANSWER_COLS = ("1.4fr 48px 1fr", "1fr 48px 1.2fr", "0.5fr 48px 1.6fr")    # 선지 | 판정 | 풀이 너비 후보(가장 짧은 것을 고름)
CHOICE_NO_W = 40                                                          # 선지 번호 칸


def answer_block(p: dict, cols: str = ANSWER_COLS[0]) -> str:
    """문항 풀이: 정답·근거(이름 칸) + 번호 | 선지 | 판정 | 풀이 표(공통 표 규격). cols: 뒤 세 칸 너비."""
    q = p["question"]
    kos = q.get("choices_ko") or [""] * len(q["choices"])
    if len(kos) != len(q["choices"]):
        raise ValueError(f'{p["no"]}번: 선지 {len(q["choices"])}개, 선지 해석 {len(kos)}개')
    only_mark = all(not re.search(r"[A-Za-z가-힣]", text) for text, _, _ in q["choices"])      # 선지가 번호뿐(삽입)
    rows = "".join(f'<div style="{TH}; text-align: center">{h}</div>' for h in (("번호", "판정", "풀이") if only_mark else ("번호", "선지", "판정", "풀이")))
    cols = "48px 1fr" if only_mark else cols
    for k, ((text, ok, why), ko) in enumerate(zip(q["choices"], kos)):
        bg = f"; background: {ACC_TINT}" if ok else ""           # 정답 줄: 표 꼴은 그대로, 바탕색만
        sub = f'<span style="color: {GRAY}; font-size: {FS_CAP}px">{esc(ko)}</span>' if ko else ""
        side = "; text-align: left" if re.search(r"[A-Za-z]{3}", text) else ""          # 좁은 칸의 영어는 양쪽 정렬하면 낱말이 벌어진다
        choice = "" if only_mark else f'<div style="{TD}{bg}{side}"><span>{esc(text)}</span>{sub}</div>'
        rows += (f'<div style="{ROW_HEAD}">{CIRCLED[k]}</div>{choice}'
                 f'<div style="{TD}{bg}; align-items: center; font-size: {FS_SEC}px; font-weight: 900; '
                 f'color: {ACC_TEXT if ok else GRAY}">{"○" if ok else "×"}</div>'
                 f'<div style="{TD}{bg}">{esc(why)}</div>')
    return (f'<section style="padding-top: 14px">{sec_head("정답과 오답 풀이", f"{p['no']}번 · {p['score']}점")}'
            f'{kv_rows([("정답", q["answer"], True), ("근거", q["basis"], False)])}'
            f'<div style="display: grid; grid-template-columns: {CHOICE_NO_W}px {cols}; font-size: {FS_SMALL}px; '
            f'line-height: 1.5; margin-top: 8px; {TABLE_TOP}">{rows}</div></section>')
