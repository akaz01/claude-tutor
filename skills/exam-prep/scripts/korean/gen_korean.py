"""국어 지문 자료(수능형 차례): 풀기 → 구조 한 장 → 본문 → (문학만 정리 한 쪽) → 문항 → 확인 → 정답.

원자료(지문 자료 json)와 보충 자료 json을 받아, 보충 자료가 있는 지문만 만든다(본보기 examples/korean/).
사용법: python gen_korean.py <원자료.json> <보충 자료.json> <출력폴더>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import korean_parts as ko
import lines
from extra import check_extra, check_source, find
from korean_parts import (ACC_TEXT, CIRCLED, FS_CAP, FS_SEC, FS_TEXT, GRAY, INK, LINE, MAIN, MAIN_TINT, ROOM, ROW_HEAD, SEC_H, TABLE_TOP, TD, TH, esc,
                    figure, flow_line, kv_rows, sec_head, sheet, table, title_block)
from soft import answer_bg, band, card, pill
from soft import head as card_head

sheet.TEXT_FLOW = sheet.TEXT_FLOW.replace("pretty", "wrap")          # 줄을 다 채운 뒤에 꺾고, 외톨이 줄은 lines가 다듬는다
GAP = 18                    # 구역 사이
Q_GAP = 20                  # 문항 풀이 사이
CHECK_GAP = 26              # 확인 쪽의 구역 사이
REF = re.compile(r"\(\d+번 [①-⑤]\)")            # 확인표에서는 문항 번호를 뺀다
BODY_LHS = (*ko.BODY_LHS, 1.66, 1.6)
TIGHT = ("padding: 5px 8px", "padding: 3px 8px")     # 표 칸 여백을 줄인 꼴(쪽수가 줄 때만)
NOTE_GAPS = (7, 4)          # 본문 풀이 사이(좁은 것은 쪽수가 줄 때만)
BLANK = f'<span style="display: inline-block; width: 120px; border-bottom: 1px solid {INK}; height: 1.1em"></span>'


# ---------------------------------------------------------------- 보충 자료 얹기

def merged(p: dict, x: dict) -> dict:
    """원자료에 보충 자료를 얹은 새 자료: 풀이 줄 보태기, 짧은 장면의 ○× 빼기, 사건의 까닭을 카드로."""
    causes = {}
    if x.get("causes"):
        rows = next(t["rows"] for t in p["depth"] if t["title"] == "사건의 까닭")
        scenes = x["causes"] if isinstance(x["causes"], list) else [r[0] for r in rows]
        for scene, (who, act, why, after) in zip(scenes, rows, strict=True):
            head = "" if who == scene else f"{who}: "
            causes[scene] = [*causes.get(scene, []), f"{head}{act} ← {why} → {after}"]

    def one(para: dict) -> dict:
        more = x.get("notes", {}).get(para.get("name", ""), {})
        notes = [{**n, "lines": [*n["lines"], *more.get(str(n["n"]), [])]} for n in para["notes"]]
        signs = {} if para.get("name") not in x.get("skip_signs", []) else {"right": "", "trap": []}
        return {**para, "notes": notes, "causes": causes.get(para.get("name"), []), **signs}
    return {**p, "paragraphs": [one(para) for para in p["paragraphs"]], "items_title": True}


# ---------------------------------------------------------------- 구조 한 장

def points(x: dict) -> str:
    cells = "".join(f'<div style="background: {MAIN_TINT}; border-radius: 6px; padding: 8px 10px; text-align: center; line-height: 1.5">'
                    f'<b style="display: block; color: {MAIN}">{esc(t)}</b><span style="color: {GRAY}; font-size: {FS_CAP}px">{esc(n)}</span></div>' for t, n in x["points"])
    return (f'{sec_head("출제 포인트")}<div style="display: grid; grid-template-columns: repeat({len(x["points"])}, 1fr); gap: 12px; '
            f'font-size: {FS_TEXT}px">{cells}</div>')


def structure_blocks(p: dict, x: dict) -> list[str]:
    o = p["overview"]
    facts = [(k, v, k in ("주제", "주장")) for k, v in o["facts"] if k in x["facts"]]
    parts = [f'{title_block(p)}{kv_rows(facts)}', f'{sec_head(o.get("flow_title", "글의 흐름"))}{flow_line(o["flow"], p.get("unit", "문단"))}']
    if x.get("relation"):
        pairs = o["pair"] if isinstance(o["pair"], list) else [o["pair"]]
        parts.append(figure(next(t for t in pairs if t.get("kind") == "relation")))
    parts += [figure(find(p, title)) for title in x.get("uses", [])]
    parts += [figure(t) for t in x.get("tables", [])]
    parts.append(points(x))
    return [f'<section style="padding-bottom: {GAP}px">{h}</section>' for h in parts]


# ---------------------------------------------------------------- 문항 풀이

def underlined(text: str, wrong: str | list[str]) -> str:
    """선지 원문에서 틀린 말(여럿이면 앞에서부터)에 밑줄. 빠진 조건처럼 그을 말이 없으면 빈 글."""
    out = ""
    for w in [wrong] if isinstance(wrong, str) else wrong:
        if not w:
            continue
        if w not in text:
            raise ValueError(f"선지에 없는 말: {w}")
        a, text = text.split(w, 1)
        out += f'{esc(a)}<b style="border-bottom: 2px solid {ACC_TEXT}">{esc(w)}</b>'
    return out + esc(text)


def question_block(p: dict, q: dict, x: dict) -> str:
    wrong = x["wrong"].get(str(q["no"]), {})
    missing = [k + 1 for k, c in enumerate(q["choices"]) if not c["ok"] and str(k + 1) not in wrong]
    if missing:
        raise ValueError(f'{q["no"]}번: 틀린 말을 적지 않은 선지 {missing}')
    bands = ko.boxed(band("발문", f'<b>{esc(q["ask"])}</b>', "main") + band("푸는 길", esc(q["path"]), "neutral", first=False), ko.ask_boxes(q))
    top = card(card_head(f'{q["no"]}번', esc(q["kind"]), pill(f'정답 {CIRCLED[q["answer"] - 1]}', True), f'{q["score"]}점'), bands)
    aids = [q["aid"]] if q["no"] in x["keep_aid"] else []
    aids += [find(p, t) for t in x.get("aid_from", {}).get(str(q["no"]), [])]
    aid_html = "".join(f'<div style="padding-top: 8px">{table(a["cols"], a["head"], a["rows"])}</div>' for a in aids)
    rows = "".join(f'<div style="{TH}; text-align: center">{h}</div>' for h in ("번호", "선지", "근거와 풀이"))
    for k, c in enumerate(q["choices"]):
        bg = answer_bg(k + 1 == q["answer"])
        mark = f'<span style="font-size: {FS_SEC}px; font-weight: 900; color: {GRAY if c["ok"] else ACC_TEXT}; line-height: 1">{"○" if c["ok"] else "×"}</span>'
        trap = f'<b style="color: {ACC_TEXT}">{esc(c["trap"])}</b> · ' if c.get("trap") else ""
        rows += (f'<div style="{ROW_HEAD}; flex-direction: row; gap: 6px">{CIRCLED[k]}{mark}</div>'
                 f'<div style="{TD}{bg}; text-align: left; word-break: keep-all"><span>{underlined(c.get("view", c["text"]), wrong.get(str(k + 1), ""))}</span></div>'
                 f'<div style="{TD}{bg}; text-align: left; word-break: keep-all"><span>{trap}{esc(c["why"])} <span style="color: {GRAY}; font-size: {FS_CAP}px; white-space: nowrap">[{esc(c["where"])}]</span></span></div>')
    return (f'<section style="padding-bottom: {Q_GAP}px">{top}{aid_html}<div style="margin-top: 8px; display: grid; grid-template-columns: 60px 1.45fr 1fr; '
            f'font-size: {FS_TEXT}px; line-height: 1.5; {TABLE_TOP}">{rows}</div></section>')


# ---------------------------------------------------------------- 정리, 확인, 정답

def tidy_blocks(p: dict, x: dict) -> list[str]:
    out = []
    for title in x["tidy"]:
        t = find(p, title)
        keep = x.get("tidy_rows", {}).get(title)
        out.append({**t, "rows": [t["rows"][k] for k in keep]} if keep else t)
    return [f'<section style="padding-bottom: {GAP}px">{figure(t)}</section>' for t in out]


def grid(t: dict, blank: set[tuple[int, int]], show: bool) -> str:
    """핵심 표를 다시 쓰기(show: 답을 채운 꼴)."""
    heads = "".join(f'<div style="{TH}; text-align: center">{esc(h)}</div>' for h in t["head"])
    cells = ""
    for r, row in enumerate(t["rows"]):
        for c, v in enumerate(row):
            hidden, v = (r, c) in blank, REF.sub("", v)
            body = f'<b style="color: {ACC_TEXT}">{esc(v)}</b>' if hidden and show else (BLANK if hidden else esc(v))
            cells += (f'<div style="{ROW_HEAD if c == 0 else TD}; align-items: center; text-align: center; word-break: keep-all; min-height: {26 if show else 38}px"><span>{body}</span></div>')
    return (f'<div style="display: grid; grid-template-columns: 96px {t["cols"]}; font-size: {FS_TEXT}px; line-height: 1.5; {TABLE_TOP}">{heads}{cells}</div>')


def check_blocks(p: dict, x: dict) -> list[str]:
    """확인 쪽: 핵심 표 빈칸, ○×(표에 없는 내용만)."""
    t = check_source(p, x)
    blank = {tuple(b) for b in x["blank"]}
    rows = "".join(f'<div style="display: grid; grid-template-columns: 30px 1fr 60px; padding: 8px 0 22px; border-bottom: 1px solid {LINE}"><b style="color: {MAIN}">{k:02d}</b>'
                   f'<span>{esc(q)}</span><span style="text-align: right; color: {GRAY}">(&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</span></div>' for k, (q, _) in enumerate(x["ox"], 1))
    return [f'<section style="padding-bottom: {CHECK_GAP}px">{sec_head(t["title"], "빈칸 채우기")}{grid(t, blank, False)}</section>',
            f'<section style="padding-bottom: {CHECK_GAP}px">{sec_head("○× 판단", "틀린 말에 밑줄 긋고 고치기")}<div style="font-size: {FS_TEXT}px; line-height: 1.7">{rows}</div></section>']


def key_blocks(p: dict, x: dict) -> list[str]:
    t = check_source(p, x)
    rows = "".join(f'<div style="display: grid; grid-template-columns: 30px 1fr; padding: 5px 0; border-bottom: 1px solid {LINE}"><b style="color: {MAIN}">{k:02d}</b>'
                   f'<span><b style="color: {ACC_TEXT}">{esc(a)}</b></span></div>' for k, (_, a) in enumerate(x["ox"], 1))
    return [f'<section style="padding-bottom: {CHECK_GAP}px">{sec_head(t["title"] + " 정답")}{grid(t, {tuple(b) for b in x["blank"]}, True)}</section>',
            f'<section style="padding-bottom: {CHECK_GAP}px">{sec_head("○× 판단 정답")}<div style="font-size: {FS_TEXT}px; line-height: 1.6">{rows}</div></section>']


# ---------------------------------------------------------------- 쪽 조립

def tidy_lines(blocks: list[str]) -> list[str]:
    """쪽 너비 조각의 외톨이 줄을 없앤다."""
    return lines.fit(blocks, sheet.CONTENT_W, sheet.FONTS, sheet.TEXT_FLOW)


def pack(blocks: list[str], head: str = "", tail: int = 0) -> list[str]:
    """조각을 쪽에 채운다(조각은 쪽에서 갈라지지 않는다). tail: 쪽 끝 조각의 보이지 않는 아래 여백."""
    blocks = tidy_lines(blocks)
    room = ROOM - (SEC_H if head else 0)
    pages: list[list[str]] = [[]]
    used = 0.0
    for b, h in zip(blocks, sheet.measure_flow(blocks)):
        if h - tail > room:
            raise ValueError(f"한 쪽보다 큰 조각: {h:.0f}px")
        if pages[-1] and used + h - tail > room:
            pages, used = [*pages, []], 0.0
        pages[-1] = [*pages[-1], b]
        used += h
    def trimmed(blocks_: list[str]) -> str:
        mark = f"padding-bottom: {tail}px"
        last = "padding-bottom: 0".join(blocks_[-1].rsplit(mark, 1)) if tail else blocks_[-1]          # 마지막 구역의 아래 여백만 뺀다
        return head + "".join(blocks_[:-1]) + last
    return [trimmed(x) for x in pages]


def fewest(plans: list[tuple[list[str], str, int]]) -> list[str]:
    """쪽수가 가장 적은 꼴(같으면 앞의 것). 한 쪽을 넘는 꼴은 건너뛰고, 모두 넘칠 때만 멈춘다."""
    done, errors = [], []
    for args in plans:
        try:
            done.append(pack(*args))
        except ValueError as e:
            errors.append(e)
    if not done:
        raise errors[-1]
    return min(done, key=len)


def body_pages(p: dict) -> list[str]:
    """본문 분석: 쪽수가 가장 적은 줄 간격 가운데 가장 넓은 것."""
    heads = sec_head("본문 분석", p["legend"])
    plans = [(lh, gap) for gap in NOTE_GAPS for lh in BODY_LHS]
    return fewest([([b.replace("gap: 7px", f"gap: {gap}px") for b, _ in ko.body_blocks(p, lh)], heads, ko.CARD_GAP) for lh, gap in plans])


def build(data: dict, extra: dict) -> tuple[dict[str, tuple[str, str]], list[list[str]]]:
    meta = data["meta"]
    files: dict[str, tuple[str, str]] = {}
    rows = []
    if unknown := set(extra) - {p["id"] for p in data["passages"]}:
        raise ValueError(f"원자료에 없는 지문의 보충 자료: {sorted(unknown)}")
    for raw in [p for p in data["passages"] if p["id"] in extra]:
        x = extra[raw["id"]]
        if bad := check_extra(raw, x):
            raise ValueError(f'{raw["id"]} 보충 자료: ' + " / ".join(bad))
        qs = [{**q, "source": f'{meta["exam"]}{raw.get("part", "")} {q["no"]}번', "boxes": raw.get("boxes", [])} for q in raw["questions"]]
        p = merged({**raw, "questions": qs}, x)
        sheet.STAGES = x["stages"]
        pages = [("풀기", h) for h in ko.solve_pages(p)]
        pages += [(x["stages"][1], h) for h in pack(structure_blocks(p, x), tail=GAP)]
        pages += [("본문", h) for h in body_pages(p)]
        if x.get("tidy"):
            tables = tidy_blocks(p, x)
            pages += [("정리", h) for h in fewest([(b, "", GAP) for b in (tables, [h.replace(*TIGHT) for h in tables])])]
        blocks = [question_block(p, q, x) for q in sorted(qs, key=lambda q: q["no"])]
        pages += [("문항", h) for h in fewest([(b, "", Q_GAP) for b in (blocks, [h.replace(*TIGHT) for h in blocks])])]
        pages += [("확인", h) for blocks_ in (check_blocks(p, x), key_blocks(p, x)) for h in pack(blocks_, tail=CHECK_GAP)]
        dated = {**p, "right_html": f'<div style="margin-left: auto">{ko.date_name(110)}</div>'}
        names = []
        for no, (stage, body) in enumerate(pages, 1):
            file = "Main.dc.html" if not rows and no == 1 else f'{p["id"]}_{no}.dc.html'
            title = f'{p["no"]}번 {stage}'
            files[file] = (title, sheet.make_page(title, meta, dated if stage == "풀기" else p, {stage}, no, body))
            names.append(file)
        rows.append(names)
    return files, rows


if __name__ == "__main__":
    src, plus = (json.loads(Path(f).read_text(encoding="utf-8")) for f in sys.argv[1:3])
    out_files, out_rows = build(src, plus)
    sheet.write_canvas(out_files, out_rows, src["meta"], sys.argv[3])
