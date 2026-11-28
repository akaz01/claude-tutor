"""세 과목이 함께 쓰는 카드 부품 — 영역을 선이 아니라 바탕색과 여백으로 나눈다.

카드 = 번호표(진한 네모)와 제목, 오른쪽 알약 → 흰 본문 → 이름 글자가 붙은 띠(옅은 바탕). 띠 사이는 흰 틈.
"""
from __future__ import annotations

from parts import ACC_TEXT, ACC_TINT, FS_EN, FS_NOTE, FS_TEXT, GRAY, INK, MAIN, MAIN_SOFT, MAIN_TINT, esc

PAD = 16                    # 카드 안쪽 좌우 여백
LABEL = 56                  # 이름 글자 칸(글자는 가운데)
LABEL_PULL = 14             # 이름 칸을 왼쪽 여백 안으로 당겨 아래 표의 번호 칸과 가운데를 맞춘다
LABEL_GAP = 12              # 이름 칸과 글 사이
CORNER = 6                  # 카드 모서리
GAP = 14                    # 카드 사이
BAND_GAP = 3                # 이웃한 띠 사이 흰 틈
NEUTRAL = "#F4F5F7"         # 둘째 띠 바탕(과목 색이 아닌 옅은 회색)
SOFT_LINE = "#E3E8EC"       # 카드 안 흰 영역 사이의 옅은 선
TONES = {"main": (MAIN_TINT, MAIN), "neutral": (NEUTRAL, MAIN), "acc": (ACC_TINT, ACC_TEXT)}


def name(text: str, color: str = MAIN) -> str:
    return f'<b style="color: {color}; font-size: {FS_NOTE}px; line-height: inherit; white-space: nowrap">{text}</b>'


def named(label: str, body: str, lead: float = 1.6, color: str = MAIN, width: int = LABEL) -> str:
    """이름 글자 | 글. 이름은 칸의 가운데(좌우, 위아래)."""
    return (f'<div style="display: grid; grid-template-columns: {width}px 1fr; column-gap: {LABEL_GAP}px; margin-left: -{LABEL_PULL}px; align-items: center; line-height: {lead}">'
            f'<div style="text-align: center">{name(label, color)}</div><div style="min-width: 0">{body}</div></div>')


def band(label: str, body: str, tone: str = "main", pad: int = 6, lead: float = 1.6, first: bool = True) -> str:
    """이름이 붙은 띠. first가 아니면 위 띠와 흰 틈을 둔다."""
    bg, color = TONES[tone]
    gap = "" if first else f"margin-top: {BAND_GAP}px; "
    return f'<div style="{gap}background: {bg}; padding: {pad}px {PAD}px">{named(label, body, lead, color)}</div>'


def zone(body: str, pad: int = 9, top: str = "") -> str:
    """흰 영역(top: 꼭 필요한 곳에만 긋는 옅은 선)."""
    line = f"border-top: 1px solid {top}; " if top else ""
    return f'<div style="{line}padding: {pad}px {PAD}px">{body}</div>'


def pill(text: str, key: bool = False) -> str:
    """머리줄 오른쪽 알약. key: 강조(주제문·정답)."""
    look = f"background: {ACC_TEXT}; color: #FFFFFF" if key else f"background: {MAIN_TINT}; color: {MAIN}"
    return (f'<span style="{look}; border-radius: 999px; font-size: {FS_NOTE}px; font-weight: 700; padding: 0 10px; line-height: 20px; '
            f'white-space: nowrap; flex: none">{esc(text)}</span>')


def head(tag: str, title: str, right: str = "", note: str = "") -> str:
    """번호표 · 제목 · 오른쪽(작은 설명과 알약). title과 right는 만들어진 글 조각."""
    side = (f'<span style="margin-left: auto; display: flex; align-items: center; gap: 8px; flex: none">'
            + (f'<span style="font-size: {FS_NOTE}px; color: {GRAY}; white-space: nowrap">{esc(note)}</span>' if note else "") + right + "</span>"
            if right or note else "")
    return (f'<div style="display: flex; align-items: center; gap: 12px; padding-right: {PAD}px">'
            f'<b style="background: {MAIN}; color: #FFFFFF; font-size: {FS_EN}px; line-height: 30px; min-width: 40px; padding: 0 10px; '
            f'box-sizing: border-box; text-align: center; border-bottom-right-radius: {CORNER}px; flex: none; white-space: nowrap">{esc(tag)}</b>'
            f'<b style="font-size: {FS_EN}px; color: {INK}; text-align: left; min-width: 0">{title}</b>{side}</div>')


def card(head_html: str, body: str, size: int = FS_TEXT, key: bool = False) -> str:
    """key: 꼭 짚을 카드(강조색 테두리)."""
    return (f'<div style="border: {f"2px solid {ACC_TEXT}" if key else f"1px solid {MAIN_SOFT}"}; border-radius: {CORNER}px; overflow: hidden; background: #FFFFFF; '
            f'font-size: {size}px">{head_html}{body}</div>')


def answer_bg(ok: bool) -> str:
    """선지 판정표의 정답 줄: 표 꼴은 그대로 두고 바탕색만 다르게."""
    return f"; background: {ACC_TINT}" if ok else ""
