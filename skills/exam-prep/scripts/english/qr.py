"""문장 읽기 큐알코드. opencv(cv2)가 있을 때만 만든다(없으면 그 쪽을 싣지 않는다)."""
from __future__ import annotations

from functools import lru_cache
from importlib.util import find_spec
from urllib.parse import quote

QUIET = 2                                        # 둘레의 흰 자리(칸)
DARK = 128


def ready() -> bool:
    return find_spec("cv2") is not None


def reading_link(text: str) -> str:
    """문장이 입력된 번역·읽기 사이트 주소."""
    return f"https://translate.google.com/?sl=en&tl=ko&op=translate&text={quote(text)}"


@lru_cache(maxsize=None)
def cells(text: str) -> tuple[tuple[bool, ...], ...]:
    """검은 칸인지를 담은 격자(둘레의 흰 자리를 뗀 것)."""
    import cv2
    made = cv2.QRCodeEncoder.create().encode(text)
    rows = [[bool(v < DARK) for v in row] for row in made]
    top = next(i for i, r in enumerate(rows) if any(r))
    left = min(r.index(True) for r in rows if any(r))
    size = max(i for i, r in enumerate(rows) if any(r)) - top + 1
    return tuple(tuple(r[left:left + size]) for r in rows[top:top + size])


def svg(text: str, px: int) -> str:
    grid = cells(text)
    full = len(grid) + 2 * QUIET
    path = "".join(f"M{x + QUIET} {y + QUIET}h1v1h-1z" for y, row in enumerate(grid) for x, on in enumerate(row) if on)
    return (f'<svg width="{px}" height="{px}" viewBox="0 0 {full} {full}" shape-rendering="crispEdges" role="img" aria-label="문장 읽기 큐알코드" style="display: block; margin: 0 auto">'
            f'<rect width="{full}" height="{full}" fill="#FFFFFF"></rect><path d="{path}" fill="#000000"></path></svg>')
