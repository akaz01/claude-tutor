"""수학 수업 자료 — 한 유형을 문제지와 해설지로 (claude-tutor 고유 디자인).

문제지: 실전 개념과 대표 문항(아래는 빈 풀이 자리) → 유제(한 단에 한 문항, 단 전체가 풀이 자리) → 서술형
해설지: 빠른 정답 → 대표 문항(발상 → 풀이 → 그림 → 다른 풀이 → 함정) → 유제 → 서술형 답안, 모두 두 단 작은 글자
사용법: python gen_math.py data/<문항>.json <캔버스 루트>
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

os.environ["TUTOR_SUBJECT"] = "수학"
sys.path[:0] = [str(Path(__file__).resolve().parent.parent / d) for d in ("common", "english", "korean", "math")]
import gen_english as sheet  # noqa: E402
from parts import ACC_TEXT, CIRCLED, FS_CAP, FS_EN, FS_TEXT, FS_TITLE, GRAY, INK, LINE, MAIN, MAIN_TINT, TABLE_TOP, date_name, sec_head  # noqa: E402
from graphs import graph  # noqa: E402
from columns import Piece, flow  # noqa: E402
from mathtext import mixed  # noqa: E402
from variants import source_tag  # noqa: E402

SERIF = "'Noto Serif KR', 'Batang', serif"
NAME_W = 84                                    # 이름 칸 너비
ROOM = sheet.ROOM
HANG = 20                                      # 문항 번호를 내어 쓰는 너비
COL_GAP = 32
COL_TOP = 14                                   # 두 단 위 여백
TWO = "minmax(0, 1fr) minmax(0, 1fr)"          # 식이 길어도 두 단의 너비가 같게


# ---------------------------------------------------------------- 조각

def stem_html(stem: list[dict], no: str, source: str) -> str:
    """발문: 글 줄과 따로 놓인 식. 출처는 발문 바로 위."""
    out = ""
    for k, line in enumerate(stem):
        number = f'<b style="font-size: {FS_EN}px">{no}.</b> ' if k == 0 else ""
        if "eq" in line:
            out += f'<div style="padding: 8px 0 8px 22px">{mixed(line["eq"])}</div>'
        else:
            hang = f"; text-indent: -{HANG}px" if k == 0 else ""
            out += f'<p style="margin: 0{hang}">{number}{mixed(line["t"])}</p>'
    return f'{source_tag(source)}<div style="padding-left: {HANG}px">{out}</div>'


def choices_html(choices: list[str]) -> str:
    if not choices:
        return ""
    return (f'<div style="display: grid; grid-template-columns: repeat(5, 1fr); padding: 10px 0 0 {HANG}px">'
            + "".join(f'<span style="white-space: nowrap">{CIRCLED[k]} {mixed(c)}</span>' for k, c in enumerate(choices)) + "</div>")


def problem(it: dict, source: str) -> str:
    fig = f'<div style="padding-top: 14px">{graph(it["figure"])}</div>' if it.get("figure") else ""
    return (f'<div style="font-family: {SERIF}; font-size: {FS_TEXT}px; line-height: 1.95; text-align: justify; word-break: break-all">'
            f'{stem_html(it["stem"], str(it["no"]), source)}{fig}{choices_html(it["choices"])}</div>')


def two_columns(left: str, right: str) -> str:
    col = f"height: {ROOM - COL_TOP}px; display: flex; flex-direction: column"
    return (f'<div style="display: grid; grid-template-columns: {TWO}; column-gap: {COL_GAP}px; position: relative">'
            f'<span style="position: absolute; left: 50%; top: 0; bottom: 0; border-left: 1px solid {INK}"></span>'
            f'<div style="{col}">{left}</div><div style="{col}">{right}</div></div>')


def answer_text(it: dict) -> str:
    """정답: 선택형은 원 번호(자료에는 1~5 또는 ①~⑤), 단답형은 수나 식."""
    answer, marks = it["answer"], CIRCLED[:len(it["choices"])]
    if it["choices"]:
        mark = CIRCLED[answer - 1] if isinstance(answer, int) and 1 <= answer <= len(marks) else answer
        if mark not in list(marks):
            raise ValueError(f'{it["no"]}번: 선지 {len(marks)}개에 없는 정답 {answer}')
        return mark
    text = str(answer).strip("$")
    return text if text.isdigit() else mixed(f"${text}$")


TOP_GAP = '<div style="height: 12px"></div>'          # 머리와 문항 사이
NO_STEPS = '<span></span>'                       # 머리 오른쪽을 비운다(길잡이 단추 없음)


# ---------------------------------------------------------------- 문제지

def concept_lines(it: dict) -> str:
    """실전 개념: 이름 — 내용. 문항에 바로 대입한 값은 싣지 않는다(해설에)."""
    rows = "".join(f'<b style="color: {MAIN}">{mixed(n)}</b><span style="text-align: left">{mixed(v)}</span>' for n, v, _ in it["concepts"])
    return (f'<div style="display: grid; grid-template-columns: {NAME_W}px 1fr; row-gap: 5px; font-size: {FS_TEXT}px; line-height: 1.7; '
            f'background: {MAIN_TINT}; border-radius: 6px; padding: 10px 16px">{rows}</div>')


def lead_item(it: dict) -> str:
    """대표 문항: 그림은 발문 오른쪽, 선택지는 맨 아래."""
    stem = stem_html(it["stem"], str(it["no"]), it["source"])
    if it.get("figure"):
        stem = (f'<div style="display: grid; grid-template-columns: 1fr {it["figure"]["view"][4]}px; column-gap: 24px; align-items: center">'
                f'<div>{stem}</div>{graph(it["figure"])}</div>')
    return (f'<div style="font-family: {SERIF}; font-size: {FS_TEXT}px; line-height: 1.95; text-align: justify; word-break: normal">'
            f'{stem}{choices_html(it["choices"])}</div>')


def lead_page(it: dict) -> str:
    return (f'<div style="font-size: {FS_TITLE}px; font-weight: 900; line-height: 1.3; padding-bottom: 10px">{mixed(it["title"])}</div>'
            f'{concept_lines(it)}<div style="height: 22px"></div>{lead_item(it)}')


def practice_pages(it: dict) -> list[str]:
    """두 단에 한 문항씩, 문항 아래는 모두 빈 풀이 자리."""
    vs = [problem(v, it["source"] + " 변형") for v in it["variants"]]
    return [TOP_GAP + two_columns(vs[i], "".join(vs[i + 1:i + 2])) for i in range(0, len(vs), 2)]


def writing_page(it: dict) -> str:
    w = it["writing"]
    subs = "".join(f'<div style="line-height: 1.8; padding: 4px 0">{mixed(s)}</div><div style="flex: 1"></div>' for s in w["subs"])
    ask = f'<div style="line-height: 1.8; padding-bottom: 8px">{mixed(w["ask"])}</div>' if w.get("ask") else ""
    return (f'<div style="flex: 1; display: flex; flex-direction: column; font-family: {SERIF}; font-size: {FS_TEXT}px">'
            f'{sec_head("서술형", str(w["score"]) + "점")}{ask}{subs}</div>')


# ---------------------------------------------------------------- 해설지

KEY_PX, KEY_LH = 12, 1.7                       # 해설 글자 크기와 줄 간격
KEY_GAP = 28                                   # 해설 두 단 사이
KEY_W = (sheet.CONTENT_W - KEY_GAP) / 2
QUICK_H = 96                                   # 빠른 정답이 차지하는 높이
FIG_W = 300                                    # 해설 오른쪽 그림 너비


def shrunk(svg: str, width: int) -> str:
    """그림을 너비에 맞춰 줄인다(비율 유지)."""
    m = re.match(r'<svg width="(\d+)" height="(\d+)"', svg)
    w, h = int(m[1]), int(m[2])
    return svg.replace(m[0], f'<svg width="{width}" height="{h * width / w:.0f}"', 1) if w > width else svg


def key_head(tag: str, answer: str) -> str:
    """해설 문항 머리: 번호와 정답."""
    return (f'<div style="display: flex; align-items: baseline; gap: 8px; border-bottom: 1.5px solid {MAIN}; padding-bottom: 3px; margin-bottom: 6px">'
            f'<b style="font-size: {FS_EN}px; color: {MAIN}">{tag}</b><b style="margin-left: auto; color: {ACC_TEXT}">{answer}</b></div>')


def label(text: str) -> str:
    return f'<b style="color: {ACC_TEXT}; font-size: {FS_CAP}px; padding-right: 6px">{text}</b>'


def line(body: str, style: str = "") -> str:
    return f'<div style="padding: 2px 0; {style}">{body}</div>'


def lead_pieces(it: dict) -> list[str]:
    """대표 문항 해설을 줄바꿈해도 되는 조각들로."""
    out = [key_head(f'{it["no"]}', f"정답 {answer_text(it)}")]
    for k, s in enumerate(it["signal"]):
        out.append(line(f'{label("발상")}<b>{mixed(s["see"])}</b> → {mixed(s["do"])}<div style="color: {GRAY}">{mixed(s["why"])}</div>'))
    for k, (name, lines, _) in enumerate(it["steps"], 1):
        out.append(f'<div style="padding: 4px 0 2px"><b style="color: {MAIN}">{k}. {mixed(name)}</b>' + "".join(line(mixed(x)) for x in lines) + "</div>")
    out.append(f'<div style="padding: 8px 0">{shrunk(graph(it["annot"]), FIG_W)}</div>')
    out += [line(label(mixed(k)) + mixed(v)) for k, v in it["other"]]
    out.append(line(label("검산") + mixed(it["check"])))
    traps = ""
    for _, where, got, choice, _ in it["mistakes"]:
        mark = f" ({choice})" if choice != "–" else ""
        traps += f'<div style="padding: 1px 0">{mixed(where)} <span style="color: {GRAY}">→ {mixed(got)}{mark}</span></div>'
    out.append(f'<div style="display: grid; grid-template-columns: 30px 1fr; padding: 4px 0">{label("함정")}<div>{traps}</div></div>')
    return [*out, '<div style="height: 16px"></div>']


def variant_piece(v: dict) -> str:
    why = v.get("why") or []
    wrong = "".join(line(mixed(x), f"color: {GRAY}") for x in (why if isinstance(why, list) else [why]))
    same = line(f'{label("원본과")}{mixed(v["same"])} / {mixed(v["diff"])} 다름') if v.get("same") else ""
    return (f'<div style="padding-bottom: 16px">{key_head(str(v["no"]), "정답 " + answer_text(v))}'
            f'{"".join(line(mixed(x)) for x in v["solution"])}{same}{wrong}</div>')


def writing_pieces(it: dict) -> list[str]:
    w = it["writing"]
    answers = w["answers"] if isinstance(w["answers"], list) else [w["answers"]]
    score = [f'<div style="display: grid; grid-template-columns: 1fr 34px; padding: 2px 0; border-bottom: 1px solid {LINE}"><span>{mixed(a)} {mixed(b)}</span>'
             f'<span style="text-align: right; color: {ACC_TEXT}; font-weight: 700">{mixed(c)}</span></div>' for a, b, c in w["scoring"]]
    head = key_head("서술형", f'{w["score"]}점') + line(mixed(answers[0]))
    body = head + "".join(line(mixed(x)) for x in answers[1:]) + f'<div style="padding-top: 8px">{label("채점")}{"".join(score)}</div>'
    return [body]                                  # 답안과 채점은 한 덩이(단이 갈리지 않게)


def quick(it: dict) -> str:
    """빠른 정답."""
    cells = [(str(it["no"]), answer_text(it)), *[(str(v["no"]), answer_text(v)) for v in it["variants"]]]
    head = "".join(f'<b style="background: {MAIN_TINT}; color: {MAIN}; padding: 3px 0">{n}</b>' for n, _ in cells)
    body = "".join(f'<span style="padding: 3px 0; font-weight: 700">{a}</span>' for _, a in cells)
    return (f'<div style="height: {QUICK_H}px">{sec_head("빠른 정답")}<div style="display: grid; grid-template-columns: repeat({len(cells)}, 1fr); text-align: center; '
            f'font-size: {KEY_PX}px; {TABLE_TOP}; border-bottom: 1px solid {LINE}">{head}{body}</div></div>')


def key_pages(it: dict) -> list[str]:
    """해설지: 왼쪽 단부터 아래까지 채우고 다음 단으로."""
    style = f"font-size: {KEY_PX}px; line-height: {KEY_LH}; text-align: left; word-break: normal"
    pieces = [Piece(f'<div style="{style}">{x}</div>', False) for x in [*lead_pieces(it), *[variant_piece(v) for v in it["variants"]], *writing_pieces(it)]]
    first = [c.htmls for c in flow(pieces, KEY_W, ROOM - QUICK_H - 8, sheet.FONTS)][:2]           # 첫 쪽은 빠른 정답만큼 낮다
    rest = pieces[sum(len(c) for c in first):]
    cols = [*first, *([c.htmls for c in flow(rest, KEY_W, ROOM - 24, sheet.FONTS)] if rest else [])]
    cols = cols if len(cols) % 2 == 0 else [*cols, []]
    pages = []
    for k in range(0, len(cols), 2):
        a, b = ("".join(c) for c in cols[k:k + 2])
        grid = (f'<div style="display: grid; grid-template-columns: {TWO}; column-gap: {KEY_GAP}px; position: relative"><span style="position: absolute; left: 50%; '
                f'top: 0; bottom: 0; border-left: 1px solid {LINE}"></span><div>{a}</div><div>{b}</div></div>')
        pages.append((quick(it) if k == 0 else TOP_GAP) + grid)
    return pages


# ---------------------------------------------------------------- 조립

def build(data: dict) -> tuple[dict[str, tuple[str, str]], list[list[str]]]:
    meta = data["meta"]
    files: dict[str, tuple[str, str]] = {}
    rows = []
    for k, it in enumerate(data["items"]):
        pages = [("대표 문항", lead_page(it)), *[("유제", x) for x in practice_pages(it)], ("서술형", writing_page(it)),
                 *[("해설", x) for x in key_pages(it)]]
        first_key = next(i for i, (s, _) in enumerate(pages) if s == "해설")          # 문제지와 해설지는 저마다 1쪽부터
        dated = {**it, "right_html": f'<div style="margin-left: auto">{date_name(110)}</div>'}
        plain = {**it, "right_html": NO_STEPS}
        names = []
        for no, (stage, body) in enumerate(pages, 1):
            name = "Main.dc.html" if k == 0 and no == 1 else f'{it["id"]}_{no}.dc.html'
            title = f'{it["no"]}번 {stage}'
            files[name] = (title, sheet.make_page(title, meta, dated if stage != "해설" else plain, {stage}, no if no <= first_key else no - first_key, body))
            names.append(name)
        rows.append(names)
    return files, rows


if __name__ == "__main__":
    src = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out_files, out_rows = build(src)
    sheet.write_canvas(out_files, out_rows, src["meta"], sys.argv[2])
