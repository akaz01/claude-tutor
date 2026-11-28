"""단어 표: 지문 NN 자료의 단어 표(열쇠 이름 words, 행이 목록인 표)를 본다.

표 꼴(자료에서 모은 것)
- 5칸 [표제어, 품사, 뜻, 유의어, 반의어]  digest_NN.json words
- 4칸 [표제어, 뜻, 유의어, 반의어]        lecture_NN.json [k].words, isomorph_NN.json items[i].lecture.words
품사 표기(자료 전체): 명 동 형 부 구. 관례: 구동사는 '동'(look for, pass down), 복합 명사는 '명'(body plan),
복합 형용사는 '형'(widely held, long-term), 그 밖의 여러 낱말 표현은 '구'(in fact, a function of).

판정 기준
(a) 유의어·반의어 칸에 표제어 자신, 또는 표제어를 품은 표현(표제어+전치사 등)이 있으면 알림.
(b) 품사 '구'인데 표제어가 한 낱말(공백 없음, 붙임표 낱말 포함)이면 알림.
(c) 한 낱말 품사인데 표제어가 여러 낱말이면 관례에 어긋날 때만 알림:
    '동'은 첫 낱말이 전치사·관사 등 기능어일 때, '명'은 첫·끝 낱말이 전치사일 때,
    '형'은 첫 낱말이 전치사·관사일 때, '부'는 여러 낱말이면 늘.
(d) 칸 수가 4·5가 아니거나 품사가 알려진 표기가 아니면 알림.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from _data import passage_sources

PREFIXES = ("digest", "lecture", "isomorph", "workbook", None, "blueprint", "variants")   # None 자리: 지문 자료(_data)
KNOWN_POS = {"명", "동", "형", "부", "구", "전", "접", "대", "감"}
PREPOSITIONS = {"in", "on", "at", "of", "to", "for", "with", "by", "from", "into", "as", "about", "out"}
FUNCTION_WORDS = PREPOSITIONS | {"a", "an", "the", "that", "what", "nothing", "no", "not", "more", "most", "so"}
EMPTY_CELLS = {"", "-", "–", "—"}


def run(no: str, data: Path) -> list[str]:
    problems: list[str] = []
    for label, obj in _sources(no, Path(data)):
        for table_path, rows in _tables(obj, ""):
            for i, row in enumerate(rows):
                where = f"{label} {table_path.lstrip('.')}[{i}]"
                problems += [f"{where}: {msg}" for msg in check_row(row)]
    return problems


def _sources(no: str, data: Path):
    """(이름표, json). 지문 자료는 그 지문 하나만 든 파일 통째, 없으면 여러 지문 파일에서 그 지문만(합본을 두 번 세지 않음)."""
    for prefix in PREFIXES:
        if prefix is None:
            whole, parts = passage_sources(no, data)
            yield from whole or parts
            continue
        path = data / f"{prefix}_{no}.json"
        if path.exists():
            yield path.name, json.loads(path.read_text(encoding="utf-8"))


def _tables(obj, path: str):
    """열쇠 이름이 words이고 행이 목록인 표."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{path}[{k}]" if str(k).isdigit() else f"{path}.{k}"
            if k == "words" and isinstance(v, list) and v and all(isinstance(r, list) for r in v):
                yield sub, v
            else:
                yield from _tables(v, sub)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _tables(v, f"{path}[{i}]")


def check_row(row: list) -> list[str]:
    """단어 표 한 행의 문제 문장 목록."""
    if len(row) not in (4, 5) or not all(isinstance(c, str) for c in row):
        return [f"칸 수가 4나 5가 아니거나 글이 아닌 칸이 있음: {row}"]
    head = row[0].strip()
    pos = row[1].strip() if len(row) == 5 else None
    syn_at = 3 if pos is not None else 2
    problems = []
    for offset, name in ((0, "유의어"), (1, "반의어")):
        col = syn_at + offset
        for item in _self_items(head, row[col]):
            problems.append(f"[{col}] {name} '{item}'에 표제어 '{head}'가 그대로 들어 있음")
    if pos is not None:
        problems += _check_pos(head, pos)
    return problems


def _words(text: str) -> list[str]:
    return re.sub(r"[^\w\s'~-]", " ", text.lower()).split()


def _self_items(head: str, cell: str) -> list[str]:
    """칸의 낱말들 가운데 표제어 낱말 차례를 그대로 품은 것."""
    target = _words(head)
    found = []
    for item in re.split(r"[,;/]", cell):
        item = item.strip().lstrip("=≒↔ ").strip()
        if item in EMPTY_CELLS or not target:
            continue
        words = _words(item)
        if any(words[i:i + len(target)] == target for i in range(len(words) - len(target) + 1)):
            found.append(item)
    return found


def _check_pos(head: str, pos: str) -> list[str]:
    if pos not in KNOWN_POS:
        return [f"[1] 품사 '{pos}'는 알려진 표기({' '.join(sorted(KNOWN_POS))})가 아님"]
    words = head.split()
    if pos == "구":
        return [f"[1] 품사가 '구'인데 표제어 '{head}'는 한 낱말"] if len(words) == 1 else []
    if len(words) == 1:
        return []
    first, last = words[0].lower(), words[-1].lower()
    off = {
        "동": first in FUNCTION_WORDS,
        "명": first in PREPOSITIONS or last in PREPOSITIONS,
        "형": first in FUNCTION_WORDS,
        "부": True,
    }.get(pos, True)
    return [f"[1] 품사가 '{pos}'인데 표제어 '{head}'는 여러 낱말 표현 (관례상 '구')"] if off else []
