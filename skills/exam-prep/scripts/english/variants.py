"""변형 문항의 지문 조립과 자료 읽기.

지문은 글을 새로 적지 않고 분석 자료의 문장 번호로 불러와 조각을 바꾼다.
문장을 바꿔 쓸 때는 variants의 rewrite {문장 번호: 새 문장}에 적는다(rewritten).
바꿔 쓰지 않은 문장은 분석지와 글이 같고 고칠 곳은 분석 자료 한 곳이다. 바꿔 쓴 문장은 rewrite 한 곳에서 고친다.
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
    """(문항 자료, 설계표, 지문 자료의 passage). 지문은 rewrite(바꿔 쓴 문장)를 씌운 것."""
    v = open_first(variants_file)
    return v, load(v["blueprint"]), rewritten(load(v["passage"]), v.get("rewrite") or {})


def rewritten(data: dict, rewrite: dict) -> dict:
    """변형 지문: rewrite {문장 번호: 바꿔 쓴 문장}을 첫 지문에 씌운 사본(원본 자료는 그대로).
    변형은 문항 꼴만 바꾸지 않고 문장도 바꿔 쓴다(사용자 2026-12-12 "문제 형식만 바뀌고 문장은 변형이 하나도 안됬어").
    문항의 edit·common_edit·marks는 바꿔 쓴 문장 위에서 찾는다. 바꿔 쓴 문장의 분석(해석·문법 줄)은 원본 것이므로 뜻은 바꾸지 않는다."""
    if not rewrite:
        return data
    if not isinstance(rewrite, dict):
        raise SystemExit(f"rewrite는 {{문장 번호: 새 문장}} 꼴이어야 함: {type(rewrite).__name__}")
    first = data["passages"][0]
    known = {str(s["n"]) for s in first["sentences"]}
    unknown = sorted(k for k in rewrite if str(k) not in known)
    if unknown:
        raise SystemExit(f"rewrite에 지문에 없는 문장 번호: {', '.join(unknown)}")
    empty = sorted(k for k, t in rewrite.items() if not str(t).strip())
    if empty:
        raise SystemExit(f"rewrite의 빈 문장: {', '.join(empty)}")
    new = {str(k): str(t).strip() for k, t in rewrite.items()}
    sentences = [{**x, "chunks": [[new[str(x["n"])], ""]], "rewritten": True} if str(x["n"]) in new else x
                 for x in first["sentences"]]
    return {**data, "passages": [{**first, "sentences": sentences, "original": first}, *data["passages"][1:]]}


def original_of(p: dict) -> dict:
    """바꿔 쓰기 전 지문. 출제 유형 등급(type_basis.judge)은 분석지·실전예상과 같게 원본 글로 매긴다(12-12 코드 리뷰)."""
    return p.get("original", p)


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

