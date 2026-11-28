"""캔버스 출력 폴더들에서 한쪽(학생용 또는 강사용) 문서만 글자로 뽑는다(검토용).

사용법: python scripts/common/to_text.py <학생용|강사용> <출력 파일> <project 폴더>...
학생용만 뽑으면 정답이 들어 있지 않으므로, 검토 담당이 답을 보지 않고 먼저 풀 수 있다.
"""
import html
import json
import re
import sys
from pathlib import Path

BLOCK = re.compile(r"</(p|div|section|li|tr|h\d|header|footer)>|<br\s*/?>", re.I)
TAG = re.compile(r"<[^>]+>")
STYLE = re.compile(r"<style[^>]*>.*?</style>|<script(?![^>]*text/x-dc)[^>]*>.*?</script>", re.S | re.I)   # 쪽 내용을 담은 x-dc 틀은 남긴다


BLANK = re.compile(r'<span style="display: inline-block; width: [\d.]+em; border-bottom:[^"]*"></span>')
UNDER = re.compile(r'<span style="(?:text-decoration: underline|border-bottom: [\d.]+px solid)[^"]*">([^<]+?)</span>', re.S)  # 테두리 선 밑줄(5-3 어법)도
CODE = re.compile(r"class Component extends DCLogic\b.*?(?=</script>)", re.S)   # 쪽 틀 끝의 코드(쪽에는 안 찍힘, 검토 담당 셋이 헷갈림 11-26)


def text_of(path: Path) -> str:
    raw = STYLE.sub("", CODE.sub("", path.read_text(encoding="utf-8")))
    raw = UNDER.sub(lambda m: f"[밑줄: {m.group(1)}]", BLANK.sub(" ________ ", raw))        # 빈칸과 밑줄은 글자로 남긴다
    raw = BLOCK.sub("\n", raw)
    lines = (html.unescape(TAG.sub("", line)).strip() for line in raw.splitlines())
    return "\n".join(re.sub(r"[ \t]+", " ", line) for line in lines if line)


def main(side: str, out: str, *projects: str) -> None:
    parts = []
    for proj in map(Path, projects):
        canvas = json.loads((proj / "canvas.json").read_text(encoding="utf-8"))
        for doc in canvas.get("docs", []):
            if not doc["name"].startswith(side):
                continue
            parts.append(f"\n\n######## {doc['name']} ({proj.parent.name})\n")
            parts += [text_of(proj / f) for f in doc["files"]]
    Path(out).write_text("\n".join(parts), encoding="utf-8")
    print(out, sum(len(p) for p in parts), "글자")


if __name__ == "__main__":
    main(*sys.argv[1:])
