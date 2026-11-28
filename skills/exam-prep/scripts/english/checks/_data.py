"""검사들이 함께 쓰는 자료 찾기.

지문 자료 파일은 이름이 아니라 내용으로 찾는다: 자료 폴더(맨 위)의 json 가운데 맨 위가 {"passages": [ … ]}인 것.
이름은 무엇이든 된다(passage.json, passage_3.json, 시험 이름_번호.json, 여러 지문을 모은 합본).
지문 번호는 passages[i]["no"]로 견준다(글자로 바꿔 견줌: 23 == "23").
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path


def passages(f: Path) -> list[dict] | None:
    """파일의 지문 목록. 지문 자료가 아니거나(passages 없음) json으로 못 읽으면 None."""
    f = Path(f)
    try:
        stat = f.stat()
    except OSError:
        return None
    return _passages_at(str(f.resolve()), stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=512)
def _passages_at(path: str, mtime_ns: int, size: int) -> list[dict] | None:
    """바뀐 시각·크기까지 열쇠로 삼아, 한 번 돌리는 동안 고친 파일도 새로 읽는다."""
    try:
        obj = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get("passages"), list):
        return None
    return [p for p in obj["passages"] if isinstance(p, dict)]


def unreadable(data: Path) -> list[Path]:
    """자료 폴더에서 json으로 읽지 못하는 파일(지문 자료인지 알 수 없어 숨기지 않고 알린다)."""
    out = []
    for f in sorted(Path(data).glob("*.json")):
        try:
            json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            out.append(f)
    return out


def passage_files(data: Path) -> list[Path]:
    """자료 폴더의 지문 자료 파일 모두(이름 차례)."""
    return [f for f in sorted(Path(data).glob("*.json")) if passages(f) is not None]


def numbers_in(f: Path) -> list[str]:
    """파일에 든 지문 번호들(차례대로). 지문 자료가 아니면 빈 목록."""
    return [str(p.get("no")) for p in passages(f) or [] if p.get("no") is not None]


def first_no(f: Path) -> str | None:
    """파일 첫 지문의 번호(생성기는 한 문항이 가리키는 파일의 passages[0]을 쓴다). 없으면 None."""
    found = passages(f) or []
    return str(found[0].get("no")) if found and found[0].get("no") is not None else None


def files_of(no: str, data: Path) -> tuple[list[Path], list[Path]]:
    """(그 번호 지문 하나만 든 파일, 그 번호를 포함해 지문이 여럿인 파일)."""
    single, many = [], []
    for f in passage_files(data):
        nos = numbers_in(f)
        if str(no) in nos:
            (single if len(passages(f) or []) == 1 else many).append(f)
    return single, many


def home_files(no: str, data: Path) -> list[Path]:
    """그 번호 지문의 원본 파일: 지문 하나만 든 파일이 있으면 그것, 없으면 그 번호가 든 여러 지문 파일."""
    single, many = files_of(no, data)
    return single or many


def combined_copies(data: Path) -> list[Path]:
    """지문이 여럿인 지문 자료 가운데 어느 번호의 원본도 아닌 것(지문마다 낱개 파일이 따로 있는 합본).
    낱개 없이 여러 지문을 모은 파일은 그 자체가 원본이다(번호마다 검사한다)."""
    files = passage_files(data)
    homes = {h for no in {n for f in files for n in numbers_in(f)} for h in home_files(no, data)}
    return [f for f in files if len(passages(f) or []) > 1 and f not in homes]


def passage_in(no: str, f: Path) -> tuple[int, dict] | None:
    """파일 안에서 그 번호 지문의 (자리, 지문). 없으면 None."""
    for i, p in enumerate(passages(f) or []):
        if str(p.get("no")) == str(no):
            return i, p
    return None


def passage_of(no: str, data: Path) -> dict:
    """그 번호의 지문(원본 파일 안, home_files 차례로 첫 것). 없으면 FileNotFoundError."""
    for f in home_files(no, data):
        found = passage_in(no, f)
        if found:
            return found[1]
    raise FileNotFoundError(f"{no}번 지문 자료(passages 안에 no가 {no}인 지문이 든 json)를 {data}에서 찾지 못함")


def passage_sources(no: str, data: Path) -> tuple[list[tuple[str, object]], list[tuple[str, object]]]:
    """검사할 (이름표, json 조각): (지문 하나만 든 파일 통째, 여러 지문 파일에서 그 지문만)."""
    single, many = files_of(no, data)
    whole = [(f.name, json.loads(f.read_text(encoding="utf-8"))) for f in single]
    parts = []
    for f in many:
        i, p = passage_in(no, f)
        parts.append((f"{f.name} passages[{i}]", p))
    return whole, parts
