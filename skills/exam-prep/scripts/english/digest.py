"""영어 지문 — 문장마다 붙는 단어·요약 자료, 단어 리스트(유의어·반의어) 쪽, 단어 확인 연습.

자료: data/digest_<번호>.json
  sentences: [{n, en(끊어 읽기 / 표시), ko(한 줄 해석), point(핵심 문법), sum(요약), role(글에서의 구실)}]
  words: [[단어, 품사, 뜻, 유의어, 반의어]]
  at: {단어: 문장 번호}  글 속 꼴이 불규칙하거나 다른 뜻으로 먼저 나온 단어만
en에서 ' / '를 빼면 원문과 글자가 같아야 한다(check). 문장 분석에는 words·sum·role이 들어간다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from parts import ACC_TEXT, CHOICE_SLOT, FS_CAP, FS_TEXT, GRAY, LINE, MAIN, ROW_HEAD, TABLE_TOP, TD, TH, esc, pos_badge, task_head


def load_digest(folder: Path, no: object) -> dict | None:
    """지문 자료와 같은 폴더의 digest_<번호>.json(없으면 None)."""
    f = folder / f"digest_{no}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def letters(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "—")
    return re.sub(r"\s+|/", "", s)


def check(d: dict, p: dict) -> list[str]:
    """끊어 읽기 문장이 원문과 같은지, 문장이 빠지지 않았는지."""
    own = {s["n"]: "".join(c[0] for c in s["chunks"]) for s in p["sentences"]}
    bad = [f"{x['n']}번 문장: 끊어 읽기가 원문과 다름" for x in d["sentences"] if letters(x["en"]) != letters(own.get(x["n"], ""))]
    if [x["n"] for x in d["sentences"]] != list(own):
        bad.append("문장 번호가 지문과 다름")
    bad += [f"{x['n']}번 문장: 빈 칸" for x in d["sentences"] if not all(x.get(k) for k in ("ko", "point", "sum", "role"))]
    broken = [w for w in d["words"] if len(w) != 5 or not all(str(x).strip() for x in w)]
    if broken:                                   # 칸이 모자라면 자리 찾기를 할 수 없다
        return [*bad, *(f"단어 {w[0] if w else '?'}: 다섯 칸이 다 차야 함(없으면 –)" for w in broken)]
    bad += [f"단어 {w}: at의 문장 번호 {n}이 지문에 없음" for w, n in d.get("at", {}).items() if n != 0 and n not in own]
    bad += [f"단어 {w[0]}: 나온 문장을 찾지 못함(at에 적기)" for w in d["words"] if word_place(w, d["sentences"], d.get("at", {})) is None]
    return bad


SKIP = {"-ing", "~", "a", "b", "one's", "oneself", "sb", "sth", "to"}
ENDINGS = {"명": ("", "s", "es"), "동": ("", "s", "es", "d", "ed", "ing"), "형": ("", "er", "est", "r", "st"), "부": ("",)}


def forms(word: str, pos: str) -> set[str]:
    """사전 꼴에서 나올 수 있는 글 속 꼴(규칙 변화). 불규칙은 자료의 at으로 자리를 알려 준다."""
    ends = ENDINGS.get(pos, ENDINGS["동"])
    stems = {word, word[:-1] if word.endswith("e") else word, word + word[-1]}
    out = {st + e for st in stems for e in ends}
    if word.endswith("y"):
        out |= {word[:-1] + x for x in ("ies", "ied", "ier", "iest")}
    return out


def word_place(w: list, sentences: list, at: dict) -> int | None:
    """단어가 처음 나온 문장 번호(없으면 None). at: {단어: 문장 번호}"""
    if w[0] in at:
        return at[w[0]]
    parts = [t for t in re.findall(r"[a-z'-]+", w[0].lower().replace("’", "'")) if t not in SKIP]
    for x in sentences:
        text = x["en"].lower().replace("’", "'")
        tokens = set(re.findall(r"[a-z']+", text)) | set(re.findall(r"[a-z'-]+", text))
        single = len(parts) == 1
        if parts and all(tokens & (forms(t, w[1] if single else "동")) for t in parts):
            return x["n"]
    return None


def with_digest(p: dict, d: dict) -> dict:
    """지문 자료의 문장마다 단어(처음 나온 문장에)·요약·구실을 붙인 새 자료."""
    place = [(w, word_place(w, d["sentences"], d.get("at", {}))) for w in d["words"]]
    by_n = {x["n"]: {k: x[k] for k in ("sum", "role")} for x in d["sentences"]}
    return {**p, "sentences": [{**s, **by_n[s["n"]], "words": [w for w, n in place if n == s["n"]]} for s in p["sentences"]]}


WORD_COLS = "40px 142px 44px 1fr 1.2fr 1.15fr"


def word_rows(words: list, start: int) -> str:
    out = ""
    tight = TD.replace("padding: 5px 8px", "padding: 2px 8px") + "; align-items: center; text-align: center"
    for k, (w, pos, ko, syn, ant) in enumerate(words, start):
        en = f"font-size: {FS_TEXT}px"
        out += (f'<div style="{ROW_HEAD.replace("padding: 5px 8px", "padding: 2px 8px")}; color: {MAIN}">{k:02d}</div>'
                f'<div style="{tight}; {en}; font-weight: 700"><span style="white-space: nowrap">{esc(w)}</span></div>'
                f'<div style="{tight}">{pos_badge(pos)}</div>'
                f'<div style="{tight}"><span>{esc(ko)}</span></div>'
                f'<div style="{tight}; {en}"><span>{esc(syn)}</span></div><div style="{tight}; {en}; color: {ACC_TEXT}"><span>{esc(ant)}</span></div>')
    return out


def word_table(words: list, start: int = 1) -> str:
    head = "".join(f'<div style="{TH}; text-align: center">{h}</div>' for h in ("번호", "단어", "품사", "뜻", "유의어 =", "반의어 ↔"))
    return (f'<div style="display: grid; grid-template-columns: {WORD_COLS}; font-size: {FS_TEXT}px; line-height: 1.4; {TABLE_TOP}">'
            f'{head}{word_rows(words, start)}</div>')


QUIZ_MAX = 40                                 # 단어 시험 한 쪽의 문항 수
QUIZ_ROW_H = 30


QUIZ_COLS = "30px 136px 1fr 84px"             # 번호 | 단어 | 뜻(쓰는 칸) | 유의어·반의어(쓰는 칸)
LONG_WORD = 15                                # 이보다 긴 말은 작은 글자로 두 줄까지


ASK_WORDS = 2                                 # 이보다 긴 풀이말은 시험에서 묻지 않는다
SIGNS = {"=": 3, "↔": 4}                      # 묻는 것과 단어 자료의 칸
ENDING = re.compile(r"-ing\b|\bto\b")        # 어법에서 묻는 꼴(prevent A from -ing)이 단어에 보이는 것
PLAIN = SKIP | {"be", "been", "is", "are", "was", "were", "that", "which", "what", "it", "them", "their", "they", "by", "with", "in", "of", "as", "than"}


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z'-]+", text.lower().replace("’", "'"))) - {"-"}


def shows(text_tokens: set[str], phrase: str) -> bool:
    """글에 이 말(규칙 변화 포함)이 모두 보이는가."""
    parts = [t for t in tokens(phrase) if t not in SKIP]
    return bool(parts) and all(text_tokens & (forms(t, "동") | {t + "ly", t.removesuffix("ly")}) for t in parts)


def spoils_grammar(w: list, sentences: list) -> bool:
    """단어 자체가 같은 쪽 어법 문항의 답을 알려 주는가(고를 말이 들어 있거나, 그 문장의 말이 꼴까지 적혀 있음)."""
    word = tokens(w[0])
    for s in sentences:
        q = s["check"]["q"]
        options = {t for m in CHOICE_SLOT.finditer(q) for o in m.groups()[:2] for t in tokens(o)} - PLAIN
        if word & options or (ENDING.search(w[0]) and shows(tokens(q), w[0])):
            return True
    return False


def asked_signs(w: list, seen: set[str]) -> list[str]:
    """물을 수 있는 것(=, ↔): 자료에 답이 있고, 그 답이 같은 쪽의 다른 글에 보이지 않는 것."""
    out = []
    for sign, at in SIGNS.items():
        answers = [a.strip() for a in w[at].split(",") if a.strip() not in ("", "–")]
        if any(len(a.split()) <= ASK_WORDS for a in answers) and not any(shows(seen, a) for a in answers):
            out.append(sign)
    return out


def quiz_pool(words: list, sentences: list) -> list[tuple[list, list[str]]]:
    """(단어, 물을 수 있는 것) 목록. 어법 문항과 다른 단어가 답을 알려 주는 단어는 뺀다."""
    grammar = {t for s in sentences for t in tokens(s["check"]["q"])}
    out: list[tuple[list, list[str]]] = []
    for w in words:
        if spoils_grammar(w, sentences):
            continue
        signs = asked_signs(w, grammar | {t for x, _ in out for t in tokens(x[0])})
        shown = tokens(w[0])
        clash = any(shows(shown, a) for x, kept in out for sign in kept for a in x[SIGNS[sign]].split(","))
        if signs and not clash:
            out.append((w, signs))
    return out


def quiz_items(words: list, sentences: list, size: int = QUIZ_MAX) -> list[tuple[list, list[str]]]:
    """시험에 낼 (단어, 물을 수 있는 것). 글 전체에서 고르게 뽑는다."""
    pool = quiz_pool(words, sentences)
    size = min(size, len(pool) // 2 * 2)          # 두 묶음의 줄 수를 맞춘다
    return [pool[i * len(pool) // size] for i in range(size)]


def asked_sign(k: int, signs: list[str]) -> str:
    """단어 시험 k번 줄에 보이는 표(= 유의어 / ↔ 반의어). 학생용 quiz_panel과 강사용 docs.quiz_teacher가 함께 쓴다."""
    return "↔" if "↔" in signs and (k % 2 == 0 or "=" not in signs) else "="


def quiz_panel(words: list, sentences: list, size: int = QUIZ_MAX) -> str:
    """단어 시험: 영어 단어를 보고 한글 뜻과 유의어 또는 반의어를 쓴다(두 묶음)."""
    picked = quiz_items(words, sentences, size)
    line = f"border-left: 1px solid {LINE}; height: 100%"

    def word(w: list) -> str:
        fit = "font-size: 11.5px; line-height: 1.15" if len(w[0]) > LONG_WORD else "white-space: nowrap"
        return f'<span style="text-align: center; {fit}"><b>{esc(w[0])}</b>&nbsp;{pos_badge(w[1])}</span>'
    cells = "".join(f'<div style="display: grid; grid-template-columns: {QUIZ_COLS}; border-bottom: 1px solid {LINE}; height: {QUIZ_ROW_H}px; align-items: center">'
                    f'<b style="color: {MAIN}; text-align: center">{k:02d}</b>{word(w)}<span style="{line}"></span>'
                    f'<span style="{line}; padding-left: 6px; color: {GRAY}; font-size: {FS_CAP}px; display: flex; align-items: center">'
                    f'{asked_sign(k, signs)}</span></div>' for k, (w, signs) in enumerate(picked, 1))
    return (f'<section style="padding-top: 14px; font-size: {FS_TEXT}px">{task_head("단어", "단어의 뜻과 유의어(=) 또는 반의어(↔)를 쓰세요.")}'
            f'<div style="display: grid; grid-template-columns: 1fr 1fr; column-gap: 24px; {TABLE_TOP}">{cells}</div></section>')
