"""출제 포인트 판정: 유형마다 '강함 / 가능 / 기본 / 근거 부족'과 그 근거를 낸다.

근거는 세 겹이다.
  1. 성취기준: 2022 개정 영어Ⅱ(shared/curriculum/2022/high/h024.md) — 그 유형이 무엇을 평가하는지
  2. 지문 근거: 이 지문에서 그 유형을 만들 수 있는 자리(문장 번호)
  3. 기출 통계: data/cue_model.json — 2022~2026 시행 수능·모평·학평 독해 1,376지문에서
     그 유형으로 실제 나온 지문이 이 단서를 가진 비율. 전체 평균보다 LIFT배 이상 많을 때만 근거로 보인다.
검증(type-basis/stats.md): 장르로 갈리는 유형(심경·목적)은 단서로 잘 맞고(상위 3개 적중 86~93%),
설명문 안의 어법·어휘·무관·함축은 겉 단서로 거의 구별되지 않는다(7~16%). 그래서 이 넷은 '기본'(설명문이면
늘 낼 수 있음)으로 두고, 나머지는 '이 지문에 그 유형을 만들 자리가 있는가'를 주된 근거로 쓴다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

MODEL = json.loads((Path(__file__).resolve().parent / "data" / "cue_model.json").read_text(encoding="utf-8"))
STD = {
    "목적": "[12영Ⅱ-01-03] 필자의 의도·목적 추론", "심경·분위기": "[12영Ⅱ-01-03] 인물의 심정 추론",
    "주장": "[12영Ⅱ-01-02] 주제·요지 파악", "함축 의미": "[12영Ⅱ-01-05] 함축된 의미 추론",
    "요지·주제·제목": "[12영Ⅱ-01-02] 주제·요지 파악", "세부 내용": "[12영Ⅱ-01-01] 세부 정보 파악",
    "어법": "교육과정 언어 재료(문법)", "어휘": "교육과정 언어 재료(어휘)",
    "빈칸": "[12영Ⅱ-01-05] 함축 의미 · [01-04] 논리적 관계", "무관한 문장": "[12영Ⅱ-01-06] 전개 방식·구조",
    "순서": "[12영Ⅱ-01-04] 논리적 관계 · [01-06] 구조", "문장 삽입": "[12영Ⅱ-01-04] 논리적 관계 · [01-06] 구조",
    "요약": "[12영Ⅱ-02-04] 읽은 내용 요약", "지칭": "[12영Ⅱ-01-04] 논리적 관계", "서술형": "[12영Ⅱ-02-04] 요약·재구성",
}
MODEL_GROUP = {"요지·주제·제목": "대의", "순서": "순서", "문장 삽입": "삽입", "빈칸": "빈칸", "요약": "요약", "어법": "어법",
               "어휘": "어휘", "무관한 문장": "무관", "주장": "주장", "목적": "목적", "심경·분위기": "심경", "함축 의미": "함축"}
ORIGINAL = {"주제": "요지·주제·제목", "요지": "요지·주제·제목", "제목": "요지·주제·제목", "빈칸": "빈칸", "순서": "순서",
            "삽입": "문장 삽입", "요약": "요약", "어법": "어법", "어휘": "어휘", "무관": "무관한 문장", "주장": "주장",
            "목적": "목적", "심경": "심경·분위기", "함축": "함축 의미"}
LINK_START = re.compile(r"^(And|But|However|In other words|For example|For instance|To give an example|In some cases|Thus|"
                        r"Therefore|As a result|Moreover|Furthermore|Similarly|Instead(?! of)|In contrast|That is|In short|Also|"
                        r"Yet|So|\w+, however)\b")
REFER_WORDS = re.compile(r"\b(it|this|these|that|those|they|their|its|them|such)\b", re.I)
# 문장 첫머리에서 앞 문장을 가리키는 말. that은 접속사(demonstrate that ~)와 가르려고 맨 앞이나 전치사 뒤에 올 때만 센다.
REFER_START = re.compile(r"\b(it|this|these|they|their|its|them|such|those(?! who))\b"
                         r"|(?:^|\b(?:of|in|at|for|with|from|to) )that\b", re.I)
# 가주어·강조 구문의 it(it may be easier to ~, it is the school which ~)은 앞 문장을 가리키지 않는다.
EMPTY_IT = re.compile(r"\bit (?:is|was|may be|might be|would be|can be)\b[^.;:]{0,40}?\b(?:to|that|which)\b", re.I)
# 필자의 당위: 명사 need(the need to sleep)와 의문사절 안의 should(what a man should learn)는 뺀다.
CLAIM = re.compile(r"(?<!the )(?<!a )(?<!no )\bneed to\b|\bshould\b|\bit is (?:important|essential|crucial)\b")
ASKED_SHOULD = re.compile(r"\b(?:what|how|who|which|whether|when|where)\b(?: \w+){1,3} should\b")
LINK_WORDS = 4                     # 문장 앞 몇 낱말 안에서 가리키는 말을 찾을지
HEAD_WORD = re.compile(r"[A-Za-z][A-Za-z '\-]*[A-Za-z]")
CUE_PATTERNS = {
    "contrast": r"\b(however|but|yet|instead|in contrast|on the other hand|nevertheless|rather|unlike|although|though|while)\b",
    "example": r"\b(for example|for instance|such as)\b",
    "addition": r"\b(moreover|furthermore|in addition|besides|similarly|likewise|also)\b",
    "restate": r"\b(in other words|that is|in short|in sum|ultimately)\b",
    "claim": r"\b(should|need to|it is important|it is essential|it is crucial)\b"}
LEVEL_ORDER = {"강함": 0, "가능": 1, "기본": 2, "근거 부족": 3}
LIFT = 1.2                         # 기출 비율이 전체 평균의 이 배수 이상일 때만 통계를 근거로 보인다
BASIC_NOTE = "설명문이면 어느 지문에서나"


def sentence_texts(p: dict) -> list[str]:
    return [" ".join(c[0] for c in s["chunks"]) for s in p["sentences"]]


def stat_note(group: str, present: list[str]) -> str:
    """이 지문에 있는 단서 중, 그 유형의 기출 지문에 평균보다 뚜렷이 많은 것만."""
    rate, overall, names = MODEL["rate"].get(group, {}), MODEL["overall"], MODEL["cue_names"]
    parts = [f"{names[c]} {rate[c]:.0%}(전체 {overall[c]:.0%})" for c in present
             if c in rate and overall.get(c) and rate[c] >= LIFT * overall[c]]
    return f"기출 {group} 지문 중 " + ", ".join(parts) if parts else ""


def fmt(ns: list[int]) -> str:
    """[3, 4, 5, 7] → '3~5, 7번째 문장' (이어진 번호는 묶어 표 칸에서 줄이 길어지지 않게)."""
    runs: list[list[int]] = []
    for n in sorted(ns):
        if runs and n == runs[-1][-1] + 1:
            runs[-1].append(n)
        else:
            runs.append([n])
    return ", ".join(f"{r[0]}~{r[-1]}" if len(r) > 2 else ", ".join(map(str, r)) for r in runs) + "번째 문장" if ns else ""


def links_back(s: dict, text: str) -> bool:
    """앞 문장을 이어받는 문장인가: 연결어로 시작 / 첫머리에 가리키는 말 / 분석지에 삽입·순서 자리로 표시."""
    if s["n"] == 1:
        return False
    head = EMPTY_IT.sub("", text) if EMPTY_IT.search(" ".join(text.split()[:LINK_WORDS * 4])) else text
    return bool(LINK_START.match(text) or REFER_START.search(" ".join(head.split()[:LINK_WORDS]))
                or {"순서", "문장 삽입"} & set(s["tags"]))


def has_claim(low: str) -> bool:
    return bool(CLAIM.search(ASKED_SHOULD.sub("", low)))


def passage_facts(p: dict) -> dict:
    sents = sentence_texts(p)
    text = " ".join(sents)
    low = text.lower()

    def nums(pred) -> list[int]:
        return [s["n"] for s, t in zip(p["sentences"], sents) if pred(s, t)]

    def head(v: str) -> str:
        m = HEAD_WORD.match(v)
        return m.group(0) if m else v
    return {
        "text": text, "words": len(low.split()),
        "present": [c for c, pat in CUE_PATTERNS.items() if re.search(pat, low)],
        "topic": nums(lambda s, t: "주제문" in s["tags"]),
        "links": nums(links_back),
        "order_tags": nums(lambda s, t: "순서" in s["tags"]),
        "refers": len(REFER_WORDS.findall(text)),
        "refer_tags": nums(lambda s, t: "지칭" in s["tags"]),
        "claim": has_claim(low),
        "grammar_n": sum(len(s["grammar"]) for s in p["sentences"]),
        "antonyms": [head(v) for s in p["sentences"] for v in s["vocab"] if "↔" in v],
        "writing": nums(lambda s, t: bool(s["writing"])),
        "first_person": len(re.findall(r"\b(I|my|me|we|our|us)\b", text)),
        "past_ratio": len(re.findall(r"\b(was|were|had|did|\w+ed)\b", low)) / max(1, len(low.split())),
    }


def rules(f: dict) -> dict[str, tuple[str, str]]:
    """강함 = 이 지문에 그 유형을 만들 자리가 뚜렷함, 가능 = 자리는 있으나 약함,
    기본 = 설명문이면 늘 낼 수 있는 유형, 근거 부족 = 글의 갈래나 자리가 맞지 않음."""
    topic, links = f["topic"], f["links"]
    order_level = "강함" if len(links) >= 3 else "가능" if len(links) == 2 or f["order_tags"] else "근거 부족"
    insert_level = "강함" if len(links) >= 3 else "가능" if links else "근거 부족"      # 삽입은 빼낼 문장 하나면 만들 수 있다
    return {
        "요지·주제·제목": ("강함", f"{fmt(topic)} 문장이 주제문") if topic else ("가능", "주제문 표시 없음 — 글 전체 흐름으로 출제"),
        "빈칸": ("강함", f"{fmt(topic)} 주제문의 핵심어를 비울 수 있음") if topic else ("가능", "핵심어 반복 문장"),
        "요약": ("강함", f"{fmt(topic)} 주제문과 뒷받침 → 요약문 두 칸") if topic else ("가능", "주제문 표시 없음"),
        "순서": (order_level, f"연결어·지시어로 시작하는 문장 {len(links)}개({fmt(links) or '없음'})"),
        "문장 삽입": (insert_level,f"빼내도 자리가 드러나는 문장 {fmt(links) or '없음'}"),
        "서술형": ("강함" if len(f["writing"]) >= 2 else "가능" if f["writing"] else "근거 부족",
                f"영작·배열·요약에 쓸 구문 {fmt(f['writing']) or '없음'}"),
        "지칭": ("가능" if f["refers"] >= 5 or f["refer_tags"] else "근거 부족",
               f"가리키는 말(it·this·these·their 등) {f['refers']}회"),
        "주장": ("가능", "당위 표현(should·need to 등)이 있음") if f["claim"]
        else ("근거 부족", "당위 표현 없음 — 필자 주장 글이 아님"),
        "어법": ("기본", f"문법 포인트 {f['grammar_n']}곳 · {BASIC_NOTE}"),
        "어휘": ("기본", (f"반의어로 바꿀 낱말 {', '.join(f['antonyms'])} · " if f["antonyms"] else "") + BASIC_NOTE),
        "무관한 문장": ("기본", BASIC_NOTE),
        "세부 내용": ("기본", "예시의 사실 정보로 일치·불일치 선지를 만들 수 있음"),
        "목적": ("가능", f"1인칭 {f['first_person']}회") if f["first_person"] >= 2 and "Dear" in f["text"]
        else ("근거 부족", "편지·안내 글이 아님"),
        "심경·분위기": ("가능", "이야기 글") if f["past_ratio"] >= 0.06
        else ("근거 부족", f"이야기 글이 아님(과거형 비율 {f['past_ratio']:.0%})"),
        "함축 의미": ("근거 부족", "밑줄 칠 비유 표현이 뚜렷하지 않음"),
    }


OFFICIAL = json.loads((Path(__file__).resolve().parent / "data" / "type_by_standard.json").read_text(encoding="utf-8"))["types"]
OFFICIAL_MIN = 4      # 교육청 표준화 예시(공통영어 152문항)에서 이만큼 이상 쓰인 유형 = 학교 공통 문항 틀
RULE_REQUIRED = {"서술형": "시·도 규정상 서·논술형 일정 비율 필수(예: 경기 학기 성적의 30% 이상)"}


def official_note(name: str) -> tuple[int, str]:
    """(교육청 예시 문항 수, '01-02 ×10 · 02-04 ×2' 꼴의 성취기준 요약)."""
    entry = OFFICIAL.get(name)
    if not entry:
        return 0, ""
    merged: dict[str, int] = {}
    for code, n in entry["standards"].items():
        if code:
            key = code.split("-", 1)[1]                     # 10공영1-01-02 → 01-02 (공통영어1·2 합침)
            merged[key] = merged.get(key, 0) + n
    top = sorted(merged.items(), key=lambda kv: -kv[1])[:3]
    return entry["count"], " · ".join(f"{k} ×{v}" for k, v in top)


def is_common(name: str, level: str, official_n: int) -> bool:
    """공통 대비 = 어느 학교든 대비할 것: 지문에 자리가 있고(강함·기본) 교육청 예시가 그 틀을 쓰거나, 규정상 필수."""
    if level == "근거 부족":
        return False
    if name in RULE_REQUIRED:
        return True
    return level in ("강함", "기본") and official_n >= OFFICIAL_MIN


GRADES = ("A", "B", "C", "D")


def grade_of(row: dict) -> str:
    """판정 한 줄의 출제 등급. A 지문 자리 뚜렷 + 학교 빈출, B 어느 설명문에나, C 자리는 있으나 드묾, D 가능성 낮음."""
    if row["level"] == "근거 부족":
        return "D"
    if not row["common"]:
        return "C"
    return "B" if row["level"] == "기본" else "A"


def judge(p: dict) -> list[dict]:
    """[{type, level, where, std, stat, official_n, official, rule, common}] — 공통 대비 → 강함 → … 순."""
    f = passage_facts(p)
    original = ORIGINAL.get(p["type"])
    rows = []
    for name, (level, where) in rules(f).items():
        if name == original:
            level, where = "강함", f"원래 출제 유형 · {where}"
        group = MODEL_GROUP.get(name)
        official_n, official = official_note(name)
        rows.append({"type": name, "level": level, "where": where, "std": STD[name],
                     "stat": stat_note(group, f["present"]) if group and level in ("강함", "가능") else "",
                     "official_n": official_n, "official": official, "rule": RULE_REQUIRED.get(name, ""),
                     "common": is_common(name, level, official_n)})
    return sorted(rows, key=lambda r: (not r["common"], LEVEL_ORDER[r["level"]], r["type"] != original))
