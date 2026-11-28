"""동형 정답 겉꼴: 같은 쪽 두 동형 문항의 정답 선지가 겉모습으로 서로를 알려 주는지.

(a) 두 정답에 함께 든 낱말 덩이(2낱말 이상, 흔한 낱말만은 아님)가 오답 여덟 개 어디에도 없으면 알림.
    예: "...among its members" / "...by its members"
(b) 두 정답의 낱말 줄(앞 다섯 글자로 줄인 꼴)이 SIMILAR 이상 닮았고, 다른 어떤 선지 짝보다 MARGIN 이상 더 닮았으면 알림.
    예: "transfer of environmental experience from mothers to their young" / "early transmission of environmental information from parents to offspring"
쪽 묶음은 gen_isomorph.page_items와 같은 쪽 나누기로 얻는다. 자리만 고르는 선지(①, (A)-(B)-(C))는 견주지 않는다.
"""
from __future__ import annotations

from difflib import SequenceMatcher
from pathlib import Path

import _pages
from _text import has_content, tokens
from variants import open_first

SIMILAR = 0.45                                    # 정답 짝이 이만큼 닮으면 의심
MARGIN = 0.1                                      # 다른 선지 짝보다 이만큼 더 닮아야 눈에 띈다
STEM = 5                                          # 영어 낱말을 줄이는 길이(transfer·transmission → trans)


def chunks(words: list[str]) -> set[tuple[str, ...]]:
    """2낱말 이상 모든 덩이."""
    return {tuple(words[a:b]) for a in range(len(words)) for b in range(a + 2, len(words) + 1)}


def shared_chunks(right: tuple[str, str], wrong: list[str]) -> list[str]:
    """두 정답에 함께 들고 오답에는 없는, 내용어가 든 덩이(긴 것 안에 든 짧은 것은 뺀다)."""
    both = chunks(tokens(right[0])) & chunks(tokens(right[1]))
    elsewhere = set().union(*(chunks(tokens(w)) for w in wrong))
    found = [c for c in both if has_content(c) and c not in elsewhere]
    longest = [c for c in found if not any(len(o) > len(c) and " ".join(c) in " ".join(o) for o in found)]
    return sorted(" ".join(c) for c in longest)


def stems(text: str) -> list[str]:
    return [w[:STEM] if w.isascii() else w[:2] for w in tokens(text)]


def likeness(a: str, b: str) -> float:
    return SequenceMatcher(None, stems(a), stems(b), autojunk=False).ratio()


def look_alike(first: dict, second: dict) -> tuple[float, float]:
    """(정답 짝의 닮음, 다른 선지 짝 가운데 가장 큰 닮음)."""
    ra, rb = first["answer"], second["answer"]
    pair = likeness(first["choices"][ra - 1], second["choices"][rb - 1])
    others = [likeness(x, y) for i, x in enumerate(first["choices"], 1) for j, y in enumerate(second["choices"], 1) if (i, j) != (ra, rb)]
    return pair, max(others, default=0.0)


def answer_clues(first: dict, second: dict, where: str) -> list[str]:
    right = (first["choices"][first["answer"] - 1], second["choices"][second["answer"] - 1])
    if not all(len(tokens(r)) >= 2 for r in right):
        return []
    wrong = [c for it in (first, second) for k, c in enumerate(it["choices"], 1) if k != it["answer"]]
    head = f'{where}: {first["no"]}번 정답 "{right[0]}" / {second["no"]}번 정답 "{right[1]}"'
    out = [f'{head} → 두 정답에만 같은 말 "{c}"' for c in shared_chunks(right, wrong)]
    pair, best_other = look_alike(first, second)
    if pair >= SIMILAR and pair >= best_other + MARGIN:
        out.append(f"{head} → 두 정답의 낱말 짜임이 닮음({pair:.2f}, 다른 선지 짝은 많아야 {best_other:.2f})")
    return out


def run(no: str, data: Path) -> list[str]:
    path = data / f"isomorph_{no}.json"
    if not path.exists():
        return []
    items = {it["no"]: it for it in open_first(str(path))["items"]}
    out = []
    for k, grp in enumerate(_pages.isomorph_pages(str(path)), 1):
        if len(grp) == 2:
            out += answer_clues(items[grp[0]], items[grp[1]], f"동형문제 {k}쪽")
    return out
