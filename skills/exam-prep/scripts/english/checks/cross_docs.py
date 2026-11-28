"""문서 사이 겹침: 같은 지문을 변형문제·실전예상 회끼리 같은 유형으로 같은 문장을 묻는지 본다.

까닭(검토에서 나온 오류, 11-26): 실전예상 1회 6번이 36번 변형 빈칸과, 1회 10번이 22번 변형 서술형과 같은 곳을 같은 방식으로
물었다. 문서가 달라 같은 쪽 검사도 검토 범위도 아니었다. 학생이 변형을 풀고 나면 실전예상 문항은 시험 구실을 못 한다.
판정 기준
- 묻는 문장: 선택형은 build.edit의 문장 번호(밑줄·빈칸·바꾼 곳), 서술형은 물음의 passage_n.
- 같은 지문에서 같은 유형(서술형끼리 포함)이고 묻는 문장이 겹치면 알린다.
- 선택형에서 한쪽이라도 묻는 문장이 없으면(주제·요약처럼 글 전체) 같은 유형만으로 알린다. 서술형은 문장이 겹칠 때만.
- 동형문제는 새로 쓴 글이라 보지 않는다.
"""
from __future__ import annotations

import json
from pathlib import Path

from _data import first_no

WRITING = "서술형"


def asked(item: dict) -> set[int]:
    edits = {e["n"] for e in item.get("build", {}).get("edit", []) if "*" not in e.get("put", "")}   # 각주 표시는 묻는 곳이 아님
    return edits | {s["passage_n"] for s in item.get("subs", []) if s.get("passage_n")}


def entries(no: str, data: Path) -> list[tuple[str, str, set[int]]]:
    """(문서 이름, 유형, 묻는 문장)."""
    out = []
    v, b = data / f"variants_{no}.json", data / f"blueprint_{no}.json"
    if v.exists() and b.exists():
        rows = {r["id"]: r["type"] for r in json.loads(b.read_text(encoding="utf-8"))["rows"]}
        for it in json.loads(v.read_text(encoding="utf-8"))["items"]:
            kind = WRITING if it.get("kind") == "writing" else rows.get(it.get("row"), "")
            out.append((f"변형 {it['no']}번", kind, asked(it)))
    for m in sorted(data.glob("mock_*.json")):
        for it in json.loads(m.read_text(encoding="utf-8"))["items"]:
            if it.get("passage") and first_no(data / it["passage"]) == str(no):     # 생성기처럼 그 파일의 첫 지문
                kind = WRITING if it.get("subs") else it.get("type", "")
                out.append((f"{m.stem.replace('mock_', '실전예상 ')}회 {it['no']}번", kind, asked(it)))
    return out


def run(no: str, data: Path) -> list[str]:
    items = entries(no, Path(data))
    out = []
    for i, (a, kind_a, sa) in enumerate(items):
        for b, kind_b, sb in items[i + 1:]:
            if kind_a != kind_b or a.split()[0] == b.split()[0] == "변형":
                continue
            same = sa & sb
            whole = kind_a != WRITING and (not sa or not sb)
            if same or whole:
                where = f"문장 {sorted(same)}" if same else "글 전체"
                out.append(f"{a} · {b}: 같은 유형({kind_a})으로 같은 곳({where})을 물음 → 한쪽 유형이나 묻는 문장을 바꾼다")
    return out
