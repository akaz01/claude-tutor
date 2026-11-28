"""쪽 파일(.dc.html) 묶음 → 한글에서 고칠 수 있는 hwpx.

뼈대는 skeleton.hwpx(shared/scripts/make_hwpx_skeleton.hwpx의 사본). 쪽마다 새 쪽에서 시작하고, 아래쪽 출처와 쪽 번호는 꼬리말로 들어간다.
"""
from __future__ import annotations

import re
import sys
import zipfile
from html import escape
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from emit import Emitter, Node  # noqa: E402
from styles import Styles, u  # noqa: E402

SKELETON = Path(__file__).resolve().parent / "skeleton.hwpx"
TOP, SIDE, LOW, FOOT = 20, 40, 18, 32             # 쪽 여백(px): 위, 좌우, 아래, 꼬리말 자리
MIME = b"application/hwp+zip"
PAGE_NO = re.compile(r"(\d+)(?:쪽| / \d+)\s*$")
CONTROL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
MAKER = "claude-tutor"                       # hwpx의 만든 이·마지막 저장한 이(강사가 한글에서 다시 저장하면 바뀜)
OUR_MAKERS = (MAKER, "tutor-kit")               # tutor-kit: 2026-11-26 폴더 이름을 바꾸기 전에 만든 파일


def numbered(n: Node | None) -> tuple[Node | None, int | None, str]:
    """꼬리 나무 → (쪽 번호 자리를 표시한 나무, 그 번호, 번호를 뺀 글). 번호는 마지막 글의 'N쪽'이나 'N / 전체'."""
    if not n:
        return None, None, ""
    if n.get("kids"):
        kids = list(n["kids"])
        kids[-1], no, rest = numbered(kids[-1])
        return {**n, "kids": kids}, no, "|".join([*(numbered(k)[2] for k in kids[:-1]), rest])
    runs = n.get("runs", [])
    full = "".join(r.get("t", "") for r in runs)
    m = PAGE_NO.search(full)
    if not m:
        return n, None, full
    out, at = [], 0
    for r in runs:
        size = len(r.get("t", ""))
        inside = size and at <= m.start(1) and m.end(1) <= at + size
        out.append({**r, "auto": (m.start(1) - at, m.end(1) - at)} if inside else r)
        at += size
    return {**n, "runs": out}, int(m[1]), full[:m.start(1)] + full[m.end(1):]


def section_run(skeleton: str, start: int) -> str:
    """구역 설정: 용지 여백, 시작 쪽 번호."""
    run = re.search(r'<hp:run charPrIDRef="0"><hp:secPr.*?</hp:ctrl></hp:run>', skeleton, re.S)[0]
    run = re.sub(r'<hp:margin header="\d+" footer="\d+" gutter="\d+" left="\d+" right="\d+" top="\d+" bottom="\d+"/>',
                 f'<hp:margin header="0" footer="{u(FOOT)}" gutter="0" left="{u(SIDE)}" right="{u(SIDE)}" top="{u(TOP)}" bottom="{u(LOW)}"/>', run)
    return run.replace('page="0" pic="0"', f'page="{start if start > 1 else 0}" pic="0"', 1)


def footer_run(e: Emitter, foot: Node | None, no: int) -> str:
    """꼬리말(이 쪽부터 쓰인다)."""
    if foot and foot["k"] == "text" and not foot["bg"] and not any(foot["bd"]):
        body = e.text(foot)
    else:
        body = e.holder(e.object(foot)) if foot else e.empty()
    return (f'<hp:run charPrIDRef="{e.tiny()}"><hp:ctrl><hp:footer id="{no}" applyPageType="BOTH"><hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" '
            f'vertAlign="BOTTOM" linkListIDRef="0" linkListNextIDRef="0" textWidth="{u(714)}" textHeight="{u(FOOT)}" hasTextRef="0" hasNumRef="0">{body}</hp:subList></hp:footer></hp:ctrl></hp:run>')


def page_number_run(e: Emitter, no: int) -> str:
    """이 쪽부터 쪽 번호를 새로 센다."""
    return f'<hp:run charPrIDRef="{e.tiny()}"><hp:ctrl><hp:newNum num="{no}" numType="PAGE"/></hp:ctrl></hp:run>'


def opening_runs(e: Emitter, pages: list[Node], section: str) -> list[str]:
    """쪽마다 첫 문단 앞에 넣을 것: 구역 설정, 바뀐 꼬리말, 이어지지 않는 쪽 번호."""
    out, shown, before, count = [], "", 0, 0
    for k, page in enumerate(pages):
        foot, no, words = numbered(page["foot"])
        run = section_run(section, no or 1) if k == 0 else page_number_run(e, no) if no and no != before + 1 else ""
        if words != shown:
            count += 1
            run += footer_run(e, foot, count)
        out.append(run)
        shown, before = words, no or before + 1
    return out


def well_formed(name: str, xml: str) -> None:
    """한글이 열 수 있는 XML인지(제어 글자가 섞이면 파일이 열리지 않는다)."""
    if bad := sorted({f"U+{ord(c):04X}" for c in CONTROL.findall(xml)}):
        raise ValueError(f"자료에 문서에 쓸 수 없는 제어 글자가 있음: {', '.join(bad)}")
    try:
        ElementTree.fromstring(xml)
    except ElementTree.ParseError as e:
        raise ValueError(f"{name}이 깨짐: {e}") from e


def build(pages: list[dict[str, Any]], out: Path, title: str, scales: dict[int, tuple[float, float]] | None = None) -> None:
    """scales: 쪽 번호(0부터) → (세로 배율, 글자 배율)."""
    with zipfile.ZipFile(SKELETON) as z:
        parts = {i.filename: z.read(i) for i in z.infolist()}
        order = [i.filename for i in z.infolist()]
    header, section = parts["Contents/header.xml"].decode("utf-8"), parts["Contents/section0.xml"].decode("utf-8")
    styles = Styles()
    styles.open(header)
    e = Emitter(styles)
    runs = opening_runs(e, pages, section)
    body = ""
    for k, page in enumerate(pages):
        e.v, e.f = (scales or {}).get(k, (1.0, 1.0))
        body += e.page(page, runs[k], k > 0, TOP, SIDE, page["w"] - 2 * SIDE)
    opening = re.match(r"(.*?<hs:sec [^>]*>)", section, re.S)[1]
    made = {"Contents/section0.xml": f"{opening}{body}</hs:sec>", "Contents/header.xml": styles.write(header)}
    for name, xml in made.items():
        well_formed(name, xml)
        parts[name] = xml.encode("utf-8")
    items = "".join(f'<opf:item id="{n}" href="BinData/{n}.png" media-type="image/png" isEmbeded="1"/>' for n, _ in e.pictures)
    manifest = parts["Contents/content.hpf"].decode("utf-8").replace("</opf:manifest>", items + "</opf:manifest>", 1)
    manifest = manifest.replace("<opf:title/>", f"<opf:title>{escape(title)}</opf:title>", 1)
    manifest = re.sub(r'(<opf:meta name="(?:creator|lastsaveby)" content="text">)[^<]*', rf"\g<1>{MAKER}", manifest)
    parts["Contents/content.hpf"] = manifest.encode("utf-8")
    parts["Preview/PrvText.txt"] = title.encode("utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), MIME, compress_type=zipfile.ZIP_STORED)
        for name in order:
            if name != "mimetype":
                z.writestr(name, parts[name], compress_type=zipfile.ZIP_DEFLATED)
        for name, path in e.pictures:
            z.write(path, f"BinData/{name}.png", compress_type=zipfile.ZIP_STORED)
