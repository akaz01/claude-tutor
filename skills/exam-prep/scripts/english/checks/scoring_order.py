"""서술형 채점 어순: 영어로 쓰는 서술형의 채점 요소가 말 순서까지 정하는지 본다(검토에서 나온 오류).

까닭: 채점 요소가 낱말이 있는지만 보면("ended up을 씀", "나머지 낱말을 빠뜨리지 않음") 말 순서가 어색한 답도
만점을 받는다(31 재검토에서 찾음). 세트의 채점 기준은 강사가 그대로 쓰므로 어순이 빠지면 안 된다.
판정 기준
- 자료 안의 {answer(글), scoring(글 목록)} 꼴을 모두 찾는다(variants·isomorph는 run, mock은 check_all의 combined_checks가 check_file로).
- 모범 답에 영어 낱말이 넷 이상이고 '→'(틀린 말 고치기)·'(A)'(빈칸마다 쓰기) 꼴이 아닐 때만 본다.
- 채점 요소 가운데 하나라도 순서를 정하면 통과: 순서를 뜻하는 우리말(어순·순서·차례·배열·바로 뒤·뒤에·앞에·사이에·뼈대),
  'A + B'의 더하기 표시, 또는 세 낱말 이상 이어진 영어 덩어리(그 안의 차례가 정해짐). 단 '빠뜨리지 않음'·'~을 씀'처럼
  있는지만 보는 요소의 덩어리는 치지 않는다(리뷰 11-26).
한계: 요소가 순서를 말하더라도 모든 덩어리 사이의 차례까지 정했는지는 보지 않는다(검토 담당이 어순을 흩뜨린 답을
매겨 보아 메운다, references/review.md).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterator

PREFIXES = ("variants", "isomorph")
ORDER_WORDS = re.compile(r"어순|순서|차례|배열|바로 뒤|뒤에|앞에|사이에|뼈대| \+ ")
PRESENCE = re.compile(r"(?:빠뜨리지 않음|[을를] 씀|씀)\s*(?:\(\d+점\))?\s*$")
EN_WORD = re.compile(r"[A-Za-z']+")
EN_CHUNK = re.compile(r"[A-Za-z']+(?:\s+[A-Za-z']+){2,}")
MIN_WORDS = 4


def run(no: str, data: Path) -> list[str]:
    out = []
    for p in PREFIXES:
        path = Path(data) / f"{p}_{no}.json"
        if path.exists():
            out += check_file(path)
    return out


def check_file(path: Path) -> list[str]:
    obj = json.loads(Path(path).read_text(encoding="utf-8"))
    return [f"{Path(path).name} {where}: {msg}" for where, s in _subs(obj, "", "") for msg in check_sub(s)]


def _subs(obj: object, where: str, item: str) -> Iterator[tuple[str, dict]]:
    if isinstance(obj, dict):
        item = f"{obj['no']}번" if "no" in obj else item
        if isinstance(obj.get("scoring"), list) and all(isinstance(s, str) for s in obj["scoring"]):
            yield f"{item} {obj.get('label', '')}".strip() or where.lstrip("."), obj
        for k, v in obj.items():
            yield from _subs(v, f"{where}.{k}", item)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _subs(v, f"{where}[{i}]", item)


def check_sub(s: dict) -> list[str]:
    answer = str(s.get("answer", ""))
    if "→" in answer or "(A)" in answer or len(EN_WORD.findall(answer)) < MIN_WORDS:
        return []
    if any(ORDER_WORDS.search(t) or (EN_CHUNK.search(t) and not PRESENCE.search(t)) for t in s["scoring"]):
        return []
    return ["채점 요소가 낱말이 있는지만 보고 어순을 정하지 않음 → 말 순서가 어색한 답도 만점을 받음"
            " (요소 하나에 '~ 바로 뒤에 옴'처럼 차례를 넣거나 세 낱말 이상 덩어리로 매긴다)"]
