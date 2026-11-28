"""만드는 쪽 메모: 자료 글에 쓰기·검토 과정의 말("단서를 피하려고", "재검토 담당", "check_all")이 남았는지 본다(검토에서 나온 오류).

까닭: 36 강사용에 "단서를 피하려고 ~" 같은 만드는 쪽 메모가 실렸다. 강사에게 나가는 자료에 제작 과정 말이 보이면 안 된다.
판정 기준
- 지문 번호의 모든 자료 json 글(josa 검사와 같은 파일 범위)에서 NOTE 말을 찾는다.
- '재검토'·'단서'처럼 수업 내용에도 쓰는 낱말 하나만으로는 알리지 않는다(예: "다른 관점에서 재검토", "단서 찾기").
- 자료 json 글만 본다(만든 PDF·hwpx는 보지 않는다).
"""
from __future__ import annotations

import re
from pathlib import Path

from josa import _sources, _strings

NOTE = re.compile(
    r"단서를 (?:피하|없애|막)|단서가 (?:되지 않|생기지 않)|(?:겹치지|보이지) 않게 (?:바꿈|고침|바꿨|고쳤)"
    r"|check_all|isomorph_frame|scoring_order|검사를 통과|(?:재검토|검토|고치기|쓰기|진행) 담당|고친 안"
    r"|TODO|FIXME|사용자 (?:지시|결정)|오류[ ]대장")


def run(no: str, data: Path) -> list[str]:
    problems: list[str] = []
    for label, obj in _sources(no, Path(data)):
        for path, text in _strings(obj, ""):
            problems += [f"{label} {path.lstrip('.')}: {msg}" for msg in check_text(text)]
    return problems


def check_text(text: str) -> list[str]:
    return [f"만드는 쪽 메모가 자료에 남음: '{m.group(0)}' … {text[max(0, m.start() - 20):m.end() + 20]} …"
            for m in NOTE.finditer(text)]
