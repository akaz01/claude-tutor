"""정답 값과 오답 풀이 번호: 5지선다 문항의 answer(1부터 셈)가 explain.wrong의 번호들과 맞물리는지 본다.

까닭: 정답 값을 0부터 센 줄 알고 넣으면 강사용 정답이 한 칸 밀린다(검토에서 나온 오류). 오답 풀이는 선지 번호를 열쇠로
달기 때문에, 열쇠 모음이 "전체 선지 번호 − 정답"과 같아야 한다. 말투에 기대지 않아 밀림을 확실히 잡는다.
판정 기준
- 자료 안의 {choices(목록), answer(정수), explain: {wrong: {번호: 글}}} 꼴을 모두 찾는다(variants·isomorph·mock).
- answer가 1~선지 수 밖이거나, wrong 열쇠에 정답 번호가 있거나, 빠진 오답 번호가 있으면 알린다.
- wrong이 없는 문항(서술형 등)은 보지 않는다.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

PREFIXES = ("variants", "isomorph")


def run(no: str, data: Path) -> list[str]:
    out = []
    for p in PREFIXES:
        path = Path(data) / f"{p}_{no}.json"
        if path.exists():
            out += check_file(path)
    return out


def check_file(path: Path) -> list[str]:
    obj = json.loads(Path(path).read_text(encoding="utf-8"))
    return [f"{Path(path).name} {where}: {msg}" for where, item in _items(obj, "") for msg in check_item(item)]


def _items(obj: object, where: str) -> Iterator[tuple[str, dict]]:
    if isinstance(obj, dict):
        if isinstance(obj.get("choices"), list) and isinstance((obj.get("explain") or {}).get("wrong"), dict):
            yield (f"{obj['no']}번" if "no" in obj else where.lstrip(".")), obj
        for k, v in obj.items():
            yield from _items(v, f"{where}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _items(v, f"{where}[{i}]")


def check_item(item: dict) -> list[str]:
    n, answer = len(item["choices"]), item.get("answer")
    if not isinstance(answer, int) or not 1 <= answer <= n:
        return [f"정답 값 {answer!r}이(가) 선지 범위(1~{n}) 밖 (정답 값은 1부터 센다)"]
    keys = {int(k) for k in item["explain"]["wrong"] if str(k).isdigit()}
    expected = set(range(1, n + 1)) - {answer}
    out = []
    if answer in keys:
        out.append(f"정답 {answer}번에 오답 풀이가 달림 → 정답 값이 밀렸는지 본다(정답 값은 1부터 센다)")
    if expected - keys:
        out.append(f"오답 풀이가 빠진 번호 {sorted(expected - keys)}")
    return out
