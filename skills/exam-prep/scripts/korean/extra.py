"""보충 자료(수능형 차례에만 쓰는 자료)의 검사와 표 찾기.

보충 자료는 지문 id마다: stages, facts, points, wrong, keep_aid, blank, ox, check_table(tables의 번호) 또는 check_title(원자료 표 제목),
(선택) tables, uses, relation, tidy, tidy_rows, notes, skip_signs, causes, aid_from.
"""
from __future__ import annotations

import re

MIN_STAGES = ("풀기", "본문", "문항", "확인")
COMMON = {"있음", "없음", "하는", "하고", "하지", "한다", "있는", "있다", "것이", "것을", "까지", "에서", "으로", "이다", "말한", "나타", "책임", "표현",
          "의견", "거울", "유리", "화자", "영화", "영화관", "작은", "글쓴", "이는", "글은", "위해"}


def pairs_of(p: dict) -> list[dict]:
    pair = p["overview"]["pair"]
    return pair if isinstance(pair, list) else [pair]


def find(p: dict, title: str) -> dict:
    """원자료의 표·도식을 제목으로 찾는다."""
    for t in [*pairs_of(p), *p["depth"]]:
        if t["title"] == title:
            return t
    raise ValueError(f'{p["id"]}: 원자료에 없는 표 "{title}"')


def check_source(p: dict, x: dict) -> dict:
    """확인 쪽에 다시 쓰는 표."""
    return x["tables"][x["check_table"]] if "check_table" in x else find(p, x["check_title"])


def stems(text: str) -> set[str]:
    """낱말마다 앞 두 글자(조사와 어미를 뺀 견줌)."""
    return {w[:2] for w in re.findall(r"[가-힣]{2,}", re.sub(r"\(\d+번 [①-⑤]\)", "", text))} - {c[:2] for c in COMMON}


def is_close(a: str, b: str) -> bool:
    """두 글이 같은 내용을 말하는 듯한가: 낱말이 둘 이상, 짧은 쪽의 절반 넘게 겹침."""
    one, two = stems(a), stems(b)
    both = len(one & two)
    return both >= 2 and both * 2 > min(len(one), len(two))


def clues(p: dict, x: dict) -> list[str]:
    """확인 쪽에서 서로 답을 알려 주는 곳(낱말이 많이 겹치는 곳)."""
    t, blank = check_source(p, x), {tuple(b) for b in x["blank"]}
    cells = [((r, c), v) for r, row in enumerate(t["rows"]) for c, v in enumerate(row) if c]
    out = [f"○× {k}번과 표 {at}: {q} / {v}" for k, (q, _) in enumerate(x["ox"], 1) for at, v in cells if is_close(q, v)]
    out += [f"표의 빈칸 {a}와 드러난 칸 {b}: {u} / {v}" for a, u in cells if a in blank for b, v in cells if b not in blank and is_close(u, v)]
    return out + [f"○× {j}번과 {k}번: {a} / {b}" for j, (a, _) in enumerate(x["ox"], 1) for k, (b, _) in enumerate(x["ox"], 1)
                  if j < k and is_close(a, b) and len(stems(a) & stems(b)) > 3]


def check_wrong(p: dict, x: dict) -> list[str]:
    qs = {str(q["no"]): q for q in p["questions"]}
    bad = [f"wrong: 없는 문항 {no}" for no in x["wrong"] if no not in qs]
    for no, marks in x["wrong"].items():
        for k, words in marks.items() if no in qs else ():
            c = qs[no]["choices"][int(k) - 1] if k in "12345" and len(k) == 1 else None
            if c is None:
                bad.append(f"wrong {no}번: 없는 선지 {k}")
            elif c["ok"] and words:
                bad.append(f"wrong {no}번 {k}: 맞는 선지에 틀린 말을 적음")
            else:
                bad += [f"wrong {no}번 {k}: 선지에 없는 말 {w}" for w in ([words] if isinstance(words, str) else words) if w not in c.get("view", c["text"])]
    for no, q in qs.items():
        missing = [k for k, c in enumerate(q["choices"], 1) if not c["ok"] and str(k) not in x["wrong"].get(no, {})]
        bad += [f"wrong {no}번: 틀린 말을 적지 않은 선지 {missing}"] if missing else []
    return bad


