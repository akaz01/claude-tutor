"""워크북 어법 정답 값: grammar[].answer(1부터 셈)가 풀이(why)와 맞는 선지를 가리키는지 본다.

까닭: 31번 워크북에서 정답 값을 0부터 센 줄 알고 넣어, 강사용 정답이 모두 한 칸 앞 선지로 나옴(검토에서 나온 오류).
판정 기준(풀이 말투에 기댄다)
- 고칠 말: "~로 쓴다/고친다/써야 한다/바꾼다/뺀다, 틀리다" 꼴. 틀린 선지의 풀이에 쓴다.
- 바른 말: "바르다/바른 문장/바르게". 맞는 선지의 풀이에 쓴다.
- "틀린 것" 물음: 정답 풀이에 바른 말이 있거나, 정답 아닌 선지 풀이에 고칠 말이 있으면 알린다.
- "옳은 것·맞는 것" 물음: 정답 풀이에 고칠 말이 있거나, 정답 아닌 선지 풀이에 바른 말이 있으면 알린다.
- 그 밖의 물음(쓰임이 다른 것, ~이 아닌 것)은 말투로 가를 수 없어 보지 않는다(사람 검토 몫).
한계: 말투에 기대므로, 맞는 선지 풀이에 "동사원형으로 쓴다"처럼 고칠 말 꼴이 들면 헛알림이 날 수 있다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

FIX = re.compile(r"(?:으로|로) (?:고친다|쓴다|써야|써서|바꾼다|바꿔)|고쳐|고치거나|써야 한다|뺀다|틀리다|틀린 문장")
RIGHT = re.compile(r"바르다|바른 문장(?!이 아니)|바르게(?! 고)")
ASK_WRONG = re.compile(r"틀린 것|옳지 않은 것|바르지 않은 것|어색한 것|잘못된 것")
ASK_RIGHT = re.compile(r"옳은 것|맞는 것|바른 것|알맞은 것")


def run(no: str, data: Path) -> list[str]:
    path = Path(data) / f"workbook_{no}.json"
    if not path.exists():
        return []
    items = json.loads(path.read_text(encoding="utf-8")).get("grammar", [])
    return [f"{path.name} grammar[{i}] (5지선다 {i + 1:02d}): {msg}" for i, it in enumerate(items) for msg in check_item(it)]


def check_item(item: dict) -> list[str]:
    answer, why = item.get("answer"), item.get("why", [])
    if not isinstance(answer, int) or not 1 <= answer <= len(why):
        return [f"정답 값 {answer!r}이(가) 선지 범위(1~{len(why)}) 밖"]
    ask = item.get("ask", "")
    if ASK_WRONG.search(ask):
        return _mismatch(answer, why, answer_bad=RIGHT, other_bad=FIX)
    if ASK_RIGHT.search(ask):
        return _mismatch(answer, why, answer_bad=FIX, other_bad=RIGHT)
    return []


def _mismatch(answer: int, why: list[str], answer_bad: re.Pattern, other_bad: re.Pattern) -> list[str]:
    """두 말투가 한 풀이에 함께 있으면("바른 문장이지만 ~로 쓴다") 가르지 않는다."""
    def only(w: str, bad: re.Pattern, good: re.Pattern) -> bool:
        return bool(bad.search(w)) and not good.search(w)

    out = []
    if only(why[answer - 1], answer_bad, other_bad):
        out.append(f"정답 {answer}번의 풀이가 반대 말투 → \"{why[answer - 1]}\" (정답 값은 1부터 센다)")
    for k, w in enumerate(why, start=1):
        if k != answer and only(w, other_bad, answer_bad):
            out.append(f"정답 아닌 {k}번의 풀이가 정답 말투 → \"{w}\" (정답 값이 {k}여야 하는지 본다)")
    return out
