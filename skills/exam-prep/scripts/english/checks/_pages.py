"""학생용 문서의 쪽 묶음(생성기와 같은 쪽 나누기). 브라우저로 높이를 재므로 한 번 잰 것은 다시 재지 않는다."""
from __future__ import annotations

from functools import lru_cache

import gen_isomorph
import gen_variants


@lru_cache(maxsize=None)
def variant_pages(path: str) -> tuple[tuple[int, ...], ...]:
    """변형문제 학생용: 쪽마다 문항 번호."""
    return tuple(tuple(grp) for grp in gen_variants.page_items(path))


@lru_cache(maxsize=None)
def isomorph_pages(path: str) -> tuple[tuple[int, ...], ...]:
    """동형문제 학생용: 쪽마다 문항 번호."""
    return tuple(tuple(grp) for grp in gen_isomorph.page_items(path))
