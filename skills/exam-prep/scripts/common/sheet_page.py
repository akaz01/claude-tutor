"""쪽 하나의 바깥 틀(A4 고정 크기, 글꼴)."""
from __future__ import annotations

import html

NAVY = "#1F2F5C"
INK = "#1A1A1A"
SANS = "'Noto Sans KR', 'Malgun Gothic', sans-serif"
FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=STIX+Two+Math&family=Noto+Sans+KR:wght@400;500;700;900'
         '&amp;family=Noto+Serif+KR:wght@400;700;900&amp;family=Tinos:ital,wght@0,400;0,700;1,400&amp;display=swap">')
A4_W, A4_H = 794, 1123


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def page(title: str, w: int, h: int, root_style: str, inner: str) -> str:
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>{esc(title)}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{FONTS}
<style>
body{{margin:0}}
a{{color:{NAVY}}}a:hover{{color:#121C38}}
</style>
</helmet>
<div style="width: {w}px; height: {h}px; box-sizing: border-box; position: relative; background: #FFFFFF; color: {INK}; font-family: {SANS}; overflow: hidden; word-break: keep-all; overflow-wrap: break-word; {root_style}">
{inner}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{w},"height":{h}}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
'''
