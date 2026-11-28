"""과목별 색 묶음 (claude-tutor 시험 대비 자료 공용).

사용자 2026-11-24: "너무 다 파란색이니까 맛이 없어. 과목마다 다른 색으로 하면 좋을듯."
과목마다 주색(짙은 색, 제목·띠·채운 칸) + 강조색(포인트, 막대·번호) 한 쌍을 둔다. 흑백 인쇄에서도 주색이 충분히 짙고,
강조색은 주색과 명도가 달라 회색으로도 구별된다. 각 생성기는 THEMES[과목]을 골라 쓴다.
키: main(주색) soft(옅은 선) tint(옅은 바탕) panel(판 바탕) acc(강조) acc_text(강조 글자) acc_tint(강조 바탕) acc_soft(강조 옅은 선) gloss(작은 풀이 글자)
"""
from __future__ import annotations

THEMES: dict[str, dict[str, str]] = {
    "영어": {"main": "#0E5A5F", "soft": "#B3D0CF", "tint": "#E7F1F0", "panel": "#F3F8F7",
           "acc": "#E06A3B", "acc_text": "#A13F17", "acc_tint": "#FCECE4", "acc_soft": "#F0B79C", "gloss": "#3F5E61"},
    "국어": {"main": "#6B2738", "soft": "#D9BDC4", "tint": "#F5EBEE", "panel": "#FAF5F6",
           "acc": "#C8941B", "acc_text": "#85600C", "acc_tint": "#FBF1D9", "acc_soft": "#E3C77E", "gloss": "#6A4A52"},
    "수학": {"main": "#283B8F", "soft": "#C1C8E5", "tint": "#ECEFF9", "panel": "#F5F6FC",
           "acc": "#17A086", "acc_text": "#0D6B5A", "acc_tint": "#E1F4F0", "acc_soft": "#9ED8CB", "gloss": "#46507A"},
}
