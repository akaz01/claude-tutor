"""변형 문제 세트: 한 지문에서 만든 변형 문항을 한 쪽에 두 문항씩 한 문서에, 강사용은 문항마다 풀이 강의.

사용자 2026-11-26 "변형 문제는 한쪽에 2문제", "문서도 하나로 만들어줘". 같은 지문의 문항은 서로 답이 보이기 쉬우므로
나란히 놓이는 두 문항은 자료에서 서로 덜 알려 주는 짝으로 놓는다. 유형 표시는 강사용에만 둔다.
문서: 학생용 6 변형문제, 강사용 6 변형문제. 강의는 lecture_<번호>.json이 있을 때(없으면 짧은 해설).
사용법: python gen_variants.py variants_23.json <캔버스 루트> [문항번호,문항번호]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / d) for d in ("common", "english", "korean", "math")]

import docs
import gen_english as g
from check_variants import run as run_checks
from gen_english import A4_H, A4_W, PAD_X, PROBLEM_SIZES, ROOT, foot, write_canvas
from sheet_page import page
from parts import (band, date_name, ACC_SOFT, ACC_TEXT, ACC_TINT, CIRCLED, FS_NOTE, FS_SEC, FS_TEXT, FS_TITLE, GRAY, INK, LABEL_W, LINE,
                   MAIN, RADIUS, ROW_HEAD, SUBJECT, TABLE_TOP, TD, TH, esc, sec_head)
from type_basis import GRADES, fmt, grade_of, judge
from soft import pill
from variants import with_source, build, load, load_set, original_of, row_of, sentence, typeset_class

ITEM_W = 714                       # 문항 폭(쪽 너비 전체)
GRADE_W = 44
WRITE_LINE_H = 28                  # 손글씨 줄 높이
PER_PAGE = 2                       # 한 쪽의 문항 수
ITEM_GAP = 24                      # 문항 사이의 가장 좁은 간격


# ---------------------------------------------------------------- 쪽 틀

def head(meta: dict, p: dict, right: str, name: str = "변형 문제") -> str:
    badge = (f'<div style="width: 52px; height: 52px; background: {MAIN}; color: #FFFFFF; display: flex; '
             f'flex-direction: column; align-items: center; justify-content: center; line-height: 1; '
             f'border-radius: {RADIUS}px {RADIUS}px {RADIUS}px 0"><span style="font-size: {FS_NOTE}px; '
             f'font-weight: 700; opacity: .85; margin-bottom: 3px">{esc(SUBJECT)}</span>'
             f'<span style="font-size: {FS_TITLE}px; font-weight: 900">{p["no"]}</span></div>')
    title = (f'<div style="line-height: 1.3"><div style="font-size: {FS_SEC}px; font-weight: 900; color: {INK}">{esc(name)}</div>'
             f'<div style="font-size: {FS_NOTE}px; color: {GRAY}">{esc(meta["exam"])} · {esc(meta["grade"])}</div></div>')
    rule = (f'<div style="position: absolute; left: 0; right: 0; bottom: -4px; height: 4px; '
            f'{band(52)}"></div>')
    return (f'<header style="position: absolute; left: {PAD_X}px; right: {PAD_X}px; top: 20px; display: flex; '
            f'align-items: center; gap: 12px; padding-bottom: 8px">{badge}{title}'
            f'<div style="margin-left: auto">{right}</div>{rule}</header>')


def name_fields() -> str:
    return date_name(96)


def make_page(title: str, meta: dict, p: dict, no: int, right: str, body: str, name: str = "변형 문제") -> str:
    return page(title, A4_W, A4_H, ROOT, head(meta, p, right, name) + body + foot(no, meta, p))


# ---------------------------------------------------------------- 문항 쪽

class ItemTypeset(typeset_class()):
    """수능 조판을 쪽 너비에 맞춰 쓴다(글자는 분석지의 원본 문제와 같은 크기)."""

    def __init__(self, subject: str) -> None:
        super().__init__(subject)
        self.s = {**self.s, **PROBLEM_SIZES}

    def column_width(self) -> float:
        return ITEM_W - self.s["num_px"] * 0.95


def lines(n: int) -> str:
    return "".join(f'<div style="height: {WRITE_LINE_H}px; border-bottom: 1px solid {LINE}"></div>' for _ in range(n))


def choice_item_body(item: dict, p: dict, v: dict) -> str:
    ts = ItemTypeset("영어")
    return f'<div style="padding-top: 6px">{ts.item({**build(item, p, v), "source": v["source"]})}</div>'


# ---------------------------------------------------------------- 서술형 쪽

SERIF = "'Noto Serif KR', 'Batang', serif"
EN_FONT = "'Tinos', 'Times New Roman', 'Noto Serif KR', serif"


def condition_box(conditions: list[str], ko: float = FS_TEXT) -> str:
    """<조건>과 조건들을 한 줄에 이어(길면 다음 줄로)."""
    cells = " &#160; ".join(f'<span style="white-space: nowrap">{k}. {esc(c)}</span>' for k, c in enumerate(conditions, 1))
    return (f'<div style="border: 1px solid {INK}; padding: 6px 12px; font-size: {ko}px; line-height: 1.6; text-align: left; '
            f'margin: 8px 0"><b>&lt;조건&gt;</b>&#160;&#160;{cells}</div>')


def word_box(words: list[str], en: str, ko: float = FS_TEXT) -> str:
    cells = " / ".join(f'<span style="white-space: nowrap">{esc(w)}</span>' for w in words)
    return (f'<div style="border: 1px solid {INK}; padding: 8px 12px; margin: 8px 0; text-align: center; {en}">'
            f'<b style="font-family: {SERIF}; font-size: {ko}px">&lt;보기&gt;</b>&#160;&#160;{cells}</div>')


def blank_span(width: int = 130) -> str:
    return f'<span style="display: inline-block; width: {width}px; border-bottom: 1px solid {INK}"></span>'


def sub_stimulus(sub: dict, p: dict, en: str, ko: float = FS_TEXT) -> str:
    """자료: (1) 두 문장 상자, (2) 이어지는 글에 빈칸. 빈칸 문장은 글 안에 넣고 우리말은 따로 뗀다."""
    if "passage_n" in sub:
        text = sentence(p, sub["passage_n"]).removeprefix(sub.get("trim", ""))
        if sub.get("star"):
            text = text.replace(*sub["star"], 1)
        body = f'{esc(text[:1].upper() + text[1:])} {esc(sub["blank"]).replace("_" * 20, blank_span())}'
        return (f'<p style="margin: 0; text-indent: 1em; {en}; text-align: justify">{body}</p>{note_line(sub)}'
                f'<p style="margin: 8px 0 0; font-size: {ko}px; line-height: 1.6"><b>[우리말]</b> {esc(sub["ko"])}</p>')
    lead = (f'<p style="margin: 0 0 6px; {en}"><b style="font-family: {SERIF}; font-size: {FS_TEXT}px">[앞 문장]</b> '
            f'{esc(sub["lead"])}</p>' if sub.get("lead") else "")
    rows = "".join(f'<p style="margin: 0">{esc(x)}</p>' for x in sub["box"])
    return f'{lead}<div style="border: 1px solid {INK}; padding: 8px 12px; {en}">{rows}</div>'


def note_line(sub: dict) -> str:
    notes = "&#160;&#160;".join(esc(n) for n in sub.get("notes", []))
    return (f'<p style="margin: 4px 0 0; text-align: right; font-family: {EN_FONT}; font-size: {FS_TEXT}px">{notes}</p>'
            if notes else "")


def sub_block(sub: dict, p: dict, en_px: float = FS_TEXT + 1, ko_px: float = FS_TEXT) -> str:
    en = f"font-family: {EN_FONT}; font-size: {en_px}px; line-height: 1.55"
    ask = (f'<p style="margin: 0 0 6px; font-size: {ko_px}px; line-height: 1.6"><b>{sub["label"]}</b> {esc(sub["ask"])}</p>'
           if sub["ask"] else "")
    words = word_box(sub["words"], en, ko_px) if "words" in sub else ""
    return (f'<div style="margin-top: {12 if ask else 4}px">{ask}{sub_stimulus(sub, p, en, ko_px)}{"" if "passage_n" in sub else note_line(sub)}{words}{condition_box(sub["conditions"], ko_px)}'
            f'<div style="font-size: {ko_px}px; margin-top: 4px"><b>답:</b>{lines(sub["lines"])}</div></div>')


def writing_body(item: dict, p: dict, v: dict) -> str:
    stem = (f'<p style="margin: 0; font-family: {SERIF}; font-size: {FS_TEXT}px"><b style="font-size: 15px">{item["no"]}.</b>&#160;'
            f'{esc(item["stem"])}</p>')
    stem = with_source(stem, v["source"])
    subs = "".join(sub_block(s, p) for s in item["subs"])
    return f'<div style="display: flex; flex-direction: column; flex: 1; padding-top: 6px">{stem}{subs}</div>'


# ---------------------------------------------------------------- 출제 설계표

def table(cols: str, heads: list[tuple[str, bool]], rows_html: str) -> str:
    head_html = "".join(f'<div style="{TH}; text-align: center">{t}</div>' for t, _ in heads)
    return (f'<div style="display: grid; grid-template-columns: {cols}; font-size: {FS_TEXT}px; line-height: 1.5; '
            f'{TABLE_TOP}">{head_html}{rows_html}</div>')


def blueprint_rows(v: dict, blueprint: dict, grades: dict[str, str]) -> str:
    made: dict[str, list[int]] = {}        # 한 설계 줄로 낸 문항이 여럿일 수 있다(서술형 두 개 등)
    for it in v["items"]:
        made.setdefault(it["row"], []).append(it["no"])
    order = {g: k for k, g in enumerate(GRADES)}
    rows = sorted(blueprint["rows"], key=lambda r: order[grades[r["type"]]])
    out = ""
    for r in rows:
        g = grades[r["type"]]
        tint = f"; background: {ACC_TINT}; color: {ACC_TEXT}" if g == "A" else f"; color: {MAIN}"
        no = f'{", ".join(map(str, made[r["id"]]))}번' if r["id"] in made else "—"
        out += (f'<div style="{ROW_HEAD}{tint}">{g}</div>'
                f'<div style="{TD}; align-items: center; font-weight: 700; white-space: nowrap">{esc(r["label"])}</div>'
                f'<div style="{TD}; align-items: center; white-space: nowrap">{fmt(r["anchors"])}</div>'
                f'<div style="{TD}">{esc(r["target"])}</div><div style="{TD}">{esc(r["trap"])}</div>'
                f'<div style="{TD}; align-items: center; font-weight: 700">{no}</div>')
    return out


def design_page(v: dict, blueprint: dict, meta: dict, p: dict, no: int) -> str:
    grades = {r["type"]: grade_of(r) for r in judge(original_of(p))}
    ratio = blueprint["ratio"]
    heads = [("등급", True), ("유형", True), ("근거 문장", True), ("노릴 곳", False), ("함정", False), ("문항", True)]
    plan = table(f"{GRADE_W}px 92px 84px 1.2fr 1fr 48px", heads, blueprint_rows(v, blueprint, grades))
    notes = {"A": "지문에 자리가 뚜렷하고 학교 시험에 자주 나옴", "B": "어느 설명문에서나 나옴", "C": "자리는 있으나 드묾"}
    ratio_cells = "".join(
        f'<div style="{TD}; align-items: center; text-align: center; border-right: 1px solid {LINE}">'
        f'<b style="font-size: {FS_SEC}px; color: {ACC_TEXT if g == "A" else MAIN}">{g} {ratio.get(g, 0)}%</b>'
        f'<span style="font-size: {FS_NOTE}px; color: {GRAY}">{notes[g]}</span></div>' for g in notes)
    ratio_table = f'<div style="display: grid; grid-template-columns: repeat(3, 1fr); {TABLE_TOP}">{ratio_cells}</div>'
    body = (f'{sec_head("출제 설계표", "분석지의 출제 데이터와 변형 문항의 연결")}{plan}'
            f'<div style="margin-top: 20px">{sec_head("예상 문제지 비율", "한 시험지에는 지문 하나당 한 문항")}{ratio_table}</div>'
            )
    return make_page("출제 설계표", meta, p, no, f'<b style="color: {GRAY}; font-size: {FS_NOTE}px">출제 설계표</b>', body)


# ---------------------------------------------------------------- 정답과 해설

def answer_label(item: dict) -> str:
    return CIRCLED[item["answer"] - 1] if "answer" in item else "서술형"


def card_rows(rows: list[tuple[str, str]]) -> str:
    body = "".join(f'<div style="{ROW_HEAD}; color: {MAIN}; font-size: {FS_TEXT}px">{k}</div><div style="{TD}">{v}</div>'
                   for k, v in rows)
    return (f'<div style="display: grid; grid-template-columns: {LABEL_W}px 1fr; font-size: {FS_TEXT}px; line-height: 1.55; '
            f'{TABLE_TOP}">{body}</div>')


def wrong_html(wrong: dict[str, str]) -> str:
    cells = "".join(f'<div style="display: flex; gap: 6px"><span>{CIRCLED[int(k) - 1]}</span><span>{esc(t)}</span></div>'
                    for k, t in wrong.items())
    return f'<div style="display: grid; grid-template-columns: 1fr 1fr; column-gap: 24px; row-gap: 2px">{cells}</div>'


def answer_card(item: dict, row: dict, grade: str, problem: str = "") -> str:
    """정답·해설 카드. problem이 있으면 제목 아래에 문제를 그대로 싣고 그 아래에 해설(강사용 실전예상, 사용자 11-26 "답지식으로 만들지말고")."""
    ex = item["explain"]
    title = (f'<div style="display: flex; align-items: center; gap: 10px; margin: 0 0 6px">'
             f'<b style="font-size: {FS_SEC}px; color: {MAIN}">{item["no"]:02d}</b>'
             f'<b style="font-size: {FS_TEXT}px">{esc(row["label"])}</b>'
             f'<span style="font-size: {FS_TEXT}px; color: {ACC_TEXT}; border: 1px solid {ACC_SOFT}; border-radius: {RADIUS}px; '
             f'padding: 0 8px">{grade}등급</span>'
             f'<b style="margin-left: auto; font-size: {FS_TEXT}px; color: {ACC_TEXT}">{"정답 " if "answer" in item else ""}{answer_label(item)}</b></div>')
    link = row["use"]
    rows = [("핵심", esc(ex["key"])), ("근거", f'<span>{esc(ex["evidence"])} <span style="font-size: {FS_NOTE}px; color: {GRAY}">{esc(link)}</span></span>')]
    if "subs" in item:
        for s in item["subs"]:
            pts = " / ".join(s["scoring"])
            rows.append((s["label"] or "예시 답", f'<span style="font-family: {EN_FONT}; font-size: {FS_TEXT + 1}px">{esc(s["answer"])}</span>'
                                     f'<div style="line-height: 1.6"><b style="color: {MAIN}">채점</b> {esc(pts)}<br><b style="color: {MAIN}">유의</b> {esc(s["accept"])}<br>'
                                     f'<b style="color: {MAIN}">오답 예</b> {esc(s["wrong"])}</div>'))
    else:
        rows.append(("오답", wrong_html(ex["wrong"])))
    box = (f'<div style="border: 1px solid {LINE}; border-radius: {RADIUS}px; padding: 8px 14px; margin-bottom: 6px">{problem}</div>'
           if problem else "")
    return f'<section style="margin-top: 10px">{title}{box}{card_rows(rows)}</section>'


def quick_table(v: dict) -> str:
    cell = f"{TD}; align-items: center; text-align: center; border-right: 1px solid {LINE}"
    head_html = "".join(f'<div style="{TH}; text-align: center">{it["no"]}</div>' for it in v["items"])
    ans = "".join(f'<div style="{cell}; font-weight: 700">{answer_label(it)}</div>' for it in v["items"])
    return (f'{sec_head("빠른 정답")}<div style="display: grid; grid-template-columns: repeat({len(v["items"])}, 1fr); '
            f'font-size: {FS_TEXT}px; {TABLE_TOP}">{head_html}{ans}</div>')


# ---------------------------------------------------------------- 강의안

LECTURE_GAP = 30                                 # 강의 사이 간격
LECTURE_KEYS = ("skill", "logic", "final", "check", "ask", "mistakes")


def load_lecture(p: dict) -> dict:
    """lecture_<번호>.json(지문 자료와 같은 폴더). 없으면 짧은 해설을 싣는다."""
    try:
        return load(f'lecture_{p["no"]}.json')
    except SystemExit:
        return {}


def check_lecture(lec: dict, items: list[dict]) -> list[str]:
    bad = []
    for it in items:
        x = lec.get(str(it["no"]))
        if not x:
            bad.append(f'{it["no"]}번 강의안이 없음')
            continue
        bad += [f'{it["no"]}번: {k}가 비어 있음' for k in LECTURE_KEYS if not x.get(k)]
        if "answer" in it:
            marks = [k for k, c in enumerate(x["choices"], 1) if c[2] == "정답"]
            if len(x["choices"]) != len(it["choices"]) or marks != [it["answer"]]:
                bad.append(f'{it["no"]}번: 선지 풀이 {len(x["choices"])}개, 정답 표시 {marks}, 실제 정답 {it["answer"]}')
    return bad


def choice_rows(item: dict, x: dict) -> list[str]:
    rows = []
    for k, (text, (ko, why, trap)) in enumerate(zip(item["choices"], x["choices"])):
        english = re.search(r"[A-Za-z]{3}", text)
        left = f'{esc(text)}<div style="color: {GRAY}; font-size: {FS_NOTE}px">{esc(ko)}</div>' if english else esc(ko.lstrip(CIRCLED).strip()) or "–"
        tone = f'<b style="color: {ACC_TEXT}">{esc(trap)}</b>' if trap == "정답" else esc(trap)
        rows.append([CIRCLED[k], left, tone, esc(why)])
    if all(r[1] == "–" for r in rows):                                                     # 자리만 고르는 문항(삽입)은 내용 칸이 없다
        return docs.rows_table("46px 92px 1fr", ["선지", "판정", "강의할 말"], [[r[0], *r[2:]] for r in rows])
    return docs.rows_table("46px 1.1fr 92px 1.3fr", ["선지", "내용", "판정", "강의할 말"], rows)


def writing_rows(item: dict) -> list[str]:
    rows = []
    for s in item["subs"]:
        name = s["label"] or "답"
        rows += [[esc(f"{name} 모범 답"), f'<span style="font-family: {EN_FONT}; font-size: {FS_TEXT + 1}px">{esc(s["answer"])}</span>'],
                 [esc(f"{name} 채점"), "<br>".join(esc(t) for t in s["scoring"])], [esc(f"{name} 유의"), esc(s["accept"])], [esc(f"{name} 오답 예"), esc(s["wrong"])]]
    return docs.rows_table("110px 1fr", ["구분", "내용"], rows)


def logic_rows(x: dict) -> list[str]:
    """풀이: 단계 | 지문의 근거 | 그래서."""
    rows = [[str(k), f'<b style="color: {MAIN}">{esc(step)}</b>', f'<span style="font-family: {EN_FONT}; font-size: {FS_TEXT + 1}px">{esc(proof)}</span>', esc(so)]
            for k, (step, proof, so) in enumerate(x["logic"], 1)]
    return docs.rows_table("46px 108px 1.15fr 1.35fr", ["순서", "할 일", "근거", "그래서"], rows)


def final_box(x: dict) -> str:
    return (f'<div style="margin-top: 8px; border: 1.5px solid {ACC_TEXT}; border-radius: {RADIUS}px; padding: 8px 14px; font-size: {FS_TEXT}px; line-height: 1.6">'
            f'<div><b style="color: {ACC_TEXT}">결론</b>&nbsp;&nbsp;<b>{esc(x["final"])}</b></div><div><b style="color: {MAIN}">검산</b>&nbsp;&nbsp;{esc(x["check"])}</div></div>')


def word_line(words: list[list[str]]) -> str:
    """선지의 단어를 한 줄로 이어서: 단어 뜻 = 유의어 ↔ 반의어."""
    def one(w: list[str]) -> str:
        syn = f' <span style="color: {GRAY}">= {esc(w[2])}</span>' if w[2] != "–" else ""
        ant = f' <span style="color: {ACC_TEXT}">↔ {esc(w[3])}</span>' if w[3] != "–" else ""
        return f'<span style="white-space: nowrap"><b>{esc(w[0])}</b> {esc(w[1])}{syn}{ant}</span>'
    return f'<div style="font-size: {FS_TEXT}px; line-height: 1.8; text-align: left">' + " &nbsp;/&nbsp; ".join(one(w) for w in words) + "</div>"


def lecture_blocks(item: dict, row: dict, grade: str, x: dict, p: dict, v: dict) -> list[str]:
    """한 문항의 풀이 강의: 문제 → 묻는 것 → 풀이(근거와 판단) → 결론·검산 → 선지 하나씩(서술형은 채점) → 쓰이는 어법·단어 → 수업 질문 → 실수."""
    title = (f'<div style="display: flex; align-items: center; gap: 10px; margin-bottom: 8px"><b style="font-size: {FS_TITLE}px; color: {MAIN}">{item["no"]:02d}</b>'
             f'<b style="font-size: {FS_SEC}px">{esc(row["label"])}</b>{pill(f"{grade}등급", grade == "A")}'
             f'<b style="margin-left: auto; font-size: {FS_SEC}px; color: {ACC_TEXT}">{"정답 " if "answer" in item else ""}{answer_label(item)}</b></div>')
    writing = item.get("kind") == "writing"
    problem = "".join(sub_block({**s, "lines": 0}, p) for s in item["subs"]) if writing else ItemTypeset("영어").item({**build(item, p, v), "source": None})

    def part(name: str, body: str, note: str = "") -> str:
        return f'<div style="padding-top: 12px">{sec_head(name, note)}{body}</div>'

    def parts(name: str, rows: list[str], note: str = "") -> list[str]:
        """줄마다 나뉠 수 있는 표(구역 이름은 첫 줄과 함께)."""
        return [part(name, rows[0], note), *rows[1:]]
    logic = logic_rows(x)
    logic = [*logic[:-1], logic[-1] + final_box(x)]          # 결론은 마지막 줄과 함께
    answer = parts("채점", writing_rows(item)) if writing else parts("선지 하나씩", choice_rows(item, x))
    grammar = parts("풀이에 쓰이는 어법", docs.rows_table("200px 1.3fr 1fr", ["말", "설명", "예문"], [[esc(c) for c in g] for g in x["grammar"]])) if x.get("grammar") else []
    words = [part("선지의 단어", word_line(x["words"]))] if x.get("words") else []
    return [title + f'<div style="border: 1px solid {LINE}; border-radius: {RADIUS}px; padding: 8px 14px">{problem}</div>',
            *parts("풀이", logic, f'묻는 것: {x["skill"]}'), *answer, *grammar, *words,
            part("수업 질문", docs.pairs_table(x["ask"], "이렇게 묻는다", "기대하는 답", 300)), part("자주 하는 실수", docs.pairs_table(x["mistakes"], "학생의 실수", "바로잡아 주는 말", 230))]


def lecture_pages(items: list[dict], v: dict, blueprint: dict, p: dict, lec: dict) -> list[str]:
    """문항 강의를 이어 담은 쪽들(강의안 자료가 없으면 짧은 해설)."""
    grades = {r["type"]: grade_of(r) for r in judge(original_of(p))}
    rows = [(it, row_of(it, blueprint)) for it in items]
    # 첫머리 '쓰임 안내'는 뺐다(사용자 11-26 "쓰임 안내 문구는 빼고 진행해": 변형이 2문항이 되고 두 문항이 서로 답을 보이지 않게 검사하므로)
    if not lec:
        return docs.pages_of([[answer_card(it, row, grades[row["type"]])] for it, row in rows])
    return docs.pages_of([lecture_blocks(it, row, grades[row["type"]], lec[str(it["no"])], p, v) for it, row in rows], gap=LECTURE_GAP)


# ---------------------------------------------------------------- 캔버스

def make_files(variants_file: str, only: list[int] | None = None) -> tuple[dict[str, tuple[str, str]], dict, dict]:
    """only: 만들 문항 번호(비우면 모두)."""
    v, blueprint, data = load_set(variants_file)
    p, meta = data["passages"][0], data["meta"]
    failed = [msg for ok, msg in run_checks(variants_file) if not ok]
    if failed:
        raise SystemExit("점검 실패: " + " / ".join(failed))
    v = named(v, meta, p)
    items = [it for it in v["items"] if not only or it["no"] in only]
    if only and len(items) != len(only):
        raise SystemExit(f'없는 문항 번호: {sorted(set(only) - {it["no"] for it in items})}')
    lec = load_lecture(p)
    if lec and (bad := check_lecture(lec, items)):
        raise SystemExit("강의안 자료: " + " / ".join(bad))
    files: dict[str, tuple[str, str]] = {"Main.dc.html": ("출제 설계표", design_page(v, blueprint, meta, p, 1))}
    for k, body in enumerate(two_a_page(student_bodies(items, p, v)), 1):
        files[f"V{k}.dc.html"] = (f"변형문제 {k}쪽", make_page(f"변형문제 {k}쪽", meta, p, k, name_fields(), body))
    right = f'<b style="color: {GRAY}; font-size: {FS_NOTE}px">강사용 · 변형문제 풀이 강의</b>'
    for k, body in enumerate(lecture_pages(items, v, blueprint, p, lec), 1):
        files[f"K{k}.dc.html"] = (f"변형문제 강의 {k}쪽", make_page(f"변형문제 강의 {k}쪽", meta, p, k, right, body))
    return files, meta, p


def named(v: dict, meta: dict, p: dict) -> dict:
    """문항 자료에 출처 이름을 붙인다(쪽 조각을 만들 때 쓴다)."""
    return {**v, "source": f'{meta["exam"]} {p["no"]}번 변형'}


def student_bodies(items: list[dict], p: dict, v: dict) -> list[str]:
    """학생용 쪽에 놓는 문항 조각."""
    return [writing_body(it, p, v) if it.get("kind") == "writing" else choice_item_body(it, p, v) for it in items]


def page_groups(heights: list[float]) -> list[list[int]]:
    """쪽마다 놓이는 문항 자리(0부터). 한 쪽에 둘까지, 둘이 안 들어가면 다음 쪽으로."""
    pages: list[list[int]] = []
    for k, h in enumerate(heights):
        last = pages[-1] if pages else []
        if last and len(last) < PER_PAGE and sum(heights[i] for i in last) + h + ITEM_GAP <= g.ROOM + g.SPARE:
            last.append(k)
        else:
            pages.append([k])
    return pages


def page_items(variants_file: str) -> list[list[int]]:
    """학생용 변형문제 문서에서 쪽마다 놓이는 문항 번호(make_files와 같은 조각, 같은 쪽 나누기). 모든 문항으로 만든 문서 기준(only로 일부만 만들면 쪽이 달라진다)."""
    v, _, data = load_set(variants_file)
    p, meta = data["passages"][0], data["meta"]
    v = named(v, meta, p)
    heights = g.measure_flow(student_bodies(v["items"], p, v))
    return [[v["items"][k]["no"] for k in grp] for grp in page_groups(heights)]


def two_a_page(bodies: list[str]) -> list[str]:
    """문항을 한 쪽에 두 개씩. 아래 문항은 쪽 가운데에서 시작한다(위 문항이 길면 그 뒤). 둘이 안 들어가면 다음 쪽으로."""
    heights = g.measure_flow(bodies)
    pages = [[(bodies[k], heights[k]) for k in grp] for grp in page_groups(heights)]

    def placed(on_page: list[tuple[str, float]]) -> str:
        if len(on_page) == 1:
            return on_page[0][0]
        (first, h1), (second, h2) = on_page
        gap = min(max(ITEM_GAP, g.ROOM / PER_PAGE - h1), g.ROOM + g.SPARE - h1 - h2)
        return f'{first}<div style="padding-top: {gap:.0f}px">{second}</div>'
    return [placed(x) for x in pages]


def main(variants_file: str, root: str, only: str = "") -> None:
    """only: 쉼표로 이은 문항 번호(비우면 모두). 문서는 학생용과 강사용 하나씩. 설계표는 캔버스에만 둔다."""
    files, meta, p = make_files(variants_file, [int(x) for x in only.split(",")] if only else None)
    rows = [["Main.dc.html"]]
    set_docs = []
    for side, letter in (("학생용", "V"), ("강사용", "K")):
        names = [f for f in files if f.startswith(letter)]
        rows.append(names)
        set_docs.append({"name": f"{side}/6 변형문제", "set": 0, "files": names})
    name = f'{meta["exam"]} {p["no"]}번 변형 문제'
    write_canvas(files, rows, {"canvas_title": f"{name} (claude-tutor)", "canvas_note": f"{name}: 설계표 / 학생용 / 강사용"}, root, set_docs)


if __name__ == "__main__":
    main(*sys.argv[1:4])
