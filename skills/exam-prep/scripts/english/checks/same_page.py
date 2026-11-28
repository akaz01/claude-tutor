"""같은 쪽 단서: 학생용 변형·동형 문서에서 한 쪽에 놓인 두 문항이 서로의 답을 보여 주는지.

쪽 묶음은 생성기(gen_variants.page_items, gen_isomorph.page_items)와 같은 쪽 나누기로 얻는다.
한 문항(H)에 숨은 것이 같은 쪽 다른 문항(S)에 보이면 알린다. 단 H에도 이미 보이는 것은 단서가 아니다.
  H에 숨은 것: 서술형 모범 답(고쳐 쓰기는 고친 문장), 선택형 정답 글, 빈칸·어법으로 바꾼 원래 말, 순서·삽입의 문장 잇기
  보이는 것: 지문으로 실린 문장, 주어진 글, 요약문, 영어 선지, 서술형의 자료·보기 상자
  같다고 보는 것: 내용어가 든 3낱말 이상 덩이가 그대로 / 서술형 모범 답의 문법 틀(_text.FRAMES)이 S에도 있음
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import _pages
from _text import RUN, contains, frames, gram_set, has_content, runs, tokens
from variants import build, load_set, open_first, sentence

ENGLISH = re.compile(r"[A-Za-z]{2}")
ASKED = re.compile(r"_{2,}|[①-⑤]")                # 빈칸(____)이나 번호 밑줄(①__말__): 묻는 자리로 바꾼 것
SIDE = 2                                          # 바꾼 말 앞뒤로 함께 보는 낱말 수
JOIN = 3                                          # 문장 잇기: 앞 문장 끝과 뒷 문장 첫머리에서 보는 낱말 수


@dataclass(frozen=True)
class Hidden:
    label: str
    words: tuple[str, ...]
    core: tuple[int, int] | None = None           # 덩이가 걸쳐야 하는 자리
    cover: bool = False                           # core를 다 덮어야 하는지


@dataclass(frozen=True)
class View:
    no: int
    shown: tuple[str, ...]                        # 학생이 보는 글(선지 포함)
    body: tuple[str, ...]                         # 정답이 아니면서 그 문항에 보이는 글(지문·주어진 글·자료)
    hidden: tuple[Hidden, ...]
    answers: tuple[str, ...] = ()                 # 서술형 모범 답(문법 틀을 견준다)
    unread: tuple[str, ...] = ()                  # 견주지 못한 것(문제로 적는다)


# ---------------------------------------------------------------- 선택형

def answer_hidden(choices: list[str], answer: int | None) -> list[Hidden]:
    """영어 정답 글(요약 문항의 A – B는 따로)."""
    if not answer or not choices or not ENGLISH.search(choices[answer - 1]):
        return []
    return [Hidden("정답 글", tuple(tokens(part))) for part in re.split(r"\s[–-]\s", choices[answer - 1]) if tokens(part)]


def edit_hidden(p: dict, edits: list[dict]) -> list[Hidden]:
    """빈칸·어법으로 바꾼 곳의 원래 말(앞뒤 낱말과 함께). 밑줄만 그은 곳과, 빈칸·밑줄 없이 글만 바꾼 곳(맥락 다듬기)은 빼낸다."""
    out = []
    for e in edits:
        if tokens(e["put"]) == tokens(e["find"]) or not ASKED.search(e["put"]):
            continue
        words, find = tokens(sentence(p, e["n"])), tokens(e["find"])
        at = next((k for k in range(len(words)) if words[k:k + len(find)] == find), None)
        if at is None:
            out.append(Hidden(f'{e["n"]}번 문장의 원래 말', tuple(find)))
            continue
        start = max(0, at - SIDE)
        out.append(Hidden(f'{e["n"]}번 문장의 원래 말 "{e["find"]}"', tuple(words[start:at + len(find) + SIDE]), (at - start, at - start + len(find))))
    return out


def join_hidden(p: dict, units: dict[int, str], label: str) -> list[Hidden]:
    """이웃한 두 문장이 다른 덩이에 있으면 그 잇기(앞 문장 끝 + 뒷 문장 첫머리)가 답이다."""
    out = []
    for a in sorted(units):
        b = a + 1
        if b in units and units[a] != units[b]:
            tail, head = tokens(sentence(p, a))[-JOIN:], tokens(sentence(p, b))[:JOIN]
            out.append(Hidden(f"{a}·{b}번 문장 잇기({label})", tuple(tail + head), (len(tail) - 1, len(tail) + 1), cover=True))
    return out


def structure_hidden(p: dict, spec: dict) -> list[Hidden]:
    if "groups" in spec:
        units = {n: "주어진 글" for n in spec.get("given", [])} | {n: k for k, ns in spec["groups"].items() for n in ns}
        return join_hidden(p, units, "순서 답")
    if spec.get("given") and "marks" in spec:
        given = set(spec["given"])
        units = {n: ("주어진 문장" if n in given else "글") for n in [*spec["order"], *given]}
        return join_hidden(p, units, "삽입 답")
    return []


def seen_parts(passage: list[str], given: str, footnotes: list[str], choices: list[str], answer: int | None) -> tuple[tuple, tuple]:
    """(shown, body): 보이는 글 전부, 정답 선지를 뺀 보이는 글(오답 선지에도 있는 덩이는 단서가 아니다)."""
    english = [(k, c) for k, c in enumerate(choices, 1) if ENGLISH.search(c)]
    common = (*passage, given, *footnotes)
    return common + tuple(c for _, c in english), common + tuple(c for k, c in english if k != answer)


def choice_view(item: dict, p: dict, v: dict) -> View:
    b = build(item, p, v)
    shown, body = seen_parts(b.get("passage", []), b.get("given", ""), b.get("footnotes", []), b["choices"], item.get("answer"))
    spec = item.get("build", {})
    hidden = [*answer_hidden(b["choices"], item.get("answer")), *edit_hidden(p, spec.get("edit", [])), *structure_hidden(p, spec)]
    return View(item["no"], shown, body, tuple(hidden))


# ---------------------------------------------------------------- 서술형

def corrected(sub: dict) -> str | None:
    """모범 답. '틀린 말 → 고친 말' 꼴이면 보기 상자 문장을 고친 문장. 고칠 곳을 상자에서 못 찾으면 None."""
    answer = sub["answer"]
    if "→" not in answer:
        return answer
    text = " ".join(re.sub(r"^[㉠-㉭]\s*", "", line) for line in sub.get("box", []))
    for part in answer.split(","):
        wrong, _, right = part.partition("→")
        rx = re.compile(rf"(?<![A-Za-z]){re.escape(wrong.strip())}(?![A-Za-z])")
        if not wrong.strip() or not rx.search(text):
            return None
        text = rx.sub(right.strip(), text, count=1)
    return text


def sub_shown(sub: dict, p: dict) -> list[str]:
    """서술형 한 물음에서 학생이 보는 영어: 지문 문장(빈칸), 물음, 앞 문장, 상자, 보기 낱말, 조건, 각주."""
    out = []
    if "passage_n" in sub:
        text = sentence(p, sub["passage_n"]).removeprefix(sub.get("trim", ""))
        out.append(f'{text} {sub.get("blank", "")}')
    out += [sub.get("ask", ""), sub.get("lead", ""), *sub.get("box", []), *sub.get("words", []), *sub.get("conditions", []), *sub.get("notes", [])]
    return [x for x in out if x]


def writing_view(item: dict, p: dict) -> View:
    subs = item["subs"]
    shown = tuple(x for s in subs for x in sub_shown(s, p))
    fixed = [(s, corrected(s)) for s in subs]
    answers = tuple(a for _, a in fixed if a is not None)
    hidden = tuple(Hidden(f'{s["label"] or ""} 모범 답'.strip(), tuple(tokens(a))) for s, a in fixed if a is not None)
    unread = tuple(f'{item["no"]}번 {s["label"]} 고쳐 쓰기 답 "{s["answer"]}"의 틀린 말을 상자 글에서 찾지 못해 단서를 견주지 못함'
                   for s, a in fixed if a is None)
    return View(item["no"], shown, shown, hidden, answers, unread)


def isomorph_view(item: dict) -> View:
    shown, body = seen_parts(item["passage"], item.get("given", ""), item.get("footnotes", []), item["choices"], item["answer"])
    return View(item["no"], shown, body, tuple(answer_hidden(item["choices"], item["answer"])))


# ---------------------------------------------------------------- 견주기

def hidden_hits(h: View, s: View) -> list[tuple[str, str]]:
    """(무엇, 보이는 글): H에 숨은 덩이가 S에 보이는 곳."""
    seen, own = gram_set(s.shown), gram_set(h.body)
    hits = []
    for x in h.hidden:
        words = list(x.words)
        if len(words) < RUN:
            if has_content(words) and contains(s.shown, words) and not contains(h.body, words):
                hits.append((x.label, " ".join(words)))
            continue
        hits += [(x.label, r) for r in runs(words, seen, own, x.core, x.cover)]
    return hits


def frame_hits(h: View, s: View) -> list[tuple[str, str]]:
    """서술형 H의 모범 답 문법 틀이 H 자료에는 없고 S에 있는 곳."""
    if not h.answers:
        return []
    mine, own, there = frames(h.answers), frames(h.body), frames(s.shown)
    return [(f"모범 답의 틀 [{name}]", there[name]) for name in mine if name not in own and name in there]


def pair_clues(a: View, b: View, where: str) -> list[str]:
    """같은 쪽 두 문항을 양쪽으로 견준 문제 문장."""
    out = []
    for h, s in ((a, b), (b, a)):
        for what, text in [*hidden_hits(h, s), *frame_hits(h, s)]:
            out.append(f'{where}: {h.no}번의 {what}이(가) 같은 쪽 {s.no}번에 보임 → "{text}"')
    return list(dict.fromkeys(out))


def page_clues(pages: tuple[tuple[int, ...], ...], views: dict[int, View], doc: str) -> list[str]:
    out = [f"{doc}: {msg}" for view in views.values() for msg in view.unread]
    for k, grp in enumerate(pages, 1):
        if len(grp) == 2:
            out += pair_clues(views[grp[0]], views[grp[1]], f"{doc} {k}쪽")
    return out


def sub_clues(item: dict, p: dict) -> list[str]:
    """한 서술형 문항 안의 물음끼리: (1)의 조건·보기가 (2)의 답을, (2)의 문장이 (1) 답의 뼈대를 보여 주는지
    (29번 검토 11-26: (1) <보기> do·조건 '대동사'가 (2)의 고칠 곳 are → do를 그대로 줌)."""
    subs = item.get("subs", [])
    where = f'변형문제 {item["no"]}번 물음 사이'
    views = [writing_view({"no": f'{item["no"]} {s["label"]}'.strip(), "subs": [s]}, p) for s in subs]
    out = []
    for h, s in ((a, b) for a in views for b in views if a is not b):
        out += [f'{where}: {h.no}의 {what}이(가) {s.no}에 보임 → "{text}"' for what, text in hidden_hits(h, s)]
    for k, sub in enumerate(subs):                     # 고쳐 쓸 말(→ 오른쪽)이 다른 물음의 <보기> 낱말에 그대로 있음
        fixes = [r.strip().lower() for part in sub["answer"].split(",") if "→" in part for r in [part.partition("→")[2]]]
        for j, other in enumerate(subs):
            given = {w.strip().lower() for w in other.get("words", [])}
            out += [f'{where}: {views[k].no}의 고쳐 쓸 말 "{f}"이(가) {views[j].no}의 <보기>에 있음'
                    for f in fixes if j != k and f in given]
    return list(dict.fromkeys(out))


def variant_clues(path: Path) -> list[str]:
    v, _, data = load_set(str(path))
    p = data["passages"][0]
    views = {it["no"]: writing_view(it, p) if it.get("kind") == "writing" else choice_view(it, p, v) for it in v["items"]}
    inner = [m for it in v["items"] if it.get("kind") == "writing" for m in sub_clues(it, p)]
    return inner + page_clues(_pages.variant_pages(str(path)), views, "변형문제")


def isomorph_clues(path: Path) -> list[str]:
    v = open_first(str(path))
    views = {it["no"]: isomorph_view(it) for it in v["items"]}
    return page_clues(_pages.isomorph_pages(str(path)), views, "동형문제")


def run(no: str, data: Path) -> list[str]:
    out = []
    if (f := data / f"variants_{no}.json").exists():
        out += variant_clues(f)
    if (f := data / f"isomorph_{no}.json").exists():
        out += isomorph_clues(f)
    return out
