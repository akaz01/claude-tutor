"""워크북 어법 겹침: 5-3 어법 문서에 함께 실리는 두 문제가 같은 곳을 묻는지.

  본문 문장 어법 문제: 지문 자료(passages 안 no가 그 번호인 지문, _data.passage_of) 문장의 check (예: "(very / much) more advanced", 묻는 점 "비교급 강조")
  워크북 5지선다: workbook_<번호>.json의 grammar (from: "1번 much more advanced의 비교급 강조")
같은 곳이라고 보는 때(셋 다):
  1. from이 그 문장 번호를 든다
  2. from의 그 번호 대목에 check의 고를 말(둘 중 하나)이 그대로 있다
  3. 묻는 문법 갈래가 겹친다(from과 정답 까닭에서 읽은 갈래 ∩ check의 묻는 점 갈래). 어느 한쪽 갈래를 못 읽으면 겹친다고 본다
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from _data import passage_of
from parts import CHOICE_SLOT

NUMBER = re.compile(r"(\d+)번")
ENGLISH = re.compile(r"[A-Za-z]")
KINDS: dict[str, re.Pattern] = {name: re.compile(rx) for name, rx in {
    "비교": r"비교급|원급|최상급",
    "강조": r"강조",
    "수 일치": r"수 ?일치|단수|복수",
    "품사": r"형용사(?!절|구|적)|부사(?!절|구|적)|품사|보어",
    "태": r"수동|능동|의 태",
    "관계사": r"관계(?:대명사|부사|사)",
    "부정사": r"부정사|준동사",
    "동명사": r"동명사|준동사",
    "분사": r"(?<!준동)분사(?!구문)|준동사",
    "분사구문": r"분사구문",
    "병렬": r"병렬|상관접속사",
    "절": r"절을 이끄는 말|접속사|명사절|부사절",
    "시제": r"시제",
    "가주어": r"가주어|진주어|가목적어",
    "지칭": r"지칭|(?<!관계)대명사",
    "어순": r"어순|간접의문",
    "도치": r"도치",
    "조동사": r"추측|가정법|조동사",
}.items()}


def kinds(text: str) -> set[str]:
    return {name for name, rx in KINDS.items() if rx.search(text)}


def cited(source: str) -> dict[int, str]:
    """from에서 {문장 번호: 그 번호의 대목}. '1번과 3번의 ~'처럼 대목이 없는 번호는 뒤 대목을 함께 쓴다."""
    marks = list(NUMBER.finditer(source))
    parts = [(int(m.group(1)), source[m.end():marks[k + 1].start() if k + 1 < len(marks) else len(source)]) for k, m in enumerate(marks)]
    out: dict[int, str] = {}
    for k, (n, text) in enumerate(parts):
        later = next((t for _, t in parts[k:] if ENGLISH.search(t)), text)
        out[n] = out.get(n, "") + " " + (text if ENGLISH.search(text) else later)
    return out


def slots(check: dict) -> list[tuple[tuple[str, str], str]]:
    """((고를 말 둘), 그 자리의 묻는 점)."""
    found = [m.groups()[:2] for m in CHOICE_SLOT.finditer(check["q"])]
    asks = [a.strip() for a in re.split(r"[·/]", check["ask"])]
    return [((a.strip(), b.strip()), asks[k] if len(asks) == len(found) else check["ask"]) for k, (a, b) in enumerate(found)]


def has_phrase(text: str, phrase: str) -> bool:
    return bool(re.search(rf"(?<![A-Za-z]){re.escape(phrase)}(?![A-Za-z])", text, re.I))


def overlaps(item: dict, sentences: dict[int, dict]) -> list[tuple[int, tuple[str, str], str]]:
    """(문장 번호, 고를 말, 묻는 점): 워크북 문항 하나가 본문 문장 어법 문제와 같은 곳을 묻는 것."""
    mine = kinds(item["from"] + " " + item["why"][item["answer"] - 1])
    out = []
    for n, text in cited(item["from"]).items():
        s = sentences.get(n)
        for options, ask in slots(s["check"]) if s else []:
            theirs = kinds(ask)
            same_kind = not mine or not theirs or bool(mine & theirs)
            if same_kind and any(has_phrase(text, o) for o in options):
                out.append((n, options, ask))
    return out


def grammar_clues(workbook: dict, passage: dict) -> list[str]:
    sentences = {s["n"]: s for s in passage["sentences"]}
    out = []
    for k, item in enumerate(workbook.get("grammar", []), 1):
        for n, (one, two), ask in overlaps(item, sentences):
            out.append(f'워크북 어법 {k}번(from "{item["from"]}")이 본문 {n}번 문장 어법 문제({ask}: {one} / {two})와 같은 곳을 물음')
    return out


def run(no: str, data: Path) -> list[str]:
    path = data / f"workbook_{no}.json"
    if not path.exists():
        return []
    workbook = json.loads(path.read_text(encoding="utf-8"))
    return grammar_clues(workbook, passage_of(no, data))
