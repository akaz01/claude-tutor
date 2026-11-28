"""강의 인용 대조: 강의(lecture)가 옮겨 적은 선지와 정답 번호가 실제 문항과 같은지 본다.

짝: variants_NN.json items[i] ↔ lecture_NN.json["<no>"], isomorph_NN.json items[i] ↔ 그 항목의 lecture.

판정 기준
1. 선지 표: lecture choices[i][0](앞 번호 기호는 뗌)이 문항 선지 i와 같은 글자(영어끼리, 우리말끼리)인데 다르면 알림.
   영어 선지에 우리말 풀이가 붙은 칸은 풀이이므로 대조하지 않는다.
   어법·어휘 문항은 선지가 ①~⑤뿐이라 build.edit의 "①__낱말__"을 그 선지 글로 본다.
2. 정답: final 끝 "→ ④"와 choices의 "정답" 표시가 문항 answer와 다르면 알림.
3. 선지 옮김: logic[k][1]의 "④ 글" 조각과 다른 칸의 "④의 '글'" 인용을 " / ", "~"로 나눈 조각마다
   - 영어 조각: 선지 영어 글에 글자 그대로 들어 있어야 한다(밑줄 낱말을 품은 앞뒤 인용도 인정).
   - 우리말 조각: 선지가 우리말이면 그 선지, 영어면 lecture의 우리말 풀이에 들어 있어야 한다.
     비교할 우리말이 없으면 건너뛴다(헛알림 줄이기).
   "1번" 같은 문장 번호, "( ⑤ )" 자리 표시, 번호가 둘 이상 붙은 것("④⑤")은 인용이 아니라 건너뛴다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CIRCLED = "①②③④⑤"
HANGUL = re.compile(r"[가-힣]")
LATIN = re.compile(r"[A-Za-z]")
SEGMENT = re.compile(r"([①-⑤]+)([^①-⑤]*)")
QUOTED = re.compile(r"([①-⑤])(?:의)?\s*['‘\"“]([^'’\"”]+)['’\"”]")
FINAL_ANSWER = re.compile(r"→\s*([①-⑤])\s*$")
EDIT_MARK = re.compile(r"^([①-⑤])__(.+?)__")
NOT_QUOTE = re.compile(r"^(\d+\s*(번|문장)|[)→(]|보기|확인)")
FRAGMENT_SPLIT = re.compile(r"\s*(?:/|~|…|\.\.\.)\s*")


def run(no: str, data: Path) -> list[str]:
    problems: list[str] = []
    for label, item, lecture in _pairs(no, Path(data)):
        problems += _check_pair(label, item, lecture)
    return problems


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _pairs(no: str, data: Path):
    """(위치 이름, 문항, 강의) 짝을 낸다."""
    variants, lecture = _load(data / f"variants_{no}.json"), _load(data / f"lecture_{no}.json")
    if variants and lecture:
        for item in variants.get("items", []):
            lec = lecture.get(str(item.get("no")))
            if isinstance(lec, dict):
                yield f"lecture_{no}.json [{item.get('no')}]", item, lec
    isomorph = _load(data / f"isomorph_{no}.json")
    for i, item in enumerate((isomorph or {}).get("items", [])):
        if isinstance(item.get("lecture"), dict):
            yield f"isomorph_{no}.json items[{i}].lecture", item, item["lecture"]


def _check_pair(label: str, item: dict, lecture: dict) -> list[str]:
    shown = _shown_choices(item)
    korean = _lecture_korean(lecture)
    problems = _check_choice_table(label, shown, lecture)
    problems += _check_answer(label, item, lecture)
    for k, row in enumerate(lecture.get("logic") or []):
        if isinstance(row, list) and len(row) > 1 and isinstance(row[1], str):
            problems += _check_quotes(f"{label}.logic[{k}][1]", _segments(row[1]), shown, korean)
    for path, text in _strings(lecture, label):
        if not re.search(r"\.logic\[\d+\]\[1\]$", path):
            problems += _check_quotes(path, _quoted(text), shown, korean)
    return problems


def _strip_mark(text: str) -> str:
    return re.sub(r"^[①-⑤]+\s*", "", text).strip()


def _shown_choices(item: dict) -> list[str | None]:
    """학생이 보는 선지 글. 번호만 있는 선지는 build.edit의 밑줄 글, 그것도 없으면 None."""
    marks = {}
    for edit in (item.get("build") or {}).get("edit") or []:
        m = EDIT_MARK.match(str(edit.get("put", "")))
        if m:
            marks[CIRCLED.index(m.group(1))] = m.group(2)
    shown: list[str | None] = []
    for i, choice in enumerate(item.get("choices") or []):
        text = _strip_mark(str(choice))
        shown.append(text if text else marks.get(i))
    return shown


def _lecture_korean(lecture: dict) -> list[str | None]:
    out: list[str | None] = []
    for row in lecture.get("choices") or []:
        cell = _strip_mark(str(row[0])) if isinstance(row, list) and row else ""
        out.append(cell if HANGUL.search(cell) else None)
    return out


def _check_choice_table(label: str, shown: list, lecture: dict) -> list[str]:
    problems = []
    for i, row in enumerate(lecture.get("choices") or []):
        if not (isinstance(row, list) and row) or i >= len(shown) or not shown[i]:
            continue
        cell = _strip_mark(str(row[0]))
        if not cell or bool(HANGUL.search(cell)) != bool(HANGUL.search(shown[i])):
            continue  # 비어 있거나, 영어 선지의 우리말 풀이
        if _norm(cell) != _norm(shown[i]):
            problems.append(f"{label}.choices[{i}][0]: 강의 선지 '{cell}'가 실제 선지 {CIRCLED[i]} '{shown[i]}'와 다름")
    return problems


def _check_answer(label: str, item: dict, lecture: dict) -> list[str]:
    answer = item.get("answer")
    if not isinstance(answer, int) or not 1 <= answer <= 5:
        return []
    problems = []
    m = FINAL_ANSWER.search(str(lecture.get("final", "")))
    if m and CIRCLED.index(m.group(1)) + 1 != answer:
        problems.append(f"{label}.final: 강의 결론의 정답 {m.group(1)}가 문항 정답 {CIRCLED[answer - 1]}와 다름")
    rows = lecture.get("choices") or []
    marked = [i + 1 for i, r in enumerate(rows) if isinstance(r, list) and len(r) > 2 and str(r[2]).strip() == "정답"]
    if marked and marked != [answer]:
        shown = ", ".join(CIRCLED[i - 1] for i in marked)
        problems.append(f"{label}.choices: '정답' 표시가 {shown}인데 문항 정답은 {CIRCLED[answer - 1]}")
    return problems


def _segments(text: str) -> list[tuple[int, str]]:
    """"④ 글" 꼴 인용 조각. 번호가 하나이고 글이 인용으로 보이는 것만."""
    out = []
    for m in SEGMENT.finditer(text):
        nums, body = m.group(1), m.group(2).strip().rstrip(",;")
        if len(nums) != 1 or not body or NOT_QUOTE.match(body):
            continue
        out.append((CIRCLED.index(nums) + 1, body))
    return out


def _quoted(text: str) -> list[tuple[int, str]]:
    return [(CIRCLED.index(m.group(1)) + 1, m.group(2)) for m in QUOTED.finditer(text)]


def _check_quotes(path: str, quotes, shown: list, korean: list) -> list[str]:
    problems = []
    for n, body in quotes:
        if n > len(shown):
            problems.append(f"{path}: {CIRCLED[n - 1]}를 인용했지만 문항 선지는 {len(shown)}개뿐")
            continue
        for frag in FRAGMENT_SPLIT.split(body):
            bad = _bad_fragment(frag, shown[n - 1], korean[n - 1] if n <= len(korean) else None)
            if bad:
                problems.append(f"{path}: 인용 {CIRCLED[n - 1]} '{frag.strip()}'가 실제 {bad}에 없음")
    return problems


def _bad_fragment(frag: str, choice: str | None, korean: str | None) -> str | None:
    """조각이 맞지 않으면 대조한 원문 설명을, 맞거나 대조할 수 없으면 None."""
    text = _norm(frag.replace("[", "").replace("]", ""))
    if len(text) < 2 or not choice:
        return None
    has_ko, has_en = bool(HANGUL.search(text)), bool(LATIN.search(text))
    if has_ko and has_en:
        return None
    if has_en:
        if HANGUL.search(choice):
            return None
        source = _norm(choice)
        if text in source or re.search(rf"(?<![A-Za-z]){re.escape(source)}(?![A-Za-z])", text):
            return None
        return f"선지 '{choice}'"
    source = choice if HANGUL.search(choice) else korean
    if source is None or text in _norm(source):
        return None
    return f"{'선지' if source is choice else '선지 풀이'} '{source}'"


def _norm(text: str) -> str:
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("*", "")
    text = re.sub(r"\s+", " ", text).strip()
    return text.strip("'\"").rstrip(".,;:").strip()


def _strings(obj, path: str):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        yield path, obj
