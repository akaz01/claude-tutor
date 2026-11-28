"""동형 문장 틀: 한 세트의 동형 문항끼리 같은 문장 틀을 쓰는지 본다(검토에서 나온 오류).

까닭: 동형 두 문항이 원래 문항의 짜임을 똑같이 따라 쓰면("It would be ~ to say that … nothing more than …,
but that would not … either") 답 자리도 같은 신호 뒤에 오므로, 한 문항을 풀면 다른 문항을 푸는 방법이 보인다.
문항 간 단서 금지(사용자 최우선)에 걸린다. 38 검토에서 찾았고, 33도 같은 문단 틀이었다.
판정 기준
- 한 파일의 문항 짝마다 주어진 문장(given)·지문(passage)·빈칸 문장 글을 합쳐 네 낱말 묶음을 견준다.
- 함께 쓰는 네 낱말 묶음을 이어진 덩어리로 합쳐(겹치는 묶음은 하나로) FRAME_MIN개 이상이면 알린다.
  (11-26 잰 값: 고치기 전 같은 틀 33·38은 4덩어리, 나머지 다섯 지문은 0~2개. 흔한 이음말 하나는 1덩어리)
한계: 낱말을 바꿔 쓴 같은 틀(뜻만 같은 신호어)은 못 잡는다(검토 담당이 두 문항의 답 근거가 같은 신호인지 본다).
"""
from __future__ import annotations

import json
import re
from itertools import combinations
from pathlib import Path

FRAME_MIN = 3
GRAM = 4
WORD = re.compile(r"[a-z']+")
TEXT_KEYS = ("given", "passage", "blank_sentence", "summary")


def run(no: str, data: Path) -> list[str]:
    path = Path(data) / f"isomorph_{no}.json"
    return check_file(path) if path.exists() else []


def check_file(path: Path) -> list[str]:
    items = json.loads(Path(path).read_text(encoding="utf-8")).get("items", [])
    out = []
    for a, b in combinations(items, 2):
        shared = shared_frame(a, b)
        if len(shared) >= FRAME_MIN:
            out.append(f"{Path(path).name} {a.get('no')}번·{b.get('no')}번: 같은 문장 틀을 씀(이어진 덩어리 {len(shared)}개: "
                       f"{', '.join(shared[:5])}) → 한 문항을 풀면 다른 문항의 답 자리가 보임, 한 문항을 다른 틀로 다시 쓴다")
    return out


def shared_frame(a: dict, b: dict) -> list[str]:
    """두 문항이 함께 쓰는 이어진 덩어리(네 낱말 이상). a의 글에서 겹치는 묶음이 잇달아 나오면 하나로 합친다."""
    words = WORD.findall(_text(a).lower())
    common = _grams(_text(b))
    hits = [i for i in range(len(words) - GRAM + 1) if tuple(words[i:i + GRAM]) in common]
    runs: list[list[int]] = []
    for i in hits:
        if runs and i <= runs[-1][1] + 1:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    return sorted({" ".join(words[s:e + GRAM]) for s, e in runs})


def _text(item: dict) -> str:
    parts = []
    for k in TEXT_KEYS:
        v = item.get(k)
        parts += v if isinstance(v, list) else [v] if v else []
    return " ".join(str(p) for p in parts)


def _grams(text: str) -> set[tuple[str, ...]]:
    words = WORD.findall(text.lower())
    return {tuple(words[i:i + GRAM]) for i in range(len(words) - GRAM + 1)}
