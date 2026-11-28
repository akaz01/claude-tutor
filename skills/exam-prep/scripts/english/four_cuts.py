"""한 장 요약 '네 컷으로 끝내기'(사용자 2026-11-26 승인, 강사용과 학생용 모두 1 수업자료의 마지막 쪽).

한 문장 → 네 컷(그림, 학생이 물을 말, 답, 영어 열쇠말) → 글의 흐름 줄(신호어, 번호, 영어 열쇠말과 한글 뜻, 주제문·전환·예시 표시).
접어서 말하기 칸은 두지 않는다(사용자 "이거는 굳이 없어도 됨"). 흐름 줄의 영어 아래에는 한글 뜻을 단다(사용자 "한글 번역도 넣어줘야 이해할듯").
그림은 한글 파일에서 사진으로 들어가므로 글자는 그림 밖(위·아래)에 둔다.
수업 준비 자료 workbook_<번호>.json의 four_cuts:
  {"title_ko", "title_en", "one": 한 문장(_말_은 밑줄),
   "cuts": [{"range": "1~3번", "say": 학생이 물을 말, "line": 답, "en": 영어 열쇠말, "pic": [[그림 조각 이름, {값}]…]}] 넷,
   "stops": [[문장 번호, 영어 열쇠말, 한글 뜻, 신호어, 표시("" | 주제문 | 전환 | 예시)]…] 문장마다,
   "remember": [[꼭 외울 표현, 뜻]…] 넷, "key": 핵심 문장 번호(없으면 주제문, 그다음 전환으로 표시한 문장)}
맨 아래: 핵심 문장(영어 원문과 해석) | 꼭 외울 표현 넷(사용자 2026-11-26 "핵심 문장 + 외울 표현").
"""
from __future__ import annotations

import re

import gen_english as g
from variants import sentence
from parts import ACC, ACC_TEXT, ACC_TINT, FS_EN, FS_NOTE, FS_TEXT, FS_TITLE, GRAY, INK, MAIN, MAIN_SOFT, PANEL, esc

PIC_W, PIC_H = 340, 170
SHOWN_H = 150                                    # 그림 아래 땅 띠를 조금 잘라 보인다(한 쪽에 핵심 문장까지 들어가게)
FLAGS = {"", "주제문", "전환", "예시"}
COLORS = {"main": MAIN, "acc": ACC, "gray": GRAY, "white": "#FFFFFF"}
UNDER = re.compile(r"_(.+?)_")


# ---------------------------------------------------------------- 그림 조각(시안에서 옮김)

def _c(name: str) -> str:
    return COLORS.get(name, name)


def ground(y: float = 132) -> str:
    return f'<rect x="0" y="{y}" width="{PIC_W}" height="{PIC_H - y}" fill="{MAIN_SOFT}" opacity=".55"/><path d="M0 {y} H{PIC_W}" stroke="{MAIN}" stroke-width="2"/>'


def sun(x: float, y: float) -> str:
    rays = "".join(f'<path d="M0 -24 V-32" transform="rotate({k * 45})" stroke="{ACC}" stroke-width="3.5" stroke-linecap="round"/>' for k in range(8))
    return f'<g transform="translate({x},{y})"><circle r="17" fill="{ACC}"/>{rays}</g>'


def drops(x: float, y: float) -> str:
    return "".join(f'<path d="M{x + k * 24} {y + (k % 2) * 12} l-5 13" stroke="{MAIN}" stroke-width="3.5" stroke-linecap="round"/>' for k in range(4))


