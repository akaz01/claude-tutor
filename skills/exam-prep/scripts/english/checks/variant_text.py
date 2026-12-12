"""변형 지문 바꿔 쓰기 점검: 해설이 옛 지문을 인용하지 않는지(문제), 문장을 실제로 바꿔 썼는지(알림).

사용자 2026-12-12: "문제 형식만 바뀌고 문장은 변형이 하나도 안됬어". 변형은 variants의 rewrite로 문장도 바꿔 쓴다.
바꿔 쓰면 해설·강의가 원본 문장을 그대로 인용한 채 남기 쉽다(12-12 학원 80문항: 인용 50여 곳, Although·accordingly 같은 근거 낱말).

판정 기준(run, 문제)
1. 해설(explain 전부), 서술형 모범 답(subs의 answer), 강의(lecture의 그 문항 글 전부)에서 영어 네 낱말 이상 이어진 덩이가
   원본 문장에는 있는데 바꿔 쓴 지문(rewrite·common_edit를 씌운 글)과 그 문항에 보이는 글
   (선택형: 지문·주어진 글·요약문·선지, 서술형: 물음·빈칸 글·<보기> 낱말·조건)에 없으면 알림.
2. 연결어·근거 낱말(CUES: However, Although, In fact …)을 해설이 짚었는데 원본에만 있고 바꿔 쓴 지문·보이는 글에 없으면 알림.
   빈칸·밑줄로 가린 말은 바꿔 쓴 지문 전체(문항 고침 전)에 남아 있으므로 알림하지 않는다.
알림(notes)
3. 실제로 바뀐 문장(rewrite 가운데 원문과 다른 것)이 지문 문장의 절반이 못 되면 "문장을 바꿔 쓴 곳이 적음"
   (예전 자료는 rewrite가 없어 알림만 하고 멈추지 않는다).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from variants import build, edited, load, load_set, sentence

WORD = r"[A-Za-z][A-Za-z'’-]*"
RUN = re.compile(rf"{WORD}(?:[ ,]+{WORD}){{3,}}")          # 영어 네 낱말 이상 덩이
CUES = ("However", "Although", "Though", "Even though", "In fact", "Indeed", "Instead", "Thus", "Therefore",
        "Consequently", "As a result", "accordingly", "In contrast", "On the other hand", "Similarly", "Likewise",
        "For example", "For instance", "In addition", "Moreover", "Furthermore", "Meanwhile", "Otherwise",
        "whereas", "while", "even if", "even when", "unless", "If anything", "Nevertheless", "Nonetheless")
WINDOW = 4
MIN_SHARE = 0.5                                           # 바꿔 쓴 문장이 이보다 적으면 알림


def _norm(text: str) -> str:
    """견주기 꼴: 따옴표 하나로, 별표·문장 부호는 빈칸으로(인용 조각이 쉼표를 걸쳐도 견줄 수 있게)."""
    text = re.sub(r"[*,;:.!?\"“”()\[\]—–]", " ", text.replace("’", "'"))
    return re.sub(r"\s+", " ", text).strip()


def _has(text: str, phrase: str) -> bool:
    return re.search(rf"(?<![A-Za-z]){re.escape(_norm(phrase))}(?![A-Za-z])", text, re.IGNORECASE) is not None


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _strings(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)
    elif isinstance(obj, str):
        yield obj


ANSWER_KEYS = ("answer", "scoring", "accept", "wrong")   # 서술형 물음에서 학생에게 보이지 않는 칸


def _explanations(item: dict, lecture: dict | None) -> list[tuple[str, str]]:
    """(자리 이름, 글). 해설 전부, 서술형 모범 답, 강의의 그 문항 글 전부."""
    no = item.get("no")
    out = [(f"[{no}] explain", s) for s in _strings(item.get("explain") or {})]
    out += [(f"[{no}] {sub.get('label', '')} answer", sub["answer"]) for sub in item.get("subs", []) if isinstance(sub.get("answer"), str)]
    lec = (lecture or {}).get(str(no))
    out += [(f"lecture [{no}]", s) for s in _strings(lec or {})]
    return out


def _shown(item: dict, p: dict, v: dict) -> str:
    """그 문항에서 학생이 보는 글(이 글에 있는 말을 해설이 인용하는 것은 맞다)."""
    if item.get("kind") == "writing":
        stems = [s for sub in item.get("subs", []) for k, val in sub.items() if k not in ANSWER_KEYS for s in _strings(val)]
        parts = [sentence(p, sub["passage_n"]) for sub in item.get("subs", []) if "passage_n" in sub] + stems
        return _norm(" ".join(parts))
    b = build(item, p, v)
    parts = [*b.get("passage", []), b.get("given", ""), *[str(c) for c in b.get("choices", [])], str(item.get("summary", ""))]
    return _norm(" ".join(parts))


def stale_quotes(where: str, text: str, original: str, variant: str, shown: str) -> list[str]:
    out = []
    for run in RUN.findall(text):
        words = _norm(run).split()
        for k in range(len(words) - WINDOW + 1):          # 네 낱말씩 밀어 가며: 인용 앞뒤에 해설 말이 붙어도 잡는다
            piece = " ".join(words[k:k + WINDOW])
            if _has(original, piece) and not _has(variant, piece) and not _has(shown, piece):
                out.append(f'{where}: 해설이 옛 지문 글 "{piece}"을 인용함(바꿔 쓴 지문에 없음)')
                break
    gone = [c for c in CUES if _has(text, c) and _has(original, c) and not _has(variant, c) and not _has(shown, c)]
    for cue in gone:
        if not any(o != cue and _has(o, cue) for o in gone):     # Even though에 걸렸으면 Though는 다시 알리지 않는다
            out.append(f'{where}: 해설이 짚은 "{cue}"가 바꿔 쓴 지문에 없음(근거 낱말을 새 지문의 말로)')
    return out


def run(no: str, data: Path) -> list[str]:
    path = Path(data) / f"variants_{no}.json"
    if not path.exists():
        return []
    v, _, data_set = load_set(str(path))
    if not v.get("rewrite"):
        return []                                         # 바꿔 쓰지 않은 지문은 인용이 어긋날 일이 없다
    raw = load(v["passage"])["passages"][0]
    p = data_set["passages"][0]
    common = v.get("common_edit", [])
    original = _norm(" ".join(sentence(raw, x["n"]) for x in raw["sentences"]))
    variant = _norm(" ".join(edited(p, x["n"], common) for x in p["sentences"]))
    lecture = _load_json(Path(data) / f"lecture_{no}.json")
    out: list[str] = []
    for item in v.get("items", []):
        shown = _shown(item, p, v)
        for where, text in _explanations(item, lecture):
            out += stale_quotes(f"variants_{no}.json {where}", text, original, variant, shown)
    return list(dict.fromkeys(out))


def notes(no: str, data: Path) -> list[str]:
    path = Path(data) / f"variants_{no}.json"
    if not path.exists():
        return []
    v = load_set(str(path))[0]
    raw = load(v["passage"])["passages"][0]
    total = len(raw["sentences"])
    known = {str(x["n"]): x["n"] for x in raw["sentences"]}
    done = sum(1 for k, t in (v.get("rewrite") or {}).items()
               if str(k) in known and _norm(str(t)) != _norm(sentence(raw, known[str(k)])))   # 원문과 같은 rewrite는 세지 않는다
    if total and done / total < MIN_SHARE:
        return [f"variants_{no}.json: 문장을 바꿔 쓴 곳이 {done}/{total}문장뿐. 변형은 문항 꼴만이 아니라 문장도 rewrite로 바꿔 쓴다"
                "(근거 문장의 열쇠말·어법 묻는 자리·빈칸 근거·연결어는 남긴다)"]
    return []