def check_names(p: dict, x: dict) -> list[str]:
    """보충 자료가 가리키는 문단·표·문항·핵심 정리 이름이 원자료에 있는지."""
    names = {para.get("name", "") for para in p["paragraphs"]}
    titles = {t["title"] for t in [*pairs_of(p), *p["depth"]]}
    tables = {t["title"] for t in [*pairs_of(p), *p["depth"]] if not t.get("kind")}
    facts, nos = {k for k, _ in p["overview"]["facts"]}, {q["no"]: q for q in p["questions"]}
    bad = [f"facts: 없는 이름 {k}" for k in x["facts"] if k not in facts]
    for key in ("notes", "skip_signs"):
        bad += [f"{key}: 없는 문단 {n}" for n in x.get(key, []) if n not in names]
    for name, more in x.get("notes", {}).items():
        known = {str(n["n"]) for para in p["paragraphs"] if para.get("name") == name for n in para["notes"]}
        bad += [f"notes {name}: 없는 번호 {n}" for n in more if n not in known]
    if x.get("causes"):
        rows = next((t["rows"] for t in p["depth"] if t["title"] == "사건의 까닭"), None)
        if rows is None:
            bad.append("causes: 원자료에 '사건의 까닭' 표가 없음")
        else:
            scenes = x["causes"] if isinstance(x["causes"], list) else [r[0] for r in rows]
            bad += [f"causes: 없는 장면 {s}" for s in scenes if s not in names]
            bad += [f"causes: 장면 {len(scenes)}개, 까닭 {len(rows)}개"] if len(scenes) != len(rows) else []
    bad += [f"{key}: 없는 표 {t}" for key in ("uses", "tidy") for t in x.get(key, []) if t not in titles]
    for t, keep in x.get("tidy_rows", {}).items():
        n = len(find(p, t)["rows"]) if t in tables else 0
        bad += [f"tidy_rows {t}: 없는 줄 {k}" for k in keep if not 0 <= k < n]
    bad += [f"aid_from {no}번: 표가 아니거나 없음 {t}" for no, ts in x.get("aid_from", {}).items() for t in ts if t not in tables]
    bad += [f"keep_aid: 풀이 표가 없는 문항 {no}" for no in x["keep_aid"] if not nos.get(no, {}).get("aid")]
    if x.get("relation") and not any(t.get("kind") == "relation" for t in pairs_of(p)):
        bad.append("relation: 원자료에 관계도가 없음")
    return bad


def check_review(p: dict, x: dict) -> list[str]:
    """확인 쪽: 표와 빈칸 자리, ○× 꼴, 서로 답을 알려 주는 곳."""
    try:
        t = check_source(p, x)
    except (KeyError, IndexError, ValueError) as e:
        return [f"확인 쪽의 표를 찾지 못함: {e}"]
    size = [len(r) for r in t["rows"]]
    bad = [f"blank: 없는 자리 {b}" for b in x["blank"] if not (0 <= b[0] < len(size) and 1 <= b[1] < size[b[0]])]
    bad += ["blank: 빈칸이 없음"] if not x["blank"] else []
    bad += [f"ox {k}번: 답은 ○ 또는 ×로 시작" for k, (_, a) in enumerate(x["ox"], 1) if a[:1] not in "○×"]
    marks = [a[:1] for _, a in x["ox"]]
    bad += ["ox: ○와 ×가 모두 있어야 함"] if len(set(marks)) < 2 else []
    return bad or clues(p, x)


def check_extra(p: dict, x: dict) -> list[str]:
    need = [k for k in ("stages", "facts", "points", "wrong", "keep_aid", "blank", "ox") if k not in x]
    if need:
        return [f"빠진 칸 {need}"]
    bad = [f"stages: '{s}' 단계가 없음" for s in (*MIN_STAGES, *(["정리"] if x.get("tidy") else [])) if s not in x["stages"]]
    return [*bad, *check_names(p, x), *check_wrong(p, x), *check_review(p, x)]