def radish(x: float, y: float, s: float = 1.0, armor: bool = False) -> str:
    leaf = "".join(f'<path d="M0 -34 C{dx} -52 {dx * 1.7} -72 {dx * 1.2} -92 C{dx * .3} -80 0 -60 0 -34 Z" fill="{MAIN}" stroke="#fff" stroke-width="2"/>' for dx in (-30, 30, -8, 10))
    spikes = "".join(f'<path d="M{dx} {dy} l{6 if dx < 0 else -6} 10 l{-13 if dx < 0 else 13} -7 Z" fill="{ACC}"/>'
                     for dx, dy in ((-44, -84), (-40, -66), (-24, -96), (44, -84), (40, -66), (26, -96), (0, -100))) if armor else ""
    face = (f'<g transform="translate(0,-2)"><path d="M0 -16 L16 -10 V4 C16 16 7 22 0 26 C-7 22 -16 16 -16 4 V-10 Z" fill="{ACC}" stroke="#fff" stroke-width="2.5"/>'
            f'<path d="M-7 4 L-2 10 L8 -3" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/></g>') if armor else (
            f'<circle cx="-8" cy="-6" r="2.6" fill="{INK}"/><circle cx="8" cy="-6" r="2.6" fill="{INK}"/><path d="M-6 5 Q0 10 6 5" fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round"/>')
    return (f'<g transform="translate({x},{y}) scale({s})">{leaf}{spikes}'
            f'<path d="M-30 -30 C-40 0 -22 36 0 58 C22 36 40 0 30 -30 C14 -42 -14 -42 -30 -30 Z" fill="#fff" stroke="{MAIN}" stroke-width="3"/>{face}</g>')


def worm(x: float, y: float, s: float = 1.0, flip: bool = False, sad: bool = False) -> str:
    body = "".join(f'<circle cx="{i * 13}" cy="{(i % 2) * -4}" r="10" fill="{ACC if i % 2 else "#EE9470"}" stroke="#fff" stroke-width="1.5"/>' for i in range(4))
    mouth = f'<path d="M44 {4 if sad else 0} Q48 {0 if sad else 5} 52 {4 if sad else 0}" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>'
    head = f'<circle cx="48" cy="-4" r="13" fill="{ACC}" stroke="#fff" stroke-width="1.5"/><circle cx="44" cy="-8" r="2.2" fill="{INK}"/><circle cx="53" cy="-8" r="2.2" fill="{INK}"/>{mouth}'
    return f'<g transform="translate({x},{y}) scale({-s if flip else s},{s})">{body}{head}</g>'


def person(x: float, y: float, s: float = 1.0, color: str = "main") -> str:
    c = _c(color)
    return f'<g transform="translate({x},{y}) scale({s})"><circle cx="0" cy="-34" r="14" fill="{c}"/><path d="M-22 14 C-22 -12 22 -12 22 14 Z" fill="{c}"/></g>'


def book(x: float, y: float, s: float = 1.0, color: str = "main") -> str:
    return (f'<g transform="translate({x},{y}) scale({s})"><path d="M0 0 C-10 -8 -24 -8 -32 -4 V22 C-24 18 -10 18 0 26 C10 18 24 18 32 22 V-4 C24 -8 10 -8 0 0 Z" '
            f'fill="{_c(color)}" stroke="#fff" stroke-width="2.5"/><path d="M0 0 V26" stroke="#fff" stroke-width="2.5"/></g>')


def arrow(x1: float, y1: float, x2: float, y2: float) -> str:
    return (f'<path d="M{x1} {y1} L{x2 - 8} {y2}" stroke="{ACC}" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M{x2 - 14} {y2 - 11} L{x2 + 2} {y2} L{x2 - 14} {y2 + 11} Z" fill="{ACC}"/>')


def star(x: float, y: float) -> str:
    return (f'<circle cx="{x}" cy="{y}" r="17" fill="{ACC}"/><path d="M{x} {y - 9} L{x + 3} {y - 2} L{x + 10} {y - 2} L{x + 4.5} {y + 3} L{x + 6.5} {y + 10} '
            f'L{x} {y + 6} L{x - 6.5} {y + 10} L{x - 4.5} {y + 3} L{x - 10} {y - 2} L{x - 3} {y - 2} Z" fill="#fff"/>')


def dots(d: str, color: str = "acc") -> str:
    return f'<path d="{d}" fill="none" stroke="{_c(color)}" stroke-width="4" stroke-dasharray="1 8" stroke-linecap="round"/>'


