"""조사 받침 맞춤: 지문 NN의 모든 자료 json에서 앞 음절 받침과 맞지 않는 조사를 찾는다.

판정 기준
- 한글 덩어리(공백·문장부호·영어로 끊긴 한글 연속) 끝이 조사이고, 그 뒤가 공백·문장부호·끝일 때만 본다.
  덩어리가 조사 하나뿐이면(앞이 영어·숫자·괄호: "DNA는", "(외피)을") 건너뛴다.
- 받침 있음 뒤: 을 은 이 과 으로 / 받침 없음 뒤: 를 는 가 와 로. ㄹ 받침 뒤는 '로'(으로 ×).
- 이라·이며·이나·이랑은 받침 없음 뒤에도 쓰이므로(서술격 '이') 짧은 꼴 라·며·나·랑이 받침 뒤에 올 때만 본다.
- 헛알림 줄이기
  · 낱말 끝이 조사처럼 보이는 낱말 목록(마을, 가을, 평가, 효과, 사이, 경로 …)은 건너뛴다.
  · '는'·'나'는 동사 줄기에도 붙으므로(있는, 먹는, 없나) 동사 줄기 음절 뒤는 건너뛴다.
    ㅇ·ㄹ·ㅋ 받침은 동사 줄기 끝이 되지 않아 늘 본다(환경는, 물는).
  · '가' 앞 음절이 ㄴ 받침이면 묻는 말 끝(-인가, -는가, -한가)이라 건너뛴다.
  · '을' 뒤에 수·때·것 같은 의존 명사가 오면 동사의 관형형(이을 수)이라 건너뛴다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from _data import passage_sources

PREFIXES = ("digest", "workbook", "isomorph", "blueprint", "variants", "lecture")   # 지문 자료 밖의 <접두어>_<번호>.json
TOKEN = re.compile(r"[가-힣]+(?=[\s,.!?;:)\]}'\"’”·/…~\-–]|$)")
BOUND_NOUNS = ("수", "때", "것", "거", "줄", "만큼", "뿐", "듯", "터", "즈음", "무렵", "테")
RIEUL, NIEUN = 8, 4

# 받침 번호(0~27)별로 동사 줄기가 되는 음절. None이면 그 받침 음절은 모두 동사 줄기로 본다.
VERB_STEMS = {
    1: set("먹막속죽썩식익적녹박묵찍"), 2: None, 4: set("안신"), 5: None, 6: None, 7: None,
    9: None, 10: None, 11: None, 13: None, 14: None, 15: None, 16: set("감넘숨품삼담남참심잠뿜금듬"),
    17: set("잡씹굽접뽑줍눕돕입꼽"), 18: None, 19: set("웃벗빗솟씻잇낫긋붓젓짓앗"), 20: None, 22: None,
    23: set("좇쫓"), 25: set("붙뱉맡"), 26: set("덮엎짚갚"), 27: None,
}
NOUN_LOOKALIKES = set("몫닭흙삶값낮빚젖밖")

# 낱말 끝이 조사처럼 보이는 낱말(덩어리 끝이 이것이면 건너뜀)
WORD_ENDINGS = {
    "을": ("가을", "마을", "고을", "노을", "나을", "지을", "이을", "부을", "그을", "저을", "모을"),
    "은": ("나은", "지은", "이은", "부은", "그은", "저은", "모은"),
    "이": ("차이", "사이", "아이", "나이", "오이", "누이", "가까이", "기꺼이", "새로이", "외로이", "괴로이",
          "자유로이", "번거로이", "날카로이", "하와이", "타이", "마이", "보이", "쓰이", "모이"),
    "가": ("평가", "증가", "참가", "국가", "작가", "물가", "정가", "특가", "강가", "길가", "창가", "냇가",
          "바닷가", "입가", "등가", "상가", "곡가", "악가", "술가", "축가", "설가", "업가", "험가", "동가",
          "략가", "명가", "출가"),
    "과": ("효과", "사과", "교과", "부과", "초과", "치과", "외과", "내과", "이과", "소아과"),
    "로": ("경로", "통로", "진로", "항로", "선로", "원로", "공로", "행로"),
    "라": ("신라", "한라"),
}
FIX = {"을": "를", "를": "을", "은": "는", "는": "은", "이": "가", "가": "이", "과": "와", "와": "과",
       "으로": "로", "로": "으로", "라": "이라", "며": "이며", "나": "이나", "랑": "이랑"}


def run(no: str, data: Path) -> list[str]:
    problems: list[str] = []
    for label, obj in _sources(no, Path(data)):
        for path, text in _strings(obj, ""):
            problems += [f"{label} {path.lstrip('.')}: {msg}" for msg in check_text(text)]
    return problems


def _sources(no: str, data: Path):
    """(파일 이름, 검사할 json 조각). 지문 자료는 내용으로 찾는다(_data): 그 지문 하나만 든 파일은 통째로 먼저,
    여러 지문 파일(합본)은 그 지문만 끝에."""
    whole, parts = passage_sources(no, data)
    yield from whole
    for prefix in PREFIXES:
        path = data / f"{prefix}_{no}.json"
        if path.exists() and not _is_combined(_load(path)):
            yield path.name, _load(path)
    yield from parts


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _is_combined(obj) -> bool:
    return isinstance(obj, dict) and isinstance(obj.get("passages"), list) and len(obj["passages"]) > 1


def _strings(obj, path: str):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(v, f"{path}[{k}]" if str(k).isdigit() else f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        yield path, obj


def check_text(text: str) -> list[str]:
    """글 한 줄에서 받침과 맞지 않는 조사를 찾아 설명 문장 목록으로 낸다."""
    found = []
    for m in TOKEN.finditer(text):
        josa = _bad_josa(m.group(), text[m.end():])
        if josa:
            token = m.group()
            stem = token[: -len(josa)]
            snippet = text[max(0, m.start() - 8): m.end() + 4].replace("\n", " ")
            found.append(f"'{token}' 받침과 조사가 맞지 않음 (→ '{stem}{FIX[josa]}'?) … {snippet} …")
    return found


def _bad_josa(token: str, rest: str) -> str | None:
    """덩어리 끝 조사가 앞 받침과 어긋나면 그 조사를, 아니면 None."""
    if token.endswith("으로") and len(token) > 2:
        josa = "으로"
    else:
        josa = token[-1]
    if josa not in FIX or len(token) <= len(josa):
        return None
    prev = token[-len(josa) - 1]
    if token.endswith(WORD_ENDINGS.get(josa, ())):
        return None
    return josa if _mismatch(josa, prev, rest) else None


def _jong(ch: str) -> int:
    return (ord(ch) - 0xAC00) % 28


def _mismatch(josa: str, prev: str, rest: str) -> bool:
    j = _jong(prev)
    if josa == "을":
        return j == 0 and not _bound_noun_follows(rest)
    if josa in ("은", "이", "과"):
        return j == 0
    if josa in ("를", "와", "랑"):
        return j != 0
    if josa in ("는", "나"):
        return j != 0 and not _verb_stem(prev)
    if josa == "가":
        return j not in (0, NIEUN)
    if josa == "으로":
        return j in (0, RIEUL)
    return j not in (0, RIEUL)  # 로, 라, 며


def _verb_stem(ch: str) -> bool:
    j = _jong(ch)
    if j not in VERB_STEMS or ch in NOUN_LOOKALIKES:
        return False
    stems = VERB_STEMS[j]
    return stems is None or ch in stems


def _bound_noun_follows(rest: str) -> bool:
    """'을' 뒤 낱말이 의존 명사(조사 하나까지 붙은 꼴 포함)인지."""
    if not rest[:1].isspace():
        return False
    word = re.sub(r"[^가-힣].*$", "", rest.lstrip())
    return any(word.startswith(n) and len(word) <= len(n) + 1 for n in BOUND_NOUNS)
