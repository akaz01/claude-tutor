"""수능·모의고사 '정답 및 해설' 꼴 해설지(흑백, 2단). 쪽 틀은 suneung_sheet.py와 같다.

사용법: python scripts/suneung/suneung_key.py <국어|수학|영어|한국사|통합사회|통합과학> <자료.json> <출력폴더> [--title "맨 위 시험 이름"]
첫 쪽: 시험 이름 줄 → '○○ 영역 정답 및 해설' → 정답표(문항 번호·정답·배점) → 2단 해설.
문항마다: 번호·정답 줄, [단원]/[유형·소재], [해설], (영어) [해석], [오답 피하기].
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import suneung_sheet as ss  # noqa: E402

KEY_PX = 11.8
INK = ss.INK
SERIF = ss.SERIF
BLOCK_GAP = 18     # 문항 해설 사이
FLOW_SLACK = 48    # 해설은 한글에서 줄이 조금 더 길어지므로 단을 이만큼 덜 채운다(격자 높이는 그대로)
KEY_HEAD_H = 104


def key_first_head(subject: str, title: str) -> str:
    _, area, sub, _ = ss.SUBJECTS[subject]
    name = f"{area} · {sub}" if sub else area
    return (f'<header style="height: {KEY_HEAD_H}px; box-sizing: border-box; display: flex; flex-direction: column">'
            f'<div style="display: grid; grid-template-columns: 60px 1fr 60px; align-items: center; height: 30px">'
            f'<span></span><span style="text-align: center; font-size: 12px; letter-spacing: 1px">{title.replace(" 문제지", "")}</span>'
            f'<span style="text-align: right">{ss.page_box(1)}</span></div>'
            f'<div style="text-align: center; font-family: {SERIF}; margin-top: 8px">'
            f'<span style="font-size: 30px; font-weight: 900; letter-spacing: 4px">{name}</span>'
            f'<span style="font-size: 24px; font-weight: 900; letter-spacing: 3px; margin-left: 14px">정답 및 해설</span></div>'
            f'<div style="margin-top: auto; border-top: 4px double {INK}"></div></header>')


def key_run_head(subject: str, no: int) -> str:
    box = ss.page_box(no)
    left, right = (box, "") if no % 2 == 0 else ("", box)
    return (f'<header style="height: {ss.RUN_H}px; box-sizing: border-box; display: grid; grid-template-columns: 1fr auto 1fr; '
            f'align-items: center; border-bottom: 2px solid {INK}">'
            f'<div style="display: flex">{left}</div><b style="font-family: {SERIF}; font-size: 19px; letter-spacing: 3px">{ss.SUBJECTS[subject][3]} 정답 및 해설</b>'
            f'<div style="display: flex; justify-content: flex-end">{right}</div></header>')


def answer_table(rows: list[tuple[str, str, str]]) -> str:
    """정답표: 문항 번호 / 정답 / 배점, 열 문항씩 한 줄."""
    # hwpx 변환 도구는 table 태그를 옮기지 못하므로 격자(grid)로 짠다. 칸마다 오른쪽·아래 선, 바깥 위·왼쪽 선은 격자에.
    cell = f"border-right: 1px solid {INK}; border-bottom: 1px solid {INK}; padding: 3px 0; text-align: center"
    gray = "background: #E6E6E6; font-weight: 700"
    out = ""
    for k in range(0, len(rows), 10):
        part = rows[k:k + 10] + [("", "", "")] * (10 - len(rows[k:k + 10]))
        out += (f'<span style="{cell}; {gray}">문항 번호</span>' + "".join(f'<span style="{cell}; {gray}">{n}</span>' for n, _, _ in part)
                + f'<span style="{cell}; {gray}">정답</span>' + "".join(f'<span style="{cell}; font-weight: 700">{a}</span>' for _, a, _ in part)
                + f'<span style="{cell}; {gray}">배점</span>' + "".join(f'<span style="{cell}">{s}</span>' for _, _, s in part))
    return (f'<div style="display: grid; grid-template-columns: 72px repeat(10, minmax(0, 1fr)); border-top: 1px solid {INK}; '
            f'border-left: 1px solid {INK}; font-size: 12.5px; margin-top: 10px">{out}</div>')


def label(t: str) -> str:
    return f'<b style="font-family: \'Noto Sans KR\', sans-serif; font-size: {KEY_PX - 0.8}px">[{t}]</b> '


def line(html: str, style: str = "") -> str:
    return f'<div style="padding: 1px 0; {style}">{html}</div>'


STYLE = (f"font-family: {SERIF}; font-size: {KEY_PX}px; line-height: 1.7; text-align: justify; word-break: keep-all")


def block(no: int, answer: str, parts: list[tuple[str, bool]]) -> list[tuple[str, bool]]:
    """한 문항 해설 → 단에 흘릴 조각들 [(html, 줄 단위로 잘라도 되는가)]. 머리(번호·정답)는 첫 조각에 붙인다."""
    top = (f'<div style="display: flex; align-items: baseline; border-bottom: 1px solid {INK}; padding-bottom: 2px; margin: 0 0 4px">'
           f'<b style="font-size: 14.5px; white-space: nowrap; min-width: 36px">{no}.</b>'   # 한글 글꼴이 넓어도 '10.'이 나뉘지 않게
           f'<b style="margin-left: auto; font-size: {KEY_PX + 0.5}px; white-space: nowrap">정답 {answer}</b></div>')
    out = []
    for k, (html, cut) in enumerate(parts):
        lead = f'<div style="height: {BLOCK_GAP}px"></div>{top}' if k == 0 else ""
        if cut:                                  # 잘라도 되는 글: 글 요소 하나(흘리기 도구가 줄에서 자른다)
            out.append((f'<div data-flow style="{STYLE}; margin: 0">{html}</div>', True) if not lead else (f'<div style="{STYLE}">{lead}</div>', False))
            if lead:
                out.append((f'<div data-flow style="{STYLE}; margin: 0">{html}</div>', True))
        else:
            out.append((f'<div style="{STYLE}">{lead}{html}</div>', False))
    return out


# ---------------------------------------------------------------- 국어·수학·한국사·통합사회·통합과학

def labelled(head: str, rows: list[str]) -> list[tuple[str, bool]]:
    """이름표와 줄들 → 줄마다 한 조각(긴 해설도 단 사이에서 나뉜다). 이름표는 첫 줄과 붙여 단 끝에 혼자 남지 않게."""
    from mathtext import mixed
    shown = [line(mixed(x), "padding-left: 10px; text-align: left") for x in rows] or [""]
    return [(head + shown[0], False), *((r, False) for r in shown[1:])]


def math_items(data: dict, subject: str = "수학") -> tuple[list[tuple[str, str, str]], list[str]]:
    from gen_math import answer_text
    from mathtext import mixed
    table = ss.mock_check().standards(subject)
    rows, blocks = [], []
    for it in data["items"]:
        ans = answer_text(it)
        rows.append((str(it["no"]), ans, ss.score_text(it.get("score", 2))))
        why = it.get("why") or []
        why = why if isinstance(why, list) else [why]
        std = [f"{c} {table[c]['text']}" for c in it.get("std", []) if c in table]       # 평가원 문항 정보처럼 성취기준을 밝힌다
        left = "text-align: left"                    # 양쪽 정렬이면 짧은 줄의 낱말 사이가 크게 벌어진다
        head = line(label("단원") + mixed(it.get("type", ""))) + "".join(line(label("성취기준") + mixed(s), left) for s in std[:1])
        head += "".join(line(mixed(s), f"padding-left: 10px; {left}") for s in std[1:])
        parts = labelled(head + line(label("해설")), it["solution"])
        if why:
            parts += labelled(line(label("오답 피하기")), why)
        blocks += block(it["no"], ans, parts)
    return rows, blocks


# ---------------------------------------------------------------- 영어

def english_items(mock_file: Path) -> tuple[list[tuple[str, str, str]], list[str]]:
    from parts import CIRCLED, esc
    mock = json.loads(mock_file.read_text(encoding="utf-8"))
    rows, blocks = [], []
    for it in mock["items"]:
        p = json.loads((mock_file.parent / it["passage"]).read_text(encoding="utf-8"))["passages"][0]
        ans = CIRCLED[int(it["answer"]) - 1]
        pts = it.get("points", it.get("score", 2))
        rows.append((str(it["no"]), ans, str(pts)))
        ex = it.get("explain", {})
        head = line(label("유형") + esc(it.get("label") or it["type"]) + " &nbsp;" + label("소재") + esc(p.get("title_ko", "")))
        body = esc(ex.get("key", ""))
        if ex.get("evidence"):
            body += f' <span style="font-family: \'Tinos\', serif; font-style: italic">“{esc(ex["evidence"])}”</span>'
        parts = [(head + line(label("해설") + body), False)]
        ko = " ".join(s["ko"] for s in p.get("sentences", []) if s.get("ko"))
        if ko:
            parts.append((label("해석") + esc(ko), True))
        wrong = ex.get("wrong") or {}
        if wrong:
            parts.append((line(label("오답 피하기")) + "".join(
                line(f"{CIRCLED[int(k) - 1]} {esc(v)}", "padding-left: 10px") for k, v in sorted(wrong.items(), key=lambda x: int(x[0]))), False))
        blocks += block(it["no"], ans, parts)
    return rows, blocks


# ---------------------------------------------------------------- 쪽

def build(subject: str, data_file: Path, title: str) -> tuple[dict[str, tuple[str, str]], dict]:
    if subject == "영어":
        rows, blocks = english_items(data_file)
        meta = json.loads(data_file.read_text(encoding="utf-8")).get("meta", {})
    else:
        data = json.loads(data_file.read_text(encoding="utf-8"))
        rows, blocks = math_items({"items": ss.mock_check().items_of(data, subject)}, subject)      # 국어는 세트를 펴서
        meta = data["meta"]
        if src := ss.sources_html(ss.photo_credits(data), ss.has_part(data, "scene")):    # 사진·인물 그림 출처는 해설지 끝에
            blocks.append((f'<div style="{STYLE}">{src}</div>', False))
    table = answer_table(rows)
    table_h = ss.measure([table])[0] + 6
    from columns import Piece, flow
    from sheet_page import FONTS
    first_h = ss.INNER_H - KEY_HEAD_H - table_h - ss.HWP_SAFE
    rest_h = ss.INNER_H - ss.RUN_H - ss.HWP_SAFE
    pieces = [Piece(h, cut) for h, cut in blocks]
    got = flow(pieces, ss.COL_W, first_h - ss.COL_PAD - FLOW_SLACK, FONTS)
    cols = [c.htmls for c in got[:2]]
    rest = [Piece(h, "data-flow" in h[:30]) for c in got[2:] for h in c.htmls]
    if rest:
        cols += [c.htmls for c in flow(rest, ss.COL_W, rest_h - ss.COL_PAD - FLOW_SLACK, FONTS)]
    if len(cols) % 2:
        cols.append([])
    files: dict[str, tuple[str, str]] = {}
    for p in range(len(cols) // 2):
        def col_html(ids: list[int]) -> str:
            return ss.column([f'<div style="flex: none">{h}</div>' for h in ids], "")
        name = "Main.dc.html" if p == 0 else f"K{p + 1}.dc.html"
        ptitle = f"해설지 {p + 1}"
        head = key_first_head(subject, title) + table if p == 0 else key_run_head(subject, p + 1)
        files[name] = (ptitle, ss.sheet_page(ptitle, head, col_html(cols[2 * p]), col_html(cols[2 * p + 1]), first_h if p == 0 else rest_h))
    print("단 수:", len(cols))
    return files, meta


def main() -> None:
    ap = argparse.ArgumentParser(description="수능·모의고사 '정답 및 해설' 꼴 해설지")
    ap.add_argument("subject", choices=list(ss.SUBJECTS))
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--title", default=ss.TITLE)
    a = ap.parse_args()
    ss.use_parts(a.subject)
    files, meta = build(a.subject, Path(a.data).resolve(), a.title)
    ss.write(a.subject, files, meta, a.out, "해설지")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