def waves(x: float, y: float) -> str:
    return "".join(f'<path d="M{x + k * 12} {y - 22 - k * 5} Q{x + 14 + k * 12} {y} {x + k * 12} {y + 22 + k * 5}" fill="none" stroke="{MAIN}" stroke-width="4" stroke-linecap="round"/>' for k in (0, 1))


def iceberg() -> str:
    """물 위 작은 봉우리, 물 아래 큰 덩어리 속 사람들(차이 밑에 숨은 규범)."""
    return (f'<rect x="0" y="70" width="{PIC_W}" height="100" fill="{MAIN_SOFT}" opacity=".6"/><path d="M0 70 H{PIC_W}" stroke="{MAIN}" stroke-width="2.5"/>'
            f'<path d="M134 70 L156 30 L176 46 L190 22 L214 70 Z" fill="#fff" stroke="{MAIN}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M100 70 H242 L258 108 L214 156 L150 160 L96 118 Z" fill="{MAIN}" stroke="#fff" stroke-width="3" stroke-linejoin="round"/>'
            + "".join(person(x, 124, .56, "white") for x in (138, 174, 210)))


def ban(x: float, y: float, r: float = 56) -> str:
    k = r * 0.7
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{MAIN}" stroke-width="8"/>'
            f'<path d="M{x - k} {y + k} L{x + k} {y - k}" stroke="{MAIN}" stroke-width="8" stroke-linecap="round"/>')


def school(x: float = 170) -> str:
    return (f'<path d="M{x - 64} 140 V74 H{x + 64} V140 Z" fill="#fff" stroke="{MAIN}" stroke-width="3"/><path d="M{x - 76} 76 L{x} 30 L{x + 76} 76 Z" fill="{MAIN}"/>'
            f'<path d="M{x} 30 V10 L{x + 22} 17 L{x} 24" fill="{ACC}" stroke="{ACC}" stroke-width="2.5"/>'
            f'<rect x="{x - 14}" y="104" width="28" height="36" fill="{ACC}"/><rect x="{x - 50}" y="90" width="20" height="18" fill="{MAIN_SOFT}"/>'
            f'<rect x="{x + 30}" y="90" width="20" height="18" fill="{MAIN_SOFT}"/><circle cx="{x}" cy="60" r="9" fill="#fff"/>')


PARTS = {f.__name__: f for f in (ground, sun, drops, radish, worm, person, book, arrow, star, dots, waves, iceberg, ban, school)}


def picture(spec: list) -> str:
    inner = "".join(PARTS[name](**args) for name, args in spec)
    return f'<svg viewBox="0 0 {PIC_W} {SHOWN_H}" width="100%" style="display: block; background: {PANEL}" role="img" aria-hidden="true">{inner}</svg>'


# ---------------------------------------------------------------- 검사

def check(fc: dict, p: dict) -> list[str]:
    nums = [s["n"] for s in p["sentences"]]
    bad = [f"four_cuts: {k}가 비어 있음" for k in ("title_ko", "title_en", "one") if not fc.get(k)]
    cuts = fc.get("cuts", [])
    bad += [] if len(cuts) == 4 else [f"four_cuts: 컷 {len(cuts)}개(넷이어야 함)"]
    bad += [f"four_cuts {k}컷: {key}가 비어 있음" for k, c in enumerate(cuts, 1) for key in ("range", "say", "line", "en", "pic") if not c.get(key)]
    bad += [f"four_cuts {k}컷: 모르는 그림 조각 {name}" for k, c in enumerate(cuts, 1) for name, _ in c.get("pic", []) if name not in PARTS]
    stops = fc.get("stops", [])
    bad += [] if [s[0] for s in stops] == nums else [f"four_cuts: 흐름 줄 번호 {[s[0] for s in stops]}, 지문 {nums}"]
    bad += [f"four_cuts {s[0]}번: [번호, 영어, 한글 뜻, 신호어, 표시]이고 영어·한글 뜻이 있어야 함" for s in stops if len(s) != 5 or not s[1] or not s[2]]
    bad += [f"four_cuts {s[0]}번: 표시는 {sorted(FLAGS)} 가운데 하나" for s in stops if len(s) == 5 and s[4] not in FLAGS]
    remember = fc.get("remember", [])
    bad += [] if len(remember) == 4 and all(len(r) == 2 and all(r) for r in remember) else ["four_cuts: remember는 [표현, 뜻] 넷"]
    return bad + ([] if key_number(fc) in nums else ["four_cuts: 핵심 문장이 없음(key를 적거나 주제문·전환 표시)"])


