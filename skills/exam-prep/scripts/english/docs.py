"""영어 한 지문을 여러 문서로 나눈다.

강사용과 학생용은 번호와 이름이 똑같이 짝을 이룬다(사용자 2026-11-26 "대칭시켜야 파일이 서로 어떤 용도로 활용되는지 파악 가능").
  차례(사용자 2026-11-26 "원본문제-한장요약-수업자료 이런 순 배치 뒤에는 너가 최적의 배치로"): 수업 → 내용 복습 → 언어 학습 → 문제 세트.
  1 원본 문제      학생: 답 없는 원본 문제        강사: 한 쪽 — 표시한 원본 문제(문장 번호·근거 밑줄·정답), 선지 풀이, 푸는 순서
  2 한 장 요약     학생·강사 같은 쪽(강사용·학생용 표시 없음)(네 컷, four_cuts.py). 사용자 2026-11-26 "한장요약도 강사용-학생용에 넣어줘"
  3 수업자료       학생: 주제·내용, 문장과 해석    강사: 수업 준비, 문장 분석과 찍기(네 컷 자료가 없으면 예전 한 장 요약까지)
  4-1 해석 · 4-2 문장 요약 · 5-1 단어 목록 · 5-2 단어 시험 · 5-3 어법    학생: 시험지와 목록    강사: 답과 까닭, 본문(단어가 쓰인 덩어리)
  문제 세트: 6 변형문제(같은 지문) · 7 동형문제(새 지문) · 8 실전예상문제(시험 범위 전체)
  서로 답이 보이는 것은 파일을 나눈다. 6 변형문제(학생: 한 쪽에 두 문항, 강사: 문항마다 풀이 강의)는 gen_variants.py.

수업 준비 자료 workbook_<번호>.json(지문 자료와 같은 폴더)
  lesson: 수업 준비 한 쪽 {background, board[글의 흐름, "단서: …", "문장 틀: …"], qna[[물음, 답]], solve(원본 문제 푸는 순서)}
          solve = [{do 할 일, at [문장 번호], quote 본문 그대로(빈칸 ____, 줄임 …), key [근거 말: 원본 문제에 형광 밑줄+❶], then 정하는 것}]
          문장은 'n번째 문장'으로 부른다(사용자 11-27). 원본문제 강사용은 한 쪽: 표시한 원본 문제 + 오른쪽 정답·선지 풀이 + 푸는 순서.
          수업 방향(목표·여는 질문·진행·숙제)은 정하지 않는다. 핵심 문장은 hit 중요도 3과 그 expect에서 가져온다.
  hit: {문장 번호: [중요도 1~3, 찍어 줄 말, 표시하게 할 것]}      mark: {문장 번호: [바탕색을 깔 말]}
  expect: {문장 번호: [유형, 묻는 것, 답]}
  read: {문장 번호: 흐름 읽기 한 문장}
  grammar: [{ask, choices 다섯, answer 1~5, why 다섯, from 본문 어디의 문법인지}] 밑줄은 _말_
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

import digest
import flowline
import four_cuts
import gen_english as g
import lines
import qr
from card import sentence_row
from parts import (ACC_TEXT, ACC_TINT, ANSWER_COLS, CIRCLED, FS_BODY, FS_CAP, FS_EN, FS_NOTE, FS_TEXT, GRAY, INK, LINE, MAIN, MAIN_SOFT, MAIN_TINT, RADIUS,
                   ROW_HEAD, TABLE_TOP, TD, TH, CHOICE_SLOT, MARKS, answer_block, answers_of, balanced, date_name, esc, overview, point_text,
                   practice_head, practice_item, practice_rows, sec_head, sentence_line, task_head)
from soft import GAP, PAD, band, card, head, pill
from variants import sentence

TYPES = {"요지·주제·제목", "빈칸", "문장 삽입", "순서", "요약", "서술형", "어법", "어휘", "지칭", "세부 내용", "무관한 문장"}
LEVELS = {1, 2, 3}
UNDER = re.compile(r"_(.+?)_")
WRITE_H = 30                                     # 쓰는 줄 높이
KO_PER_LINE = 44                                 # 해석 한 줄에 쓰는 글자 수
TEACHER_STAGES = ["수업 준비", "문장 분석", "한 장 요약"]


# ---------------------------------------------------------------- 수업 준비 자료

def load_workbook(folder: Path, no: object) -> dict[str, Any]:
    f = folder / f"workbook_{no}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def check_grammar(items: list[dict]) -> list[str]:
    bad = [f"어법 {k}번: 선지 다섯, 까닭 다섯, 정답 1~5" for k, it in enumerate(items, 1)
           if len(it["choices"]) != 5 or len(it["why"]) != 5 or it["answer"] not in range(1, 6)]
    answers = [it["answer"] for it in items]
    return bad + ([f"어법 5지선다: 같은 정답 번호가 이어짐 {answers}"] if any(a == b for a, b in zip(answers, answers[1:])) else [])


DIRECTING = ("goal", "opening", "flow", "timeline", "homework")      # 수업 방향을 정하는 칸: 싣지 않는다(사용자 2026-11-26)


def check_workbook(w: dict, p: dict) -> list[str]:
    nums = [str(s["n"]) for s in p["sentences"]]
    bad = []
    for key, size in (("hit", 3), ("mark", 0), ("expect", 3), ("read", 0)):
        own = w.get(key, {})
        if list(own) != nums:
            bad.append(f"{key}: 문장 번호 {list(own)}, 지문 {nums}")
        bad += [f"{key} {n}번: {size}칸이 다 차야 함" for n, v in own.items() if size and (len(v) != size or not all(v))]
    bad += [f"expect {n}번: 모르는 유형 {v[0]}" for n, v in w.get("expect", {}).items() if v[0] not in TYPES]
    bad += [f"hit {n}번: 중요도는 1~3" for n, v in w.get("hit", {}).items() if v[0] not in LEVELS]
    lesson = w.get("lesson", {})
    bad += [f"lesson: {k}가 없음" for k in ("background", "board", "qna", "solve") if not lesson.get(k)]
    bad += [f"lesson: {k}는 쓰지 않음(수업 방향은 정하지 않는다)" for k in DIRECTING if k in lesson]
    bad += check_solve(lesson.get("solve", []), p)
    bad += four_cuts.check(w["four_cuts"], p) if "four_cuts" in w else []
    bad += [f"hit {n}번: 중요도 3인데 expect가 없음" for n, v in w.get("hit", {}).items() if v[0] == max(LEVELS) and n not in w.get("expect", {})]
    return bad + check_grammar(w.get("grammar", []))


def with_workbook(p: dict, w: dict) -> dict:
    if not w:
        return p
    return {**p, "sentences": [{**s, **{k: w[k][str(s["n"])] for k in ("hit", "expect", "read", "mark")}} for s in p["sentences"]]}


# ---------------------------------------------------------------- 학생용 조각

TERM = re.compile(r"\(.+\)")                    # 뜻 자리에 적힌 문법 이름: (유도부사)


def without_terms(rows: list[dict]) -> list[dict]:
    """학생용에서는 뜻 자리의 문법 이름을 뺀다."""
    return [{**r, "pieces": [{**x, "gloss": "" if TERM.fullmatch((x["gloss"] or "").strip()) else x["gloss"]} for x in r["pieces"]]} for r in rows]


ROOMY, TIGHT = (51, 6, 10), (48, 4, 7)            # 학생 카드: 지문 줄 높이, 해석 띠 여백, 지문 아래 여백(촘촘은 쪽수가 줄 때만)


def student_card(s: dict, look: tuple[int, int, int] = ROOMY) -> str:
    """번호·요약·구실 | 지문(위 성분, 아래 뜻) | 해석. 단어와 문법, 문법 번호는 싣지 않는다."""
    line, pad, low = look
    passage = (f'<div style="padding: 0 {PAD}px {low}px; font-size: {FS_EN}px; font-weight: 500; color: {INK}; text-align: left; line-height: {line}px">'
               f'{sentence_line({**s, "mark": [], "grammar": [], "lines": without_terms(s["lines"])})}</div>')
    role = pill(s["role"], s["role"] == "주제문") if s.get("role") else ""
    made = card(head(f'{s["n"]:02d}', esc(s.get("sum", "")), role), passage + band("해석", esc(s["ko"]), "main", pad, 1.6), FS_TEXT - 1)
    return f'<section style="padding-bottom: {GAP}px">{made}</section>'


def write_lines(n: int) -> str:
    return "".join(f'<div style="height: {WRITE_H}px; border-bottom: 1px solid {LINE}"></div>' for _ in range(n))


def test_row(n: int, english: str, below: str) -> str:
    return (f'<section style="padding: 10px 0 12px"><div style="display: grid; grid-template-columns: 34px 1fr"><b style="color: {MAIN}; font-size: {FS_BODY}px; line-height: 1.7">{n:02d}</b>'
            f'<div style="min-width: 0"><div style="font-size: {FS_EN}px; line-height: 1.6; text-align: left">{esc(english)}</div>{below}</div></div></section>')


def translate_blocks(p: dict) -> list[str]:
    """해석 시험지: 문장마다 해석을 쓸 줄."""
    rows = [test_row(s["n"], sentence(p, s["n"]), write_lines(max(1, math.ceil(len(s["ko"]) / KO_PER_LINE)))) for s in p["sentences"]]
    return [task_head("해석", "문장을 우리말로 옮기세요.") + rows[0], *rows[1:]]


def read_line(answer: str = "") -> str:
    """흐름 읽기 쓰는 줄. answer가 있으면(강사용) 그 줄에 답을 적는다."""
    filled = (f'<div style="margin-left: 8px; min-height: {WRITE_H}px; border-bottom: 1px solid {LINE}; font-size: {FS_TEXT}px; line-height: 1.6; '
              f'color: {ACC_TEXT}; font-weight: 700; text-align: left; display: flex; align-items: flex-end; padding-bottom: 2px"><span>{esc(answer)}</span></div>' if answer else
              f'<div style="margin-left: 8px; height: {WRITE_H}px; border-bottom: 1px solid {LINE}"></div>')
    return (f'<div style="display: grid; grid-template-columns: 64px 1fr; align-items: end; margin-top: 4px"><b style="font-size: {FS_NOTE}px; color: {ACC_TEXT}; '
            f'background: {ACC_TINT}; border-radius: {RADIUS}px; text-align: center; line-height: 22px">흐름 읽기</b>{filled}</div>')


def read_blocks(p: dict, answers: bool = False) -> list[str]:
    """문장 요약 정리: 문장마다 내용을 한 문장으로. answers=True면 학생용과 같은 꼴에 답만 채운 강사용(사용자 2026-11-26)."""
    rows = [test_row(s["n"], sentence(p, s["n"]), read_line(s["read"] if answers else "")) for s in p["sentences"]]
    return [task_head("문장 요약", "문장의 내용과 글에서 하는 일을 우리말 한 문장으로 정리하세요.") + rows[0], *rows[1:]]


def underlined(text: str) -> str:
    return UNDER.sub(lambda m: f'<span style="border-bottom: 1.5px solid {INK}">{m[1]}</span>', esc(text))


def mc_item(k: int, it: dict) -> str:
    rows = "".join(f'<div style="display: grid; grid-template-columns: 24px 1fr; line-height: 1.75; text-align: left"><span>{CIRCLED[n]}</span><span>{underlined(c)}</span></div>'
                   for n, c in enumerate(it["choices"]))
    return (f'<section style="padding: 12px 0 14px"><div style="display: grid; grid-template-columns: 34px 1fr"><b style="color: {MAIN}; font-size: {FS_EN}px; line-height: 1.6">{k:02d}</b>'
            f'<div style="min-width: 0"><div style="font-size: {FS_EN}px; font-weight: 700; line-height: 1.6; margin-bottom: 4px">{underlined(it["ask"])}</div>'
            f'<div style="font-size: {FS_EN}px">{rows}</div></div></div></section>')


def mc_blocks(items: list[dict]) -> list[str]:
    made = [mc_item(k, it) for k, it in enumerate(items, 1)]
    return [task_head("어법", "물음에 알맞은 답을 고르세요.") + made[0], *made[1:]]


# ---------------------------------------------------------------- 강사용 조각

def listed(items: list[str]) -> str:
    return "".join(f'<div style="display: grid; grid-template-columns: 22px 1fr; line-height: 1.65"><b style="color: {ACC_TEXT}">{k}</b><span>{esc(x)}</span></div>' for k, x in enumerate(items, 1))


QUOTE_CUT = re.compile(r"_{3,}|…")          # 인용 속 빈칸(____)과 줄임(…)


def sent_name(at: list[int]) -> str:
    """문장을 부를 때는 'n번째 문장'(사용자 11-27 "문장을 칭할떄는 몇번말고 몇번째라고 써")."""
    if not at:
        return ""
    if len(at) > 2 and at == list(range(at[0], at[-1] + 1)):
        return f"{at[0]}~{at[-1]}번째 문장"
    return "·".join(map(str, at)) + "번째 문장"


def quoted(quote: str, text: str) -> bool:
    """인용이 본문 그대로인지: 빈칸·줄임으로 나눈 조각이 그 문장에 차례대로 있다."""
    at = 0
    for part in (x.strip() for x in QUOTE_CUT.split(quote)):
        if part:
            at = text.find(part, at)
            if at < 0:
                return False
            at += len(part)
    return True


def check_solve(steps: list, p: dict) -> list[str]:
    """푸는 순서 한 단계 = {do 할 일, at [문장 번호], quote 본문 그대로, key [굵게·원본 문제에 표시할 말], then 여기서 정하는 것}."""
    nums = {s["n"] for s in p["sentences"]}
    bad = []
    for k, st in enumerate(steps, 1):
        if isinstance(st, str):
            bad.append(f"solve {k}단계: 예전 한 줄 꼴(do·at·quote·key·then으로 쓸 것)")
            continue
        if not st.get("do") or not st.get("then"):
            bad.append(f"solve {k}단계: do와 then이 있어야 함")
            continue
        at = st.get("at", [])
        bad += [f"solve {k}단계: 지문에 {n}번째 문장이 없음" for n in at if n not in nums]
        text = " ".join(sentence(p, n) for n in at if n in nums)
        if st.get("quote") and not quoted(st["quote"], text):
            bad.append(f'solve {k}단계: 인용 "{st["quote"]}"이 {sent_name(at)}에 그대로 없음')
        bad += [f'solve {k}단계: 굵게 할 말 "{w}"이 인용에 없음' for w in st.get("key", []) if w not in st.get("quote", "")]
        if "아래" in st["then"] and "표" in st["then"]:
            bad.append(f"solve {k}단계: 원본문제 강사용은 한 쪽이라 아래 표가 없음(선지 풀이는 오른쪽 판)")
    return bad


def solve_quote(st: dict) -> str:
    """본문 인용(기울임): 굵게 할 말은 굵게, 빈칸은 밑줄."""
    out = esc(st["quote"])
    for w in st.get("key", []):
        out = out.replace(esc(w), f"<b>{esc(w)}</b>", 1)
    gap = f'<span style="display: inline-block; width: 48px; border-bottom: 1px solid {INK}"></span>'
    return re.sub(r"_{3,}", gap, out)


STEP_MARKS = "❶❷❸❹❺❻❼❽❾"


def step_tag(k: int, size: int = 0) -> str:
    """원본 문제 위 표시와 푸는 순서 표를 잇는 단계 번호(주황 검은 동그라미 숫자 — 선지 번호 ①과 헷갈리지 않게)."""
    px = f"; font-size: {size}px" if size else ""
    return f'<b style="color: {ACC_TEXT}; font-style: normal{px}">{STEP_MARKS[k - 1]}</b>'


def number_sentences(html: str, p: dict) -> str:
    """강사용 원본 문제의 문장마다 앞에 작은 회색 번호(풀이에서 'n번째 문장'을 바로 찾게)."""
    for s in p["sentences"]:
        words = sentence(p, s["n"]).split()
        tag = f'<sup style="color: {GRAY}; font-size: 9px; font-family: sans-serif; font-weight: 700; margin-right: 1px">{s["n"]}</sup>'
        for m in range(1, len(words) + 1):
            html, ok = paint(html, " ".join(words[:m]), "", before=tag)
            if ok:
                break
    return html


def mark_problem(html: str, steps: list) -> tuple[str, list[str]]:
    """강사용 원본 문제 위에 푸는 순서의 근거 말을 형광 밑줄로 칠하고 단계 번호를 단다(사용자 11-27 "강사꺼에는 원본 문제
    자체에 밑줄을 넣거나 색깔을 넣어서 메모를 넣거나 그런거 허용"). 태그 밖 글에서 꼭 한 번 나오는 말만 칠한다.
    돌려주는 것: (칠한 html, 못 칠한 말)."""
    missed = []
    for k, st in enumerate(steps, 1):
        for n, w in enumerate(st.get("key", [])):
            html, ok = paint(html, w, f"background: {ACC_TINT}; border-bottom: 1.5px solid {ACC_TEXT}", step_tag(k, 12) if n == 0 else "")
            missed += [] if ok else [f"{k}단계 '{w}'"]
    return html, missed


def paint(html: str, w: str, style: str, after: str = "", before: str = "") -> tuple[str, bool]:
    """태그 밖 글을 이어 본 글에서 낱말 단위로 꼭 한 번 나오는 w를 style로 감싼다(밑줄 번호 같은 태그를 넘어가도 조각마다 감싼다).
    아니면 그대로(False)."""
    gap = r"(?:\s|&#160;|[①-⑳])+"                       # 낱말 사이: 빈칸, 붙는 빈칸, 밑줄 번호 ①(시험지 조판)
    word = re.compile(r"(?<![A-Za-z])" + gap.join(re.escape(esc(x)) for x in w.split()) + r"(?![A-Za-z])")
    parts = re.split(r"(<[^>]+>)", html)
    starts, at = {}, 0
    for i, x in enumerate(parts):
        if not x.startswith("<"):
            starts[i] = at
            at += len(x)
    plain = "".join(x for x in parts if not x.startswith("<"))
    hits = list(word.finditer(plain))
    if len(hits) != 1:
        return html, False
    s, e = hits[0].span()
    inside = [i for i, a in starts.items() if a < e and a + len(parts[i]) > s and parts[i]]
    for i in inside:
        x, a = parts[i], starts[i]
        ls, le = max(s, a) - a, min(e, a + len(x)) - a
        mid = f'<span style="{style}">{x[ls:le]}</span>' if style else x[ls:le]
        parts[i] = x[:ls] + (before if i == inside[0] else "") + mid + (after if i == inside[-1] else "") + x[le:]
    return "".join(parts), True


EMPTY_GAP = re.compile(r'(<span style="display: inline-block; width: [\d.]+(?:em|px); border-bottom: 1px solid #\w+[^"]*)"></span>')


def mark_answer(html: str, p: dict) -> str:
    """강사용 원본 문제의 정답 선지를 주황 굵게 + 테두리(선지가 번호뿐이면 그대로)."""
    q = p["question"]
    k = CIRCLED.index(q["answer"]) if q["answer"] in CIRCLED else int(q["answer"]) - 1
    text = q["choices"][k][0]
    box = f"color: {ACC_TEXT}; font-weight: 700; outline: 1.5px solid {ACC_TEXT}; outline-offset: 1px; border-radius: 2px"
    if not re.search(r"[A-Za-z]", text):                            # 삽입: 선지가 번호뿐 → 본문의 그 자리 번호에 테두리
        return paint(html, CIRCLED[k], box)[0]
    words = [w.strip() for w in re.split(r"\s+[–—-]\s+|\s*…+\s*", text) if w.strip()]     # 요약 (A)–(B) 두 낱말
    html, ok = paint(html, text, box)
    if not ok and len(words) > 1:
        for w in words:
            html, _ = paint(html, w, box)
    gaps = list(EMPTY_GAP.finditer(html))
    fill = [text] if p["type"] == "빈칸" else words if p["type"] == "요약" else []
    if fill and len(gaps) == len(fill):                          # 빈칸에 정답을 작게 적어 둔다(강사 메모, 선지 표시 뒤에)
        for m, w in reversed(list(zip(gaps, fill))):
            html = (html[:m.start()] + m[1] + f'; text-align: center; color: {ACC_TEXT}; font-weight: 700; font-style: italic">{esc(w)}</span>'
                    + html[m.end():])
    return html


def answer_panel(p: dict) -> str:
    """강사용 원본 문제 오른쪽 판: 정답 + 선지마다 뜻·판정·까닭. 선지 영어는 왼쪽 문제에 있으니 뺀다.
    전체 해석 대신 이것을 둔다(해석은 4-1 해석에): 사용자 11-27 "그냥 1쪽이내에끝내"."""
    q = p["question"]
    kos = q.get("choices_ko") or [""] * len(q["choices"])
    rows = ""
    for k, ((_, ok, why), ko) in enumerate(zip(q["choices"], kos)):
        color = ACC_TEXT if ok else GRAY
        rows += (f'<div style="padding: 5px 0 4px; border-top: 1px solid {MAIN_SOFT}">'
                 f'<div style="display: flex; gap: 6px; align-items: baseline"><b style="color: {color}; white-space: nowrap">{CIRCLED[k]} {"○" if ok else "×"}</b>'
                 f'<b style="color: {ACC_TEXT if ok else MAIN}">{esc(ko)}</b></div>'
                 f'<div style="font-size: 12px; line-height: 1.45{"; color: " + ACC_TEXT if ok else ""}">{esc(why)}</div></div>')
    return (f'<div style="background: {MAIN_TINT}; border: 1px solid {MAIN_SOFT}; border-radius: {RADIUS}px; padding: 10px 12px; '
            f'font-size: {FS_TEXT}px; line-height: 1.5; align-self: start"><div style="font-size: {FS_BODY}px; font-weight: 900; '
            f'color: {ACC_TEXT}; margin-bottom: 6px">정답 {esc(q["answer"])}</div>{rows}</div>')


def solve_table(steps: list) -> str:
    """푸는 순서(사용자 11-27 "풀이 순서를 더 명료하고 확실하게 써. 너무 추상적이야"): 단계마다
    할 일 | 본문 몇번째 문장의 어느 말(원문 그대로) → 그래서 정하는 것. 단계 번호는 원본 문제 위 표시와 같다."""
    heads = "".join(f'<div style="{TH}; text-align: center; white-space: nowrap; padding-left: 2px; padding-right: 2px">{h}</div>' for h in ("단계", "할 일", "본문에서 볼 곳 → 정하는 것"))
    rows = ""
    for k, st in enumerate(steps, 1):
        where = (f'<span style="font-size: {FS_CAP}px; color: {MAIN}; font-weight: 700; white-space: nowrap; margin-right: 6px">'
                 f'{sent_name(st.get("at", []))}</span>') if st.get("at") else ""
        quote = f'<span style="font-style: italic">{solve_quote(st)}</span>' if st.get("quote") else ""
        look = f'<div style="margin-bottom: 1px">{where}{quote}</div>' if where or quote else ""
        rows += (f'<div style="{slim(ROW_HEAD)}">{step_tag(k, 16)}</div>'
                 f'<div style="{slim(ROW_HEAD)}; color: {MAIN}">{esc(st["do"])}</div>'
                 f'<div style="{slim(TD)}; text-align: left; min-width: 0">{look}'
                 f'<div><b style="color: {ACC_TEXT}">→</b> {esc(st["then"])}</div></div>')
    return (f'<div style="display: grid; grid-template-columns: 34px 104px 1fr; font-size: 12.5px; line-height: 1.5; '
            f'{TABLE_TOP}">{heads}{rows}</div>')


def pairs_table(pairs: list[list[str]], left: str, right: str, width: int = 230) -> str:
    heads = f'<div style="{TH}; text-align: center">{left}</div><div style="{TH}; text-align: center">{right}</div>'
    rows = "".join(f'<div style="{slim(TD)}; text-align: left; font-weight: 700">{esc(a)}</div><div style="{slim(TD)}; text-align: left">{esc(b)}</div>' for a, b in pairs)
    return f'<div style="display: grid; grid-template-columns: {width}px 1fr; font-size: {FS_TEXT}px; line-height: 1.55; {TABLE_TOP}">{heads}{rows}</div>'


def slim(style: str) -> str:
    """표 칸의 위아래 여백을 줄인 꼴."""
    return style.replace("padding: 5px 8px", "padding: 3px 8px")


def named_table(rows: list[tuple[str, str]], color: str = MAIN, width: int = 56) -> str:
    cells = "".join(f'<div style="{slim(ROW_HEAD)}; color: {color}">{esc(a)}</div><div style="{slim(TD)}">{esc(b)}</div>' for a, b in rows)
    return f'<div style="display: grid; grid-template-columns: {width}px 1fr; font-size: {FS_TEXT}px; line-height: 1.55; {TABLE_TOP}">{cells}</div>'


BOARD_LABEL = re.compile(r"^([가-힣 ]{1,6}):\s*(.+)$")


def board_rows(board: list[str]) -> list[tuple[str, str]]:
    """판서 줄을 이름 칸과 내용으로: '단서: …'는 단서, 이름이 없는 줄은 글의 흐름."""
    return [(m[1], m[2]) if (m := BOARD_LABEL.match(b)) else ("글의 흐름", b) for b in board]


def core_rows(p: dict, w: dict) -> list[list[str]]:
    """핵심 문장(중요도 3): 영어 문장 | 짚을 점, 표시할 것, 나올 문제."""
    rows = []
    for n, (level, say, mark) in w["hit"].items():
        if level != max(LEVELS):
            continue
        kind, ask, answer = w["expect"][n]
        english = f'<b style="color: {ACC_TEXT}">{int(n):02d}</b>&nbsp; <span style="font-weight: 500; color: {INK}">{esc(sentence(p, int(n)))}</span>'
        notes = (f'<b>{esc(say)}</b><div style="color: {GRAY}">표시 · {esc(mark)}</div>'
                 f'<div style="color: {GRAY}">출제 · {esc(kind)}: {esc(ask)} → {esc(answer)}</div>')
        rows.append([english, notes])
    return rows


def plain_table(cols: str, heads: list[str], rows: list[list[str]]) -> str:
    """머리 줄과 줄들. 모든 칸이 보통 칸(이름 칸 없음)."""
    style = f"display: grid; grid-template-columns: {cols}; font-size: {FS_TEXT}px; line-height: 1.55"
    top = "".join(f'<div style="{TH}; text-align: center">{h}</div>' for h in heads)
    cells = "".join(f'<div style="{slim(TD)}; text-align: left"><div>{c}</div></div>' for r in rows for c in r)
    return f'<div style="{style}; {TABLE_TOP}">{top}{cells}</div>'


def lesson_body(p: dict, w: dict) -> str:
    """수업 준비 한 쪽: 수업 방향(목표·진행·숙제)은 정하지 않고, 가르칠 때 꺼내 볼 분석만(사용자 2026-11-26).
    글의 뼈대(중심 내용·흐름·단서·문장 틀·배경지식) → 핵심 문장 → 학생 질문."""
    x = w["lesson"]
    rows = [("중심 내용", f"<b>{esc(p['gist'])}</b>"), *((a, esc(b)) for a, b in board_rows(x["board"])), ("배경지식", listed(x["background"]))]
    cells = "".join(f'<div style="{slim(ROW_HEAD)}; color: {MAIN}">{a}</div><div style="{slim(TD)}; text-align: left"><div>{b}</div></div>' for a, b in rows)
    body = (f'<div style="display: grid; grid-template-columns: 78px 1fr; font-size: {FS_TEXT}px; line-height: 1.55; {TABLE_TOP}">{cells}</div>'
            f'<div style="padding-top: 10px">{sec_head("핵심 문장")}{plain_table("1fr 1fr", ["문장", "짚을 점"], core_rows(p, w))}</div>'
            f'<div style="padding-top: 10px">{sec_head("학생이 할 만한 질문")}{pairs_table(x["qna"], "질문", "이렇게 답한다", 250)}</div>')
    over = g.measure_flow([body])[0] - g.ROOM - g.SPARE
    if over > 0:
        raise ValueError(f'{p["no"]}번 수업 준비가 한 쪽을 {over:.0f}px 넘음(질문이나 배경지식을 줄일 것)')
    return body


SHOW_QR = False                                  # 문장 읽기 큐알(사용자 2026-11-26 "qr 기능은 일단 빼")
QR_COLS = 4


def qr_body(p: dict) -> str:
    """문장 읽기: 찍으면 그 문장이 적힌 번역·읽기 사이트가 열린다(스피커 단추로 듣기)."""
    cells = "".join(f'<div style="text-align: center; padding: 14px 6px; border-bottom: 1px solid {LINE}">{qr.svg(qr.reading_link(sentence(p, s["n"])), 118)}'
                    f'<div style="font-size: {FS_TEXT}px; font-weight: 700; color: {MAIN}; margin-top: 6px">{s["n"]:02d}</div>'
                    f'<div style="font-size: {FS_NOTE}px; color: {GRAY}; line-height: 1.4">{esc(s.get("sum", ""))}</div></div>' for s in p["sentences"])
    return (f'{sec_head("문장 읽기", "휴대전화로 찍고 스피커 단추를 누르면 원어민 발음이 나온다")}'
            f'<div style="display: grid; grid-template-columns: repeat({QR_COLS}, 1fr); {TABLE_TOP}">{cells}</div>')


def has_word(phrase: str, text: str) -> bool:
    return re.search(rf"(?<![A-Za-z]){re.escape(phrase.strip().lower())}(?![A-Za-z])", text.lower()) is not None


def reason_score(note: str, right: str, wrong: str, ask: str) -> int:
    """설명이 이 자리의 답을 설명하는 정도: 머리(쌍점 앞)에 정답 3, 틀린 보기를 드러냄 2(틀린 보기가 정답 안에 든 말이면 세지 않음),
    묻는 점의 이름 2, 정답이 어디든 1. 정답 낱말이 다른 설명 속에 먼저 나와도 엉뚱한 설명을 고르지 않게 한다(검토 2026-11-26: 22·31·38번 까닭 칸)."""
    head = note.split(":", 1)[0]
    wrong_shown = has_word(wrong, note) and not has_word(wrong, right)
    return 3 * has_word(right, head) + 2 * wrong_shown + 2 * bool(ask and ask in note) + has_word(right, note)


def grammar_reason(s: dict) -> str:
    """어법 답의 까닭: 고르는 자리마다 그 답을 가장 잘 설명하는 문법 설명(없으면 첫 설명)."""
    found: list[str] = []
    answers = answers_of(s["check"])
    slots = CHOICE_SLOT.findall(s["check"]["q"])
    asks = [a.strip() for a in re.split(r"[·/]", s["check"]["ask"])]
    for k, (one, two, _) in enumerate(slots):
        right = answers[k] if k < len(answers) else one
        wrong = two if right.strip().lower() == one.strip().lower() else one
        ask = asks[k] if len(asks) == len(slots) else s["check"]["ask"]
        scored = [(reason_score(x, right, wrong, ask), -i, x) for i, x in enumerate(s["grammar"]) if x not in found]
        best = max(scored, default=(0, 0, ""))
        if best[0] > 0:
            found.append(best[2])
    return " / ".join(found or s["grammar"][:1])


class Row(str):
    """표의 둘째 줄부터: 앞 줄과 같은 표라는 표시. 쪽을 나눌 때 표를 한 묶음으로 알아보는 데 쓴다(이어 붙여도 표시가 남는다)."""

    def __add__(self, other: str) -> "Row":
        return Row(str.__add__(self, other))


def rows_table(cols: str, heads: list[str], rows: list[list[str]]) -> list[str]:
    """머리 줄과 줄들(줄마다 따로 잴 수 있게 나눈 조각). 첫 칸은 이름 칸."""
    style = f"display: grid; grid-template-columns: {cols}; font-size: {FS_TEXT}px; line-height: 1.55"
    top = f'<div style="{style}; {TABLE_TOP}">' + "".join(f'<div style="{TH}; text-align: center">{h}</div>' for h in heads) + "</div>"
    made = [f'<div style="{style}">' + "".join(f'<div style="{slim(ROW_HEAD)}; color: {MAIN}">{c}</div>' if k == 0 else f'<div style="{slim(TD)}; text-align: left"><div>{c}</div></div>' for k, c in enumerate(r)) + "</div>"
            for r in rows]
    return [top + made[0], *(Row(m) for m in made[1:])]


def titled(title: str, blocks: list[str], note: str = "") -> list[str]:
    return [sec_head(title, note) + blocks[0], *blocks[1:]]


def source_note(src: str) -> str:
    """5지선다 제목줄의 출처. "본문 밖 교과 기본 문법…"처럼 이미 본문으로 시작하면 "본문"을 겹쳐 붙이지 않는다."""
    if not src:
        return ""
    return f'{src if src.startswith("본문") else "본문 " + src} · '


def near(text: str, parts: list[str]) -> str:
    """문장에서 이 단어가 놓인 자리의 앞뒤 낱말까지."""
    words = text.split()
    def tokens(x: str) -> set[str]:                          # extra-scratchy → extra-scratchy, extra, scratchy
        whole = re.findall(r"[a-z'-]+", x.lower())
        return set(whole) | {p for w in whole for p in w.split("-")}
    def same(t: str, toks: set[str]) -> bool:                 # 굴린 꼴, 또는 끝 두 글자 안의 차이(pupa → pupae)
        return bool(digest.forms(t, "동") & toks) or (len(t) >= 4 and any(w.startswith(t) and len(w) - len(t) <= 2 for w in toks))
    found = [{t for t in parts if same(t, tokens(x))} for x in words]
    hit = [k for k, f in enumerate(found) if f]
    if not hit:
        return ""
    span = len(parts) + 3                                    # 숙어 사이에 낱말이 끼어도(in pretty bad shape, serve an absolutely vital function) 한 덩어리로 본다
    def gathered(k: int) -> int:
        return len(set().union(*found[k:k + span]))
    start = max(hit, key=lambda k: (gathered(k), -k))         # 숙어의 낱말이 가장 많이 모인 자리(같으면 앞쪽)
    need, got, end = gathered(start), set(), start
    for j in range(start, min(len(words), start + span)):    # 숙어의 낱말이 다 모이는 첫 자리에서 멈춘다
        got |= found[j]
        if len(got) >= need:
            end = j
            break
    return " ".join(words[max(0, start - 1):end + 2]).strip(",.;:")


def word_places(p: dict, d: dict) -> list[list[str]]:
    """강사용 단어 목록: 본문 칸에는 그 단어가 쓰인 덩어리만(문장 번호는 싣지 않음, 사용자 2026-11-26)."""
    rows = []
    by_n = {s["n"]: s for s in p["sentences"]}
    for k, w in enumerate(d["words"], 1):
        n = digest.word_place(w, d["sentences"], d.get("at", {}))
        chunk = ""
        if n in by_n:
            parts = [t for t in re.findall(r"[a-z'-]+", w[0].lower()) if t not in digest.SKIP]
            chunk = near(sentence(p, n), parts)
        rows.append([f"{k:02d}", f"<b>{esc(w[0])}</b>", esc(w[2]), esc(w[3]), esc(w[4]), esc(chunk) or "–"])
    return rows


def teach_note(rows: list[tuple[str, str]]) -> str:
    """강사용 문항 바로 아래의 정답·해설 상자(사용자 2026-11-26 "학생이 푸는 어법 문제지를 기반으로 해서 아래에 정답 및 해설
    지도를 위한 자료를 담아두면 됨. 이렇게 답지식으로 만들지말고").
    꼴(사용자 11-26 "색깔만 칠해져있고 지저분하고" → "어떤 색깔이나 배경을 넣어서 구분해봐 깔끔하게"): 해설 카드와 같은 표 —
    이름 칸만 옅은 청록 바탕(가운데·굵게), 내용 칸은 흰 바탕, 줄 사이 가는 선. 정답 줄의 내용만 주황 굵게(눈이 먼저 가는 한 곳)."""
    body = "".join(f'<div style="{ROW_HEAD}; color: {MAIN}; font-size: {FS_NOTE}px">{k}</div>'
                   f'<div style="{TD}; text-align: left; min-width: 0{"; color: " + ACC_TEXT + "; font-weight: 700" if k == "정답" else ""}">'
                   f'<div>{v}</div></div>' for k, v in rows)
    return (f'<div style="margin: 6px 0 14px 34px; display: grid; grid-template-columns: 78px 1fr; font-size: {FS_TEXT}px; '
            f'line-height: 1.6; {TABLE_TOP}">{body}</div>')


ROLE_KO = {"S": "주어", "V": "동사", "O": "목적어", "C": "보어", "M": "꾸밈"}
CORE_ROLES = ("S", "V", "O", "C")
WRONG_PAREN = re.compile(r"\(([^()]*×[^()]*)\)")


def _has(text: str, word: str) -> bool:
    return bool(re.search(rf"(?<![A-Za-z']){re.escape(word.lower())}(?![A-Za-z'])", text.lower()))


def answer_chunks(s: dict, answers: list[str]) -> set[int]:
    """정답이 들어가는 덩어리 번호. 고르는 자리(어법 물음의 '( A / B )') 바로 앞 낱말들 + 정답으로 문장 속 자리를 찾는다
    (리뷰 11-27: 정답 낱말이 든 덩어리를 모두 고르면 40번 'is', 36번 'which'처럼 엉뚱한 덩어리에도 테두리가 쳐짐).
    자리를 못 찾은 정답은 그 낱말이 든 덩어리가 하나뿐일 때만 고른다."""
    if not answers:
        return set()
    chunks = [t for t, _ in s["chunks"]]
    starts, at = [], 0
    for t in chunks:
        starts.append(at)
        at += len(t) + 1
    full = " ".join(chunks).lower()
    q = (s.get("check") or {}).get("q", "")
    slots = list(CHOICE_SLOT.finditer(q))
    out: set[int] = set()
    for k, a in enumerate(answers):
        pos = -1
        if k < len(slots):
            before = q[:slots[k].start()]
            for j, m in enumerate(slots[:k]):                        # 앞 자리는 그 정답으로 채운다
                before = before.replace(m.group(0), answers[j] + m.group(3), 1)
            for n in (4, 3, 2, 1, 0):                                 # 앞 낱말을 줄여 가며 문장에서 찾는다
                lead = " ".join(before.split()[-n:]) if n else ""
                probe = (lead + " " + a).strip().lower()
                if full.count(probe) == 1:
                    pos = full.index(probe) + len(probe) - len(a)
                    break
        if pos >= 0:
            out.add(max(i for i, st in enumerate(starts) if st <= pos))
        else:
            holders = [i for i, t in enumerate(chunks) if _has(t, a)]
            out |= set(holders) if len(holders) == 1 else set()
    return out


def structure_html(s: dict, answers: list[str]) -> str:
    """문장 구조를 눈으로: 덩어리마다 아래에 성분 이름, 정답이 들어가는 덩어리는 강조(사용자 11-26 "문장에 어떤 시각적인
    표시도 해주면 강사에게 도움이 더 될듯"). 흑백에서도 보이게 성분은 밑줄 굵기로, 정답 덩어리는 굵은 글자와 테두리로."""
    picked = answer_chunks(s, answers)
    cells = []
    for i, (text, role) in enumerate(s["chunks"]):   # 한 줄 흐름(세로 상자는 hwpx에서 높아져 한글에서 쪽이 넘침, 11-26)
        hit = i in picked
        core = role in CORE_ROLES                    # 뼈대(주어·동사·목적어·보어)만 밑줄과 이름, 꾸밈은 표시 없음(11-26 "지저분하고")
        style = f"border-bottom: 1.2px solid {INK}" if core else ""
        if hit:
            style += f"; font-weight: 700; border: 1.2px solid {INK}; padding: 0 3px"
        label = f'<span style="font-size: {FS_NOTE - 1}px; color: {GRAY}; margin-left: 2px">{ROLE_KO[role]}</span>' if core else ""
        cells.append(f'<span style="{style}">{esc(text)}</span>{label}')
    slash = f' <span style="color: {GRAY}">/</span> '                     # 끊어 읽기 자리
    return f'<div style="font-size: {FS_EN - 1}px; line-height: 2; text-align: left">{slash.join(cells)}</div>'


def note_html(note: str) -> str:
    """문법 줄 한 개를 읽기 쉽게: 핵심 표현(굵게) — 설명, 틀린 꼴은 테두리 친 '✗ 꼴' 표시로 따로(사용자 11-26 "텍스트 내용을 더 이해하기 쉽게")."""
    head, sep, rest = note.partition(": ")
    if not sep:
        head, rest = "", note
    wrongs, extra = [], []
    if m := WRONG_PAREN.search(rest):
        for part in (x.strip() for x in m.group(1).split(", ")):
            (wrongs if part.endswith("×") else extra).append(part.removesuffix("×").strip())
        rest = (rest[:m.start()] + rest[m.end():]).strip()
    out = (f"<b>{esc(head)}</b> — " if head else "") + esc(rest)
    out += f' <span style="color: {GRAY}">({esc(", ".join(extra))})</span>' if extra else ""
    out += "".join(f' <span style="white-space: nowrap; color: {GRAY}">(✗ {esc(w)})</span>'
                   for w in wrongs)                                   # 취소선은 hwpx로 옮길 수 없어 ✗만, 테두리 상자는 지저분해 뺌(11-26)
    return out


def practice_teacher_rows(p: dict, w: dict | None = None) -> list[str]:
    """본문 문장 어법: 학생용과 같은 문항(같은 보기 차례) 아래에 수업 준비 상자 — 구조(문장 위 표시), 정답, 까닭, 해석,
    더 짚기(같은 문장의 다른 문법), 출제 예상(워크북 expect). 묻는 점은 문항 오른쪽에 이미 있다(사용자 11-26 "강사가 수업
    준비를 많이 했다는 것을 학생이 느낄 수 있을 수준")."""
    expect = (w or {}).get("expect", {})
    out = []
    for s in balanced(p["sentences"]):
        answers = answers_of(s["check"])
        shown = " ".join(f"({MARKS[k]}) {esc(a)}" for k, a in enumerate(answers)) if len(answers) > 1 else esc(answers[0])
        reason = grammar_reason(s)
        rows = [("구조", structure_html(s, answers)), ("정답", f"<b>{shown}</b>"),
                ("까닭", "<br>".join(note_html(r) for r in reason.split(" / "))), ("해석", esc(s["ko"]))]
        more = [g for g in s.get("grammar", []) if g not in reason.split(" / ")]
        if more:
            rows.append(("더 짚기", "<br>".join(f"· {note_html(g)}" for g in more)))
        if (e := expect.get(str(s["n"]))) and len(e) >= 2:
            rows.append(("출제 예상", f"<b>{esc(e[0])}</b> · {esc(e[1])}"))
        out.append(f"<section>{practice_item(s)}{teach_note(rows)}</section>")
    return out


def mc_teacher_blocks(items: list[dict]) -> list[str]:
    """5지선다 어법: 학생용과 같은 문항 아래에 정답과 선지마다 풀이(정답 선지 줄은 굵게)."""
    made = []
    for k, it in enumerate(items, 1):
        why = [(CIRCLED[n], f"<b>{esc(w)}</b>" if n + 1 == it["answer"] else esc(w)) for n, w in enumerate(it["why"])]
        head = [("정답", f'<b>{CIRCLED[it["answer"] - 1]}</b>' + (f' &nbsp;<span style="color: {GRAY}">{esc(source_note(it["from"]).rstrip(" ·"))}</span>'
                                                                   if it.get("from") else ""))]
        made.append(mc_item(k, it) + teach_note(head + why))
    return [task_head("어법", "물음에 알맞은 답을 고르세요.") + made[0], *made[1:]]


QUIZ_TEACHER_COLS = "30px 128px 1fr 1.15fr"      # 학생용과 같은 네 칸, 답이 들어가 유의어·반의어 칸만 넓힘


def bold_word(place: str, word: str) -> str:
    """본문 덩어리에서 그 단어만 굵게(리뷰 11-27: 첫 글자 앞부분 일치로 into·increase·an까지 굵어지고 &amp;가 깨짐).
    단어 전체가 그대로 있으면 그것을, 아니면 뜻 있는 낱말마다 굴린 꼴(끝 세 글자 안)을 낱말 단위로 찾는다. 자리를 찾은 뒤에 esc 한다."""
    spans = []
    if m := re.search(rf"(?i)(?<![A-Za-z]){re.escape(word)}(?![A-Za-z])", place):
        spans = [m.span()]
    else:
        for t in (t for t in re.findall(r"[a-z'-]+", word.lower()) if t not in digest.SKIP and len(t) > 2):
            if m := re.search(rf"(?i)(?<![A-Za-z]){re.escape(t)}[a-z]{{0,3}}(?![A-Za-z])", place):
                spans.append(m.span())
    out, at = "", 0
    for a, b in sorted(set(spans)):
        if a < at:
            continue
        out += esc(place[at:a]) + f"<b>{esc(place[a:b])}</b>"
        at = b
    return out + esc(place[at:])


def quiz_teacher_cell(k: int, w: list, signs: list[str], place: str) -> str:
    """강사용 단어 시험 한 칸: 학생용과 같은 줄(번호·단어·뜻·= 또는 ↔)에 답을 써 넣고, 아래에 본문에서 쓰인 덩어리(단어 굵게)."""
    sign = digest.asked_sign(k, signs)                     # 학생용 quiz_panel과 한 규칙(리뷰 11-27: 두 곳에 따로 적혀 있었음)
    other = "=" if sign == "↔" else "↔"
    ans = w[3] if sign == "=" else w[4]
    alt = w[3] if other == "=" else w[4]
    also = f' <span style="color: {GRAY}; font-weight: 400">{other} {esc(alt)}</span>' if other in signs and alt != "–" else ""
    fit = "font-size: 11.5px; line-height: 1.15" if len(w[0]) > digest.LONG_WORD else "white-space: nowrap"
    word = f'<span style="text-align: center; {fit}"><b>{esc(w[0])}</b>&nbsp;{digest.pos_badge(w[1])}</span>'
    line = (f"border-left: 1px solid {LINE}; align-self: stretch; display: flex; align-items: center; padding-left: 6px; "
            f"text-align: left; line-height: 1.3")
    filled = f"color: {ACC_TEXT}; font-weight: 700"
    head = (f'<div style="display: grid; grid-template-columns: {QUIZ_TEACHER_COLS}; min-height: {digest.QUIZ_ROW_H}px; align-items: center">'
            f'<b style="color: {MAIN}; text-align: center">{k:02d}</b>{word}<span style="{line}; {filled}">{esc(w[2])}</span>'
            f'<span style="{line}; {filled}; font-size: {FS_CAP}px">{sign} {esc(ans)}</span></div>')
    shown = bold_word(place, w[0]) if place else ""
    under = (f'<div style="padding: 0 0 4px 30px; font-size: {FS_NOTE}px; color: {GRAY}; line-height: 1.45; text-align: left">'
             f'{("본문 … " + shown + " …") if shown else ""}{also}</div>') if shown or also else ""
    return f'<div style="border-bottom: 1px solid {LINE}">{head}{under}</div>'


def quiz_teacher(p: dict, d: dict) -> list[str]:
    """강사용 단어 시험: 학생용과 같은 문항·차례·2단 꼴에 답을 채우고 칸마다 본문 쓰임(사용자 11-26 "학생은 문제를 푸는 형식의
    자료면, 강사도 자료에도 문자를 함께 넣어두고 정답 및 해설 지도를 위한 자료를 넣는 방식으로"). 줄(두 칸)마다 쪽을 나눌 수 있다."""
    picked = digest.quiz_items(d["words"], p["sentences"])
    by_n = {s["n"]: s for s in p["sentences"]}

    def place(w: list) -> str:
        n = digest.word_place(w, d["sentences"], d.get("at", {}))
        parts = [t for t in re.findall(r"[a-z'-]+", w[0].lower()) if t not in digest.SKIP]
        return near(sentence(p, n), parts) if n in by_n else ""
    cells = [quiz_teacher_cell(k, w, signs, place(w)) for k, (w, signs) in enumerate(picked, 1)]
    rows = [f'<div style="display: grid; grid-template-columns: 1fr 1fr; column-gap: 24px; font-size: {FS_TEXT}px">{"".join(cells[i:i + 2])}</div>'
            for i in range(0, len(cells), 2)]
    head = task_head("단어", "단어의 뜻과 유의어(=) 또는 반의어(↔)를 쓰세요.")
    note = (f'<div style="font-size: {FS_NOTE}px; color: {GRAY}; margin: -2px 0 4px">채점: 뜻은 본문에서 쓰인 뜻이면 맞음 · '
            f'유의어·반의어는 칸의 표(= 또는 ↔)와 달라도 하나만 맞으면 맞음(회색 글자도 정답)</div>')
    if not rows:                                           # 낼 단어가 없으면 학생용처럼 머리만(리뷰 11-27: rows[0] 오류)
        return [f'<section style="padding-top: 14px">{head}{note}</section>']
    return [f'<section style="padding-top: 14px">{head}{note}<div style="{TABLE_TOP}">{rows[0]}</div></section>', *rows[1:]]


def translate_teacher(p: dict) -> list[str]:
    """강사용 해석: 학생용과 같은 문장(성분 밑줄·이름 표시) 아래에 끊어 읽기·해석·채점 포인트·글 속 역할
    (사용자 11-26 "답지식으로 만들지말고", "문장에 어떤 시각적인 표시도")."""
    rows = []
    for s in p["sentences"]:
        note = [("해석", esc(s["ko"])),                # 끊어 읽기는 문장 속 / 로 보이므로 줄을 따로 두지 않음(11-26 "정리되어있지않음")
                ("채점 포인트", "<br>".join(f"· {note_html(g)}" for g in s["grammar"][:2])) if s.get("grammar") else None,
                ("흐름", f'<span style="color: {GRAY}">{esc(s["flow"])}</span>') if s.get("flow") else None]
        rows.append(f'<section style="padding: 10px 0 4px"><div style="display: grid; grid-template-columns: 34px 1fr">'
                    f'<b style="color: {MAIN}; font-size: {FS_BODY}px; line-height: 1.7">{s["n"]:02d}</b>'
                    f'<div style="min-width: 0">{structure_html(s, [])}</div></div>{teach_note([r for r in note if r])}</section>')
    return [task_head("해석", "문장을 우리말로 옮기세요.") + rows[0], *rows[1:]]


# ---------------------------------------------------------------- 쪽으로 나누기

def pages_of(sections: list[list[str]], fresh: bool = False, gap: int = 18) -> list[str]:
    """구역들을 쪽에 채운다. fresh: 구역마다 새 쪽에서 시작. 구역 머리만 쪽 끝에 남지 않게 첫 조각에는 머리가 함께 들어 있다."""
    blocks = [(b, k) for k, sec in enumerate(sections) for b in sec]
    heights = g.measure_flow([b for b, _ in blocks])
    group_h = table_heights(blocks, heights)
    pages: list[str] = []
    cur, used, last = "", 0.0, -1
    for (b, k), h, whole in zip(blocks, heights, group_h):
        space = gap if cur and k != last else 0
        moved = whole <= g.ROOM and used + space + whole > g.ROOM      # 한 쪽에 들어가는 표는 쪽 사이에서 가르지 않고 통째로 다음 쪽에(사용자 2026-11-26)
        if cur and (used + space + h > g.ROOM or (fresh and k != last) or moved):
            pages.append(cur)
            cur, used, space = "", 0.0, 0
        cur += f'<div style="padding-top: {space}px">{b}</div>' if space else b
        used, last = used + space + h, k
    return [*pages, cur]


def table_heights(blocks: list[tuple[str, int]], heights: list[float]) -> list[float]:
    """조각마다: 표의 첫 조각이면 그 표 전체 높이, 아니면 0(표 줄이 아니거나 이어지는 줄)."""
    out = [0.0] * len(blocks)
    for i, (b, k) in enumerate(blocks):
        if isinstance(b, Row):
            continue
        j = i + 1
        while j < len(blocks) and isinstance(blocks[j][0], Row) and blocks[j][1] == k:
            j += 1
        out[i] = sum(heights[i:j]) if j > i + 1 else 0.0
    return out


# ---------------------------------------------------------------- 문서

Page = tuple[str, str]                           # (쪽 제목, 쪽 html)


class Maker:
    """한 지문의 문서들."""

    def __init__(self, p: dict, meta: dict, d: dict | None, w: dict) -> None:
        self.p, self.meta, self.d, self.w = p, meta, d, w

    def page(self, doc: str, side: str, no: int, body: str, stage: str = "") -> Page:
        """side가 비면 강사용·학생용 표시와 날짜·이름 칸이 없는 같은 쪽."""
        p = {**self.p, "doc": doc, "side": side}
        if side == "학생용":
            p["right_html"] = f'<div style="margin-left: auto">{date_name(110)}</div>'
        elif stage:
            p["stages"] = [s for s in TEACHER_STAGES if (s != "수업 준비" or self.w) and (s != "한 장 요약" or not self.w.get("four_cuts"))]
        else:
            p["right_html"] = f'<b style="margin-left: auto; color: {GRAY}; font-size: {FS_CAP}px">{esc(doc)}</b>'
        title = f'{self.p["no"]}번 {doc} {no}'
        return title, g.make_page(title, self.meta, p, {stage} if stage else set(), no, body)

    def plain(self, doc: str, side: str, bodies: list[str]) -> list[Page]:
        return [self.page(doc, side, k, b) for k, b in enumerate(bodies, 1)]

    # ---- 강사용
    def teach_solve(self) -> list[Page]:
        """원본 문제 강사용은 한 쪽(사용자 11-27 "그냥 1쪽이내에끝내", "원본 문제를 넣어두긴 해야해"):
        원본 문제(표시) + 오른쪽 정답·선지 풀이 → 푸는 순서. 출제 포인트 판정은 자리가 남을 때만."""
        p = self.p
        solve = self.w.get("lesson", {}).get("solve", [])
        slot = "<!--답 판-->"                                   # 표시는 왼쪽 문제에만(오른쪽 풀이 글의 같은 낱말에 걸리지 않게)
        problem, missed = mark_problem(mark_answer(number_sentences(g.problem_block(p, slot), p), p), solve)
        problem = problem.replace(slot, answer_panel(p))
        if missed:
            raise ValueError(f'{p["no"]}번 원본 문제에 표시 못 한 근거 말(본문에 꼭 한 번 나오는 말로): {", ".join(missed)}')
        steps = f'<section style="padding-top: 12px">{sec_head("푸는 순서", "원본 문제의 ❶❷ 표시와 같은 차례")}{solve_table(solve)}</section>' if solve else ""
        basis = f'<div style="padding-top: 12px">{g.basis_block(p)}</div>'
        hs = g.measure_flow([problem, steps, basis])
        if hs[0] + hs[1] > g.ROOM:
            raise ValueError(f'{p["no"]}번 원본 문제 강사용이 한 쪽을 넘음: 문제 {hs[0]:.0f} + 푸는 순서 {hs[1]:.0f} > {g.ROOM}(푸는 순서를 줄일 것)')
        body = problem + steps + (basis if sum(hs) <= g.ROOM else "")
        return self.plain("원본 문제", "강사용", [body])

    def teach_lesson(self) -> list[Page]:
        p = self.p
        opening = ([lesson_body(p, self.w)] if self.w else []) + ([qr_body(p)] if SHOW_QR and qr.ready() else [])
        bodies: list[tuple[str, str]] = [(b, "수업 준비") for b in opening]
        blocks = g.tidy_blocks([(overview(p), "overview", 0), *((sentence_row(s), "sentence", s["n"]) for s in p["sentences"])])
        blocks, heights = g.pick_spacing(p, blocks, g.measure_flow([b[0] for b in blocks]))
        bodies += [(g.page_body(group, left), "문장 분석") for group, left in g.paginate(blocks, heights)]
        if not self.w.get("four_cuts"):                       # 네 컷이 있으면 2 한 장 요약 문서로 따로 둔다
            bodies.append((g.recap_body(p), "한 장 요약"))
        return [self.page("수업자료", "강사용", k, b, stage) for k, (b, stage) in enumerate(bodies, 1)]

    def teach_words(self) -> list[Page]:
        if not self.d:
            return self.plain("단어 목록", "강사용", [g.vocab_block(self.p)])
        rows = rows_table("40px 124px 1fr 1.1fr 0.9fr 1.3fr", ["번호", "단어", "뜻", "유의어 =", "반의어 ↔", "본문"], word_places(self.p, self.d))
        return self.plain("단어 목록", "강사용", pages_of([titled("단어 목록", rows, f'{len(self.d["words"])}개')]))

    # ---- 학생용
    def lesson(self) -> list[Page]:
        def made(look: tuple[int, int, int]) -> list[str]:
            cards = lines.fit([student_card(s, look) for s in self.p["sentences"]], g.CONTENT_W, g.FONTS, g.TEXT_FLOW)
            return pages_of([[overview(self.p), sec_head("문장") + cards[0], *cards[1:]]])
        roomy, tight = made(ROOMY), made(TIGHT)
        cards = tight if len(tight) < len(roomy) else roomy
        return self.plain("수업자료", "학생용", cards)

    def grammar(self) -> list[Page]:
        rows = practice_rows(self.p)
        sections = [[practice_head(True) + rows[0], *rows[1:]]]
        if self.w.get("grammar"):
            sections.append(mc_blocks(self.w["grammar"]))
        return self.plain("어법", "학생용", pages_of(sections, fresh=True))

    def grammar_teacher(self) -> list[Page]:
        """강사용 어법: 학생용 문제지 그대로 + 문항마다 아래에 정답·해설(답 표 꼴은 쓰지 않음, 사용자 11-26)."""
        rows = practice_teacher_rows(self.p, self.w)
        sections = [[practice_head(True) + rows[0], *rows[1:]]]
        if self.w.get("grammar"):
            sections.append(mc_teacher_blocks(self.w["grammar"]))
        return self.plain("어법", "강사용", pages_of(sections, fresh=True))

    def docs(self) -> list[tuple[str, list[Page]]]:
        """(문서 이름, 쪽들). 학생용과 강사용이 같은 이름으로 짝을 이룬다."""
        p, d, w = self.p, self.d, self.w
        words = [b for _, b in g.digest_pages(d)] if d else [g.vocab_block(p)]
        # 차례(사용자 2026-11-26): 원본 문제 → 한 장 요약 → 수업자료 → 내용 복습 → 단어·어법 → (문제 세트: 변형 → 동형 → 실전예상)
        pairs: list[tuple[str, list[Page], list[Page]]] = [
            ("1 원본 문제", self.plain("원본 문제", "학생용", [g.solve_body(p)]), self.teach_solve()),     # 원본 문제가 맨 앞(사용자 2026-11-26)
        ]
        if w.get("four_cuts"):                                 # 한 장 요약: 강사용과 학생용이 같은 쪽
            recap = four_cuts.body(p, w["four_cuts"])
            same = self.plain("한 장 요약", "", [recap])           # 강사용·학생용 표시 없이 같은 쪽(사용자 2026-11-26)
            pairs.append(("2 한 장 요약", same, same))
        pairs.append(("3 수업자료", self.lesson(), self.teach_lesson()))
        pairs += [
            ("4-1 해석", self.plain("해석", "학생용", pages_of([translate_blocks(p)])), self.plain("해석", "강사용", pages_of([translate_teacher(p)])))]
        if w:
            pairs.append(("4-2 문장 요약", self.plain("문장 요약", "학생용", pages_of([read_blocks(p)])), self.plain("문장 요약", "강사용", pages_of([read_blocks(p, answers=True)]))))
        pairs.append(("5-1 단어 목록", self.plain("단어 목록", "학생용", words), self.teach_words()))
        if d:
            pairs.append(("5-2 단어 시험", self.plain("단어 시험", "학생용", [digest.quiz_panel(d["words"], p["sentences"])]), self.plain("단어 시험", "강사용", pages_of([quiz_teacher(p, d)]))))
        pairs.append(("5-3 어법", self.grammar(), self.grammar_teacher()))
        return [(f"{side}/{name}", pages) for name, student, teacher in pairs for side, pages in (("학생용", student), ("강사용", teacher))]


def build(data: dict, folder: Path) -> tuple[dict[str, Page], list[list[str]], list[dict]]:
    """(쪽 파일, 캔버스의 줄, 문서 목록)."""
    data, digests = g.prepare(data, folder)
    files: dict[str, Page] = {}
    rows, docs = [], []
    for k, p in enumerate(data["passages"]):
        d, w = digests.get(p["no"]), load_workbook(folder, p["no"])
        if bad := (digest.check(d, p) if d else []) + (check_workbook(w, p) if w else []):
            raise SystemExit(f'{p["no"]}번 수업 준비 자료: ' + " / ".join(bad))
        p = flowline.laid(with_workbook(digest.with_digest(p, d) if d else p, w))
        for n, (name, pages) in enumerate(Maker(p, data["meta"], d, w).docs(), 1):
            names = ["Main.dc.html" if not files and j == 1 else f'P{p["no"]}_{n}_{j}.dc.html' for j in range(1, len(pages) + 1)]
            files.update(zip(names, pages))
            rows.append(names)
            docs.append({"name": name, "set": k, "files": names})
    return files, rows, docs
