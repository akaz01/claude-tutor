"""같은 예문: 지문 NN 자료에 실린 영어 문장이 다른 지문 자료나 실전예상문제(mock_NN)에 글자까지 같게 실렸는지 본다.

까닭: 지문마다 따로 쓰는 세트라, 다른 세트에 똑같은 예문이 있으면 베껴 쓴 듯 보인다(검토에서 나온 오류, 24·38 워크북).
판정 기준
- 견줄 자료: 이름이 `<접두어>_<번호>.json`인 우리가 쓴 파일(workbook·variants·isomorph·lecture·digest·blueprint)과
  `mock_<번호>.json`. 번호가 아닌 이름(백업 `_old`, 초안)은 보지 않는다.
- 영어 구간: 글에서 밑줄·번호 표시를 지우고, 문장 끝(. ! ?)과 한글·괄호·화살표 자리에서 자른 뒤,
  영어 낱말이 MIN_WORDS개 이상 이어진 구간만 소문자로 맞춰 센다("예: It is ... water."의 영어 부분도 센다).
- 원문 문장은 뺀다: 지문 원문에 든 구간은(원문 문장의 일부여도) 여러 세트가 인용해도 괜찮다. 지문 원문 = 지문 자료
  (내용으로 찾음, _data.passage_files), 그 meta.originals·meta.source_text가 가리키는 파일, originals_*·src_*.
- 문법 공식("not only A but also B"처럼 홀로 쓴 대문자 A와 B가 함께 든 구간)은 예문이 아니라 뺀다("Plan B" 같은 예문은 센다).
- "~"·"…"은 생략 자리라 거기서 자른다(양쪽 낱말을 이어진 글로 보지 않는다).
- NN 자료의 구간이 다른 번호 자료나 mock에 있으면 알린다. 같은 지문 안 여러 파일에 실린 것은 괜찮다.
- mock끼리: 지문 번호 대신 mock 회차 번호("mock01")를 주면 그 회차를 다른 회차·지문 자료와 견준다.
한계: 낱말 하나만 다르거나 덧붙인 예문(비슷한 예문)은 잡지 않는다(사람 검토 몫).
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Iterator

from _data import passage_files

PREFIXES = ("workbook", "variants", "isomorph", "lecture", "digest", "blueprint")
NUMBERED = re.compile(rf"^({'|'.join(PREFIXES)})_(\d+)\.json$")
MOCK = re.compile(r"^mock_(\d+)\.json$")
ORIGINALS = ("originals_*.json", "src_*.json")  # 지문 자료가 meta에 이름을 적지 않은 원문 파일
META_ORIGINALS = ("originals", "source_text")    # 지문 자료 meta에 적은 원문 파일 이름
MIN_WORDS = 5
FORMULA = ("A", "B")                             # 공식 자리 표시(A ~ B): 둘 다 있을 때만 공식으로 본다
MARKUP = re.compile(r"[_*①-⑤㉠-㉭]|\(\s*[A-Ea-e]\s*\)|<[^>]+>")
BREAKS = re.compile(r"(?<=[.!?])[\"'”’)\]]*\s+|[가-힣]+|[()\[\]{}→←=:;·「」『』\"“”~…]")
ENGLISH_WORD = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")


def run(no: str, data: Path) -> list[str]:
    data = Path(data)
    mine, others = _split_files(no, data)
    own = _sentences(tuple(mine))
    if not own:
        return []
    skip = _original_sentences(str(data.resolve()))
    seen: dict[str, set[str]] = {}
    for f in others:
        for s, names in _sentences((f,)).items():
            seen.setdefault(s, set()).update(names)
    return [f"같은 예문 · \"{s}\" · {', '.join(sorted(where))} ↔ {', '.join(sorted(seen[s]))}"
            for s, where in sorted(own.items()) if s in seen and f" {s} " not in skip]


def _split_files(no: str, data: Path) -> tuple[list[Path], list[Path]]:
    """(이 번호 자료, 견줄 다른 자료). no가 "mockNN"이면 그 mock 회차가 이 번호 자료다."""
    mine, others = [], []
    mock_no = int(no[4:]) if no.startswith("mock") and no[4:].isdigit() else None
    for f in sorted(data.glob("*.json")):
        m, k = NUMBERED.match(f.name), MOCK.match(f.name)
        if m:
            (mine if mock_no is None and m.group(2) == no else others).append(f)
        elif k:
            (mine if mock_no is not None and int(k.group(1)) == mock_no else others).append(f)
    return mine, others


@lru_cache(maxsize=8)
def _original_sentences(folder: str) -> str:
    """원문 구간을 " | "로 이은 글. 구간 s가 원문 문장의 일부인지는 f" {s} " in 이 글로 본다."""
    return " | ".join(f" {s} " for s in _sentences(tuple(original_files(Path(folder)))))


def original_files(folder: Path) -> list[Path]:
    """지문 원문 파일: 지문 자료, 그 meta가 가리키는 원문, 이름 꼴(ORIGINALS)로 찾은 원문."""
    found = set(passage_files(folder)) | {f for pattern in ORIGINALS for f in folder.glob(pattern)}
    for f in passage_files(folder):
        meta = _read(f).get("meta")
        if not isinstance(meta, dict):
            continue
        found |= {folder / meta[k] for k in META_ORIGINALS if isinstance(meta.get(k), str) and (folder / meta[k]).is_file()}
    return sorted(found)


def _read(f: Path) -> object:
    return _read_at(f, f.stat().st_mtime_ns)


@lru_cache(maxsize=256)
def _read_at(f: Path, mtime_ns: int) -> object:
    """파일 바뀐 시각까지 열쇠로 삼아, 한 프로세스 안에서 고친 파일도 새로 읽는다."""
    return json.loads(f.read_text(encoding="utf-8"))


def _sentences(files: tuple[Path, ...]) -> dict[str, set[str]]:
    """정규화한 영어 구간 → 실린 파일 이름들."""
    out: dict[str, set[str]] = {}
    for f in files:
        for text in _strings(_read(f)):
            for s in split(text):
                out.setdefault(s, set()).add(f.name)
    return out


def _strings(obj: object) -> Iterator[str]:
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def split(text: str) -> list[str]:
    """글 → 견줄 영어 구간(정규화). 짧은 구간은 뺀다."""
    out = []
    for piece in BREAKS.split(MARKUP.sub("", text)):
        words = ENGLISH_WORD.findall(piece)
        if len(words) >= MIN_WORDS and not all(x in words for x in FORMULA):
            out.append(" ".join(w.lower().replace("’", "'") for w in words))
    return out