def key_number(fc: dict) -> int | None:
    if fc.get("key"):
        return fc["key"]
    marked = {s[4]: s[0] for s in reversed(fc.get("stops", [])) if len(s) == 5 and s[4]}
    return marked.get("주제문", marked.get("전환"))


# ---------------------------------------------------------------- 쪽

def underlined(text: str) -> str:
    return UNDER.sub(lambda m: f'<span style="border-bottom: 3px solid {ACC}; padding-bottom: 1px">{m[1]}</span>', esc(text))


def title_block(fc: dict) -> str:
    return (f'<div style="text-align: center; font-size: {FS_TITLE}px; font-weight: 900; line-height: 1.3; color: {INK}">{esc(fc["title_ko"])}</div>'
            f'<div style="text-align: center; font-size: {FS_NOTE}px; color: {GRAY}; margin: 2px 0 10px">{esc(fc["title_en"])}</div>'
            f'<div style="display: flex; align-items: center; gap: 14px; background: {MAIN}; color: #FFFFFF; border-radius: 10px; padding: 10px 16px">'
            f'<span style="flex: none; background: #FFFFFF; color: {MAIN}; font-weight: 900; font-size: {FS_NOTE}px; padding: 3px 10px; border-radius: 12px">한 문장</span>'
            f'<span style="font-size: {FS_EN}px; font-weight: 700; line-height: 1.6; text-align: left">{underlined(fc["one"])}</span></div>')


def cut_block(k: int, c: dict) -> str:
    top = (f'<div style="display: flex; align-items: center; justify-content: space-between; background: {MAIN}; color: #FFFFFF; padding: 2px 10px">'
           f'<b style="font-size: {FS_EN}px">{k}</b><span style="font-size: {FS_NOTE}px; font-weight: 700">{esc(c["range"])}</span></div>')
    say = (f'<div style="display: flex; justify-content: center; margin: 6px 0 3px"><span style="background: {ACC}; color: #FFFFFF; font-weight: 700; font-size: {FS_TEXT}px; '
           f'padding: 3px 14px; border-radius: 14px">{esc(c["say"])}</span></div>')
    return (f'<div style="border: 2px solid {MAIN}; border-radius: 10px; overflow: hidden; text-align: center; padding-bottom: 8px">{top}{picture(c["pic"])}{say}'
            f'<div style="font-size: {FS_EN}px; font-weight: 900; line-height: 1.45; padding: 0 8px">{esc(c["line"])}</div>'
            f'<div style="font-size: {FS_TEXT}px; font-style: italic; color: {ACC_TEXT}; line-height: 1.5">{esc(c["en"])}</div></div>')


