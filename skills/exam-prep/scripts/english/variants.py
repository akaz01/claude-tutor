"""변형 문항의 지문 조립과 자료 읽기.

지문은 글을 새로 적지 않고 분석 자료의 문장 번호로 불러와 조각을 바꾼다.
그래서 분석지와 문항의 글이 늘 같고, 고칠 곳은 분석 자료 한 곳이다.
자료: blueprint_*.json(출제 설계표) + variants_*.json(문항)
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

from typeset import Typeset

_base: dict[str, Path | None] = {"folder": None}


def load(name: str) -> dict[str, Any]:
    """자료 파일. 앞서 연 자료의 폴더에서 먼저 찾고(현재 폴더의 같은 이름 파일을 잘못 열지 않게), 없으면 적힌 길에서 찾는다."""
    base = _base["folder"]
    path = base / name if base and (base / name).exists() else Path(name)
    if not path.exists():
        raise SystemExit(f"자료 파일이 없음: {name}" + (f" (찾은 폴더: {base})" if base else ""))
    return json.loads(path.read_text(encoding="utf-8"))


def open_first(name: str) -> dict[str, Any]:
    """명령에 준 자료: 그 폴더가 나머지 자료를 찾는 기준이 된다."""
    _base["folder"] = Path(name).resolve().parent
    return load(str(Path(name).resolve()))


def load_set(variants_file: str) -> tuple[dict, dict, dict]:
    """(문항 자료, 설계표, 지문 자료의 passage)."""
    v = open_first(variants_file)
    return v, load(v["blueprint"]), load(v["passage"])


def typeset_class() -> type:
    """수능 조판(typeset.py)."""
    return star_safe(Typeset)


FOOT_STAR = re.compile(r"(?<=[A-Za-z)])(\*{1,3})(?![A-Za-z*])")
MARK_GAP = re.compile(r'([①-⑤]) (?=<span style="text-decoration)')
LABEL_BLANK = re.compile(r'(\([A-C]\)<span style="display: inline-block[^>]*></span>)')


SOURCE_GRAY = "#4B5363"


SOURCE_PX = 11
SOURCE_FONT = "'Noto Sans KR', 'Malgun Gothic', sans-serif"
SOURCE_LINE = 14                                 # 출처 한 줄 높이
SOURCE_LIFT = 6                                  # 문항 사이 여백 안으로 올려 줄 간격이 벌어지지 않게


SHOW_SOURCE = True                               # 문항 출처 [시험 이름 번호]는 싣는다. 쪽 아래 "출처 한국교육과정평가원"만 뺀다(meta.copyright를 비움)
                                                 # (사용자 2026-11-26 "몇년도 무슨 시험 몇번 문제 이런 출처는 유지. 페이지 맨아래 … 출처:한국교육과정평가원 이거를 빼라고")


def source_tag(text: str) -> str:
    """발문 바로 위, 문항 번호와 왼쪽을 맞춘 작은 출처 [시험 이름 번호]. SHOW_SOURCE가 꺼져 있으면 싣지 않는다."""
    if not SHOW_SOURCE:
        return ""
    return (f'<div style="margin-top: -{SOURCE_LIFT}px; line-height: {SOURCE_LINE}px; font-size: {SOURCE_PX}px; font-weight: 400; '
            f'color: {SOURCE_GRAY}; text-align: left; white-space: nowrap; font-family: {SOURCE_FONT}">[{html.escape(text)}]</div>')


def with_source(stem_html: str, text: str) -> str:
    """발문 위에 출처를 얹는다(한 덩이)."""
    return f"<div>{source_tag(text)}{stem_html}</div>" if SHOW_SOURCE else stem_html


def star_safe(base: type) -> type:
    """영어 낱말 뒤 각주 별표(*, **, ***)를 굵은 표시로 읽지 않는 조판 클래스."""
    class Safe(base):
        def stem(self, item: dict) -> str:
            """발문 바로 위에 출처 [시험 이름 번호]."""
            out = super().stem(item)
            return with_source(out, item["source"]) if item.get("source") else out

        def inline(self, text: str) -> str:
            stars: list[str] = []
            held = FOOT_STAR.sub(lambda m: stars.append(m.group(1)) or "\x01", text)
            out = super().inline(held)
            for s in stars:
                out = out.replace("\x01", s, 1)
            out = MARK_GAP.sub("\\1&#160;", out)                         # 번호와 밑줄 낱말이 줄에서 갈라지지 않게
            return LABEL_BLANK.sub(r'<span style="white-space: nowrap">\1</span>', out)   # (A)와 빈칸도
    return Safe


def sentence(p: dict, n: int) -> str:
    """n번 문장 본문. they 'll 처럼 떨어진 줄임말은 붙인다."""
    chunks = next(s for s in p["sentences"] if s["n"] == n)["chunks"]
    return " ".join(c[0] for c in chunks).replace(" 'll", "'ll")


def edited(p: dict, n: int, edits: list[dict]) -> str:
    """n번 문장에 edit(find → put)을 적용한다. find는 그 문장에 꼭 한 번 나와야 한다."""
    text = sentence(p, n)
    for e in (e for e in edits if e["n"] == n):
        if text.count(e["find"]) != 1:
            raise ValueError(f'{n}번 문장에 "{e["find"]}"가 {text.count(e["find"])}번 나옴(한 번이어야 함)')
        text = text.replace(e["find"], e["put"])
    return text


def ordered_parts(p: dict, spec: dict, edits: list[dict]) -> list[str]:
    """문장 번호 차례대로 글 조각. marks는 문장 뒤 ( ① ), prefix는 문장 앞 ①, extra는 본문에 없는 끼운 문장(무관한 문장)."""
    marks, prefix, extra = spec.get("marks", {}), spec.get("prefix", {}), spec.get("extra", {})
    parts = []
    for n in spec["order"]:
        text = extra[n] if n in extra else edited(p, n, edits)
        lead = f"{prefix[str(n)]} " if str(n) in prefix else ""
        tail = f" ( {marks[str(n)]} )" if str(n) in marks else ""
        parts.append(lead + text + tail)
    return parts


def build(item: dict, p: dict, v: dict) -> dict:
    """문항 자료 → 조판용 꼴(stem, given, passage, choices, footnotes). 각주 표시는 모든 문항에 함께 단다."""
    spec = item.get("build", {})
    edits = [*spec.get("edit", []), *item.get("common_edit", v.get("common_edit", []))]
    out = {"no": item["no"], "stem": item["stem"], "choices": item.get("choices", []),
           "footnotes": item.get("footnotes", v.get("footnotes", []))}
    if "groups" in spec:
        out["passage"] = [f"({label}) " + " ".join(edited(p, n, edits) for n in ns)
                          for label, ns in spec["groups"].items()]
    elif "order" in spec:
        out["passage"] = [" ".join(ordered_parts(p, spec, edits))]
    if spec.get("given"):
        out["given"] = " ".join(edited(p, n, edits) for n in spec["given"])
    if item.get("summary"):
        out["passage"].append(item["summary"])
    return out


def row_of(item: dict, blueprint: dict) -> dict:
    return next(r for r in blueprint["rows"] if r["id"] == item["row"])

