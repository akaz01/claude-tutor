"""5-3 어법 까닭: 본문 어법 문제(sentences[].check)의 오답 선지가 그 문장 문법 줄의 '(… ×)' 안에 있는지 본다.

까닭(검토에서 나온 오류, 11-26): 5-3 어법 표의 '까닭' 칸은 분석지 문법 줄을 그대로 가져온다. 40번에서 선지는 influenced /
influencing인데 까닭은 "(influence ×)"로 달라 강사용이 헷갈렸다(재검토가 찾음).
판정 기준
- check.q의 '(가 / 나)' 칸마다 정답(check.a, 여러 칸이면 ' · '로 이음)이 아닌 쪽이 오답 선지다.
- 그 문장 문법 줄 가운데 정답 낱말이 들고 '×'가 있는 줄의 괄호 '( … × … )' 안에 오답 선지가 없으면 알린다
  (괄호 안에 여럿 적어도 된다: "(who's ×, which body ×)").
- '×' 줄이 없으면 보지 않는다(까닭을 다른 말로 쓴 경우).
"""
from __future__ import annotations

import re
from pathlib import Path

from _data import home_files, passage_in

PAIR = re.compile(r"\(([^()/]+?) / ([^()/]+?)\)")
CROSSED = re.compile(r"\(([^()]*×[^()]*)\)")


def run(no: str, data: Path) -> list[str]:
    """그 번호 지문의 원본 파일(_data.home_files) 첫 것에서 본다. 지문 자료가 없으면 빈 목록."""
    for f in home_files(no, Path(data)):
        found = passage_in(no, f)
        if found:
            return [f"{f.name} {s['n']}번 문장: {m}" for s in found[1]["sentences"] if s.get("check") for m in check_sentence(s)]
    return []


def check_sentence(s: dict) -> list[str]:
    c = s["check"]
    pairs, answers = PAIR.findall(c["q"]), [a.strip() for a in c["a"].split(" · ")]
    if not pairs:
        return []
    if len(pairs) != len(answers):
        return [f"칸 {len(pairs)}개, 정답 {len(answers)}개"]
    out = []
    for (one, two), answer in zip(pairs, answers):
        options = [one.strip(), two.strip()]
        if answer not in options:
            out.append(f"정답 '{answer}'이(가) 선지 {options}에 없음")
            continue
        wrong = options[1 - options.index(answer)].lower()
        crossed = [x.lower() for g in s.get("grammar", []) if answer.split()[0].lower() in g.lower() for x in CROSSED.findall(g)]
        if crossed and not any(wrong in x for x in crossed):
            out.append(f"오답 선지 '{wrong}'인데 까닭은 {['(' + x + ')' for x in crossed]} → 까닭에 '({wrong} ×)'를 넣는다")
    return out