def flow_line(stops: list) -> str:
    """신호어 줄 → 선과 번호(그림 한 장) → 영어 열쇠말, 한글 뜻, 표시."""
    n = len(stops)
    cols = f"display: grid; grid-template-columns: repeat({n}, 1fr); text-align: center"
    signals = "".join(f'<div style="font-size: {FS_NOTE}px; font-weight: 700; color: {ACC_TEXT}; white-space: nowrap; line-height: 18px">{esc(s[3]) or "&nbsp;"}</div>' for s in stops)
    w, h, r = 714, 34, 13
    xs = [w * (k + 0.5) / n for k in range(n)]
    marks = ""
    for x, s in zip(xs, stops):
        big, side = s[4] in ("주제문", "전환"), s[4] == "예시"
        fill, stroke, ink = (ACC, ACC, "#FFFFFF") if big else ("#FFFFFF", ACC if side else MAIN, INK)
        dash = ' stroke-dasharray="4 3"' if side else ""
        marks += (f'<circle cx="{x:.1f}" cy="{h / 2}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="4"{dash}/>'
                  f'<text x="{x:.1f}" y="{h / 2 + 4.5}" text-anchor="middle" font-size="13" font-weight="900" font-family="Noto Sans KR, sans-serif" fill="{ink}">{s[0]}</text>')
    line = (f'<svg viewBox="0 0 {w} {h}" width="100%" style="display: block" role="img" aria-hidden="true">'
            f'<path d="M{xs[0]:.1f} {h / 2} H{xs[-1]:.1f}" stroke="{MAIN}" stroke-width="7"/>{marks}</svg>')

    def word(s: list) -> str:
        chip = ""
        if s[4]:
            solid = s[4] != "예시"
            chip = (f'<div style="margin-top: 3px"><span style="font-size: {FS_NOTE}px; font-weight: 900; border-radius: 9px; padding: 0 8px; '
                    f'{f"background: {ACC}; color: #FFFFFF" if solid else f"border: 1px solid {ACC}; color: {ACC_TEXT}"}">{esc(s[4])}</span></div>')
        return (f'<div style="padding: 4px 2px 0; line-height: 1.3"><div style="font-size: {FS_NOTE}px; font-weight: 700; color: {INK}">{esc(s[1])}</div>'
                f'<div style="font-size: {FS_NOTE}px; color: {GRAY}; margin-top: 2px">{esc(s[2])}</div>{chip}</div>')
    return f'<div style="{cols}">{signals}</div>{line}<div style="{cols}">{"".join(word(s) for s in stops)}</div>'


def bottom(p: dict, fc: dict) -> str:
    """핵심 문장(영어 원문과 해석) | 꼭 외울 표현 넷."""
    n = key_number(fc)
    ko = next(s["ko"] for s in p["sentences"] if s["n"] == n)
    head = lambda name, note="": (f'<div style="font-size: {FS_TEXT}px; font-weight: 900; color: {MAIN}; text-align: left; margin-bottom: 4px">{name}'
                                   f'<span style="font-size: {FS_NOTE}px; color: {GRAY}; font-weight: 400; margin-left: 6px">{note}</span></div>')
    key = (f'<div style="border-left: 4px solid {ACC}; padding: 0 0 0 12px; text-align: left">{head("핵심 문장", f"{n}번")}'
           f'<div style="font-size: {FS_TEXT}px; font-weight: 500; line-height: 1.5; color: {INK}">{esc(sentence(p, n))}</div>'
           f'<div style="font-size: {FS_NOTE}px; line-height: 1.5; color: {GRAY}; margin-top: 3px">{esc(ko)}</div></div>')
    rows = "".join(f'<b style="color: {ACC_TEXT}; white-space: nowrap">{esc(a)}</b><span style="color: {INK}">{esc(b)}</span>' for a, b in fc["remember"])
    words = (f'<div style="text-align: left">{head("꼭 외울 표현")}<div style="display: grid; grid-template-columns: auto 1fr; column-gap: 10px; row-gap: 4px; '
             f'font-size: {FS_TEXT}px; line-height: 1.45">{rows}</div></div>')
    return f'<div style="display: grid; grid-template-columns: 1.35fr 1fr; gap: 20px; margin-top: 12px">{key}{words}</div>'


def body(p: dict, fc: dict) -> str:
    """한 쪽. 넘치면 멈춘다."""
    cuts = "".join(cut_block(k, c) for k, c in enumerate(fc["cuts"], 1))
    made = (f'<section>{title_block(fc)}'
            f'<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 12px 0 12px">{cuts}</div>'
            f'<div style="background: {ACC_TINT}; border-radius: 10px; padding: 8px 6px 10px">'
            f'<div style="font-size: {FS_TEXT}px; font-weight: 900; color: {MAIN}; text-align: left; padding: 0 8px 4px">글의 흐름</div>{flow_line(fc["stops"])}</div>{bottom(p, fc)}</section>')
    over = g.measure_flow([made])[0] - g.ROOM - g.SPARE
    if over > 0:
        raise ValueError(f'{p["no"]}번 한 장 요약이 한 쪽을 {over:.0f}px 넘음(컷의 답이나 열쇠말을 줄일 것)')
    return made
