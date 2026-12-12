"""정답 가린 검토 묶음: 모의고사 자료에서 문제지에 찍히는 칸만 남긴 json과 문제지 쪽 그림(PNG)을 한 폴더에 둔다.

사용법: python scripts/suneung/review_pack.py <과목> <자료.json> <문제지.pdf> <검토 폴더> [--dpi 110]
과목: 국어·수학·한국사·통합사회·통합과학. 영어는 지문 파일에 답의 근거(target·explain)가 섞여 있어 쓰지 않는다.
남기는 칸(문제지에 찍히는 것만): meta의 exam·grade, 세트의 head·passage·items, 문항의 no·score·stem·choices.
answer·solution·why·key는 물론 facts(검산용 수)·type(단원 이름, 해설지에만 찍힘)처럼 답을 알려 줄 수 있는
칸은 모두 빠진다(새 칸이 생겨도 저절로 빠진다, 12-12 코드 리뷰).
발문·지문 조각도 조판기가 찍는 칸만 남긴다(eq가 있으면 t는 찍히지 않음, grid는 rows·cols·head·px와 note,
pair는 caps, 지문 조각은 주인 칸 하나와 t·verse의 mark). 수학 figure(그래프 계수)는 빠지고 쪽 그림에서 본다.
문항의 성취기준(std)은 빼고, 대신 수능 출제 과목의 성취기준 목록(standards.json)과 학년을 함께 준다: 담당이 문항마다
성취기준·학년 수준을 스스로 매기고, 출제자가 적은 std와 견준다(12-12 사용자 지시).
사진은 너비·이름(cap)만 남기고 파일 경로는 '사진'으로 바꾼다. 출처(credit)는 해설지에만 찍히므로 뺀다(12-12 코드 리뷰).
먼저 check_mock 공통 검사를 돌려 "틀림"이 있으면 거절한다(찍히지 않는 칸이 있는 자료).
검토 폴더는 자료·문제지 폴더와 달라야 하고, 없거나 앞 회 묶음(questions.json, page_*.png)만 든 폴더여야 한다:
검토 담당(references/review.md '수능 꼴 모의고사')에게 이 폴더만 열게 하기 때문이다(앞 담당의 보고가 보이면 안 됨).
해설지 PDF(이름에 '해설', 쪽에 '정답 및 해설')는 거절한다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SUBJECTS = ("국어", "수학", "한국사", "통합사회", "통합과학")
KEEP_META = ("exam", "grade")
KEEP_SET = ("head",)
KEEP_ITEM = ("no", "score")
IMG_KEYS = ("w", "cap")                      # credit은 문제지에 찍히지 않는다
SCENE_KEYS = ("face", "name", "say")
PARA_MAIN = ("label", "verse", "t", "talk", "gap", "src", "note")         # suneung_korean.para_parts 차례
PACK_FILE = re.compile(r"^(questions\.json|standards\.json|page_\d+\.png)$")


def listed(x) -> list:
    return x if isinstance(x, list) else []


def part_shown(x):
    """발문 조각 하나에서 문제지에 찍히는 칸만(찍히지 않는 조각은 None)."""
    if isinstance(x, str):
        return x
    if not isinstance(x, dict):
        return None
    k = next((k for k in CM.STEM_MAIN if k in x), None)
    if k is None:
        return None
    v = x[k]
    if k in ("box", "bogi"):
        return {k: parts_shown(v)}
    if k == "pair":
        out = {"pair": [parts_shown(side) for side in listed(v)]}
        return {**out, "caps": x["caps"]} if "caps" in x else out
    if k == "grid":
        g = {g_k: v[g_k] for g_k in sorted(CM.GRID_KEYS) if isinstance(v, dict) and g_k in v}
        return {"grid": g, "note": x["note"]} if "note" in x else {"grid": g}
    if k == "img":
        return {"img": "사진", **{i: x[i] for i in IMG_KEYS if i in x}}       # 파일 이름이 답을 알려 줄 수 있다
    if k == "scene":
        return {"scene": [{s: r[s] for s in SCENE_KEYS if s in r} for r in listed(v) if isinstance(r, dict)]}
    if k == "frame":
        return {"frame": v, **{f: x[f] for f in sorted(CM.FRAME_KEYS.get(v, ())) if f in x}, "body": parts_shown(x.get("body"))}
    return {k: v}


def parts_shown(parts) -> list:
    return [s for s in map(part_shown, listed(parts)) if s is not None]


def para_shown(x):
    if isinstance(x, str):
        return x
    if not isinstance(x, dict) or (k := next((k for k in PARA_MAIN if k in x), None)) is None:
        return None
    return {k: x[k], "mark": x["mark"]} if k in ("verse", "t") and "mark" in x else {k: x[k]}


def item_shown(it: dict) -> dict:
    out = {k: it[k] for k in KEEP_ITEM if k in it}
    out["stem"] = parts_shown(it.get("stem"))
    if "choices" in it:
        out["choices"] = [str(c) for c in listed(it["choices"])]
    return out


def shown(data: dict) -> dict:
    """문제지에 찍히는 칸만 남긴 새 자료(원본은 바꾸지 않는다)."""
    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    out: dict = {"meta": {k: meta[k] for k in KEEP_META if k in meta}}
    if isinstance(data.get("sets"), list):
        sets = []
        for s in data["sets"]:
            if not isinstance(s, dict):
                continue
            one = {k: s[k] for k in KEEP_SET if k in s}
            if isinstance(s.get("passage"), dict):
                one["passage"] = {"paras": [q for q in map(para_shown, listed(s["passage"].get("paras"))) if q is not None]}
            one["items"] = [item_shown(it) for it in listed(s.get("items")) if isinstance(it, dict)]
            sets.append(one)
        out["sets"] = sets
    if isinstance(data.get("items"), list):
        out["items"] = [item_shown(it) for it in data["items"] if isinstance(it, dict)]
    return out


def inside(a: Path, b: Path) -> bool:
    a, b = a.resolve(), b.resolve()
    return a == b or b in a.parents


def check_dest(dest: Path, *sources: Path) -> None:
    """검토 폴더가 정답이나 앞 담당의 보고가 보이는 곳이 아닌지."""
    if dest.exists() and not dest.is_dir():
        raise ValueError(f"검토 폴더 자리에 파일이 있음: {dest}")
    for src in sources:
        if inside(dest, src.parent) or inside(src.parent, dest):
            raise ValueError(f"검토 폴더는 자료·문제지 폴더와 따로 둔다(정답 파일이 함께 보임): {dest}")
    if dest.is_dir():
        other = sorted(p.name for p in dest.iterdir() if not (p.is_file() and PACK_FILE.match(p.name)))
        if other:
            raise ValueError(f"검토 폴더에 다른 것이 있음({', '.join(other[:3])}): 회마다 새 폴더를 쓴다")


def load_check_mock():
    """같은 폴더의 공통 검사 모듈. 영어에도 check_mock.py가 있어 이름이 겹치므로 sys.path·sys.modules를
    건드리지 않고 파일에서 따로 불러온다(12-12, 같은 프로세스에서 영어 생성기가 엉뚱한 모듈을 받던 일)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("suneung_check_mock_rp", Path(__file__).resolve().parent / "check_mock.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CM = load_check_mock()          # 조각 이름·표 칸·틀 칸은 검사기와 한 곳에서(12-12 코드 리뷰: 따로 두면 어긋남)


def common_check():
    return CM.check


def check_pdf(doc, pdf_path: Path) -> None:
    if "해설" in pdf_path.stem or any("정답 및 해설" in page.get_text() for page in doc):
        raise ValueError(f"해설지가 아니라 문제지 PDF를 준다: {pdf_path.name}")


def pack(subject: str, data_path: Path, pdf_path: Path, dest: Path, dpi: int = 110) -> list[Path]:
    """묶음을 쓰고 쓴 파일들을 돌려준다. 쓸 수 없으면 ValueError(까닭)."""
    if subject not in SUBJECTS:
        raise ValueError(f"과목은 {'·'.join(SUBJECTS)} 가운데 하나(영어는 쓰지 않음): {subject}")
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"자료를 읽지 못함: {data_path} ({e})") from e
    if not isinstance(data, dict) or not isinstance(data.get("sets" if subject == "국어" else "items"), list):
        raise ValueError("자료는 국어 {meta, sets}, 다른 과목 {meta, items} 꼴이어야 함")
    if bad := common_check()(data, subject):
        raise ValueError(f"자료에 틀림이 {len(bad)}건(먼저 check_mock.py로 고침): {bad[0]}")
    check_dest(dest, data_path, pdf_path)
    try:
        import fitz
    except ImportError as e:
        raise ValueError("pymupdf가 없음: python scripts/check_env.py --install") from e
    try:
        doc = fitz.open(pdf_path)
    except Exception as e:                                   # pymupdf는 여러 종류의 예외를 낸다
        raise ValueError(f"문제지 PDF를 열지 못함: {pdf_path} ({e})") from e
    try:
        with doc:
            check_pdf(doc, pdf_path)
            dest.mkdir(parents=True, exist_ok=True)
            for old in dest.glob("page_*.png"):
                old.unlink()
            out = [dest / "questions.json", dest / "standards.json"]
            out[0].write_text(json.dumps(shown(data), ensure_ascii=False, indent=1), encoding="utf-8")
            listed_std = [{k: x[k] for k in ("code", "course", "unit", "text")} for x in CM.standards(subject).values() if x["suneung"]]
            out[1].write_text(json.dumps({"subject": subject, "grade": data.get("meta", {}).get("grade", ""),
                                          "standards": listed_std}, ensure_ascii=False, indent=1), encoding="utf-8")
            for k, page in enumerate(doc, 1):
                png = dest / f"page_{k}.png"
                page.get_pixmap(dpi=dpi).save(png)
                out.append(png)
    except (OSError, RuntimeError) as e:
        raise ValueError(f"검토 묶음을 쓰지 못함: {dest} ({e})") from e
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="정답 가린 검토 묶음 만들기")
    ap.add_argument("subject", help="과목: " + "·".join(SUBJECTS))
    ap.add_argument("data", type=Path, help="자료 json")
    ap.add_argument("pdf", type=Path, help="문제지 PDF(make_mock이 저장한 것)")
    ap.add_argument("dest", type=Path, help="검토 폴더(회마다 새 폴더)")
    ap.add_argument("--dpi", type=int, default=110, help="쪽 그림 해상도(기본 110)")
    a = ap.parse_args()
    try:
        files = pack(a.subject, a.data, a.pdf, a.dest, a.dpi)
    except ValueError as e:
        print(f"틀림 · {e}")
        return 1
    print(f"검토 묶음 · {a.dest} · questions.json(문제지에 찍히는 칸만), standards.json(수능 출제 과목 성취기준), 쪽 그림 {len(files) - 2}장")
    return 0


if __name__ == "__main__":
    sys.exit(main())
