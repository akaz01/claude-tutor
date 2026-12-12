"""수능 꼴 실전 모의고사 한 회를 한 명령으로: 공통 검사·검산 → 문제지·해설지 짜기 → 넘침 검사 → PDF·hwpx 저장.

사용법(스킬 폴더에서):
  python scripts/suneung/make_mock.py <국어|수학|영어|한국사|통합사회|통합과학> <자료.json> <저장폴더>
         [--verify <검산.py>] [--name "<저장 이름>"] [--title "<맨 위 시험 이름>"] [--work <중간 폴더>] [--replace] [--no-hangul]
         [--no-exam-marks] [--per-col <수>] [--compact]

  영어 밖 과목: 먼저 공통 검사(check_mock.py: 번호·선지·정답 꼴·배점·정답 고르게·ㄱㄴㄷ 판정·오답 풀이)를 통과해야 한다.
  수학·통합과학: --verify가 꼭 있어야 한다. `python <검산.py> <자료.json>`이 끝내기 번호 0이어야 다음으로 간다
                 (본보기 examples/suneung/math/verify_mock.py, examples/suneung/science/verify_mock.py).
  통합사회·국어·한국사: --verify를 주면 그것도 돌린다(통합사회 본보기 examples/suneung/social/verify_mock.py).
  영어: <자료.json>은 mock_<회>.json. 같은 폴더의 passage_*.json까지 validate_passage·check_mock·check_all로 검사한다.
  --name     저장 이름 앞부분(기본 default_name). 결과는 문제지·해설지의 PDF·hwpx 네 파일(이름 꼴은 file_names: "<이름>_문제지", "<이름>_해설지").
  --work     중간 파일(캔버스·쪽 그림)을 둘 폴더. 주지 않으면 임시 폴더에 두고 끝나면 지운다.
  --replace  같은 이름의 결과(강사가 한글에서 고친 hwpx 포함)를 새것으로 바꾼다. 없으면 이미 있을 때 멈춘다(다른 회차를 덮지 않게).
  --no-hangul  한글로 쪽 수를 확인하지 않는다(자료를 고치는 동안).
  --no-exam-marks, --per-col, --compact  학원 시험지 조판 선택: 문제지에만 넘긴다(suneung_sheet.add_layout_args).

한 단계라도 실패하면 까닭을 보이고 끝내기 번호 1로 끝나며, 저장폴더에는 아무것도 두지 않는다.
두 문서를 중간 폴더에 먼저 저장하고 둘 다 확인을 마쳐야 저장폴더로 함께 옮긴다(두 문서의 판이 어긋나지 않게).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SUBJECTS = ("국어", "수학", "영어", "한국사", "통합사회", "통합과학")
MUST_VERIFY = {"수학": "math", "통합과학": "science"}   # 검산 파일이 꼭 있어야 하는 과목 → 본보기 폴더
KINDS = (("문제지", "suneung_sheet.py"), ("해설지", "suneung_key.py"))
BAD_NAME = re.compile(r'[\\/:*?"<>|]')
STAGE = SKILL / ".cache" / "suneung_stage"        # 두 문서를 먼저 저장하는 자리(save.py의 .cache와 같은 곳, 배포판에서 빠짐)
TAIL_LINES = 12
# 실패 까닭 줄: 검산 "틀림", 영어 검사 "고칠 것 ·", "실패 ·", 검사 묶음 "== … · 문제 N건"과 "  [검사 이름] 내용". 알림 줄은 실패가 아니다.
FAIL_LINE = re.compile(r"틀림|실패|오류|멈춤|Error|고칠 것|문제 \d+건|다름|^\s+\[")


class StepFailed(Exception):
    """한 단계가 실패함(메시지는 강사에게 그대로 보인다)."""


def run(args: list[str], what: str) -> str:
    """스킬 폴더에서 파이썬 명령을 돌려 표준 출력을 돌려준다. 실패하면 출력의 끝부분을 까닭으로 붙인다."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run([sys.executable, *args], cwd=SKILL, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
    except OSError as e:
        raise StepFailed(f"{what} 실패: 실행할 수 없음({e})") from e
    if done.returncode != 0:
        raise StepFailed(f"{what} 실패(끝내기 번호 {done.returncode})\n{why_failed(done.stdout + done.stderr)}")
    return done.stdout.strip()


def why_failed(output: str) -> str:
    """실패 까닭 줄을 먼저, 그 뒤에 끝 몇 줄. 검산은 줄이 길어 끝만 보이면 틀린 문항이 가려진다."""
    lines = output.strip().splitlines()
    marked = [s for s in lines if FAIL_LINE.search(s)][:TAIL_LINES * 2]
    tail = [s for s in lines[-TAIL_LINES:] if s not in marked]
    return "\n".join(marked + (["…"] if marked and tail else []) + tail)


def verify(subject: str, data: Path, checker: Path | None) -> None:
    if subject == "영어":
        folder = data.parent
        passages = sorted(folder.glob("passage_*.json"))
        if not passages:
            raise StepFailed(f"영어 지문 자료(passage_*.json)가 {folder}에 없음")
        try:
            items = json.loads(data.read_text(encoding="utf-8"))["items"]
        except (OSError, ValueError, KeyError) as e:
            raise StepFailed(f"영어 문항 자료를 읽지 못함: {data} ({e})") from e
        if written := [str(it.get("no", "?")) for it in items if "subs" in it]:          # 조판기(gen_mock)와 같은 기준
            raise StepFailed(f"수능 꼴 영어에는 서술형이 없음: {', '.join(written)}번을 선택형으로 바꾼다")
        for p in passages:
            run(["scripts/english/validate_passage.py", str(p)], f"영어 지문 검사({p.name})")
        run(["scripts/english/check_mock.py", str(data)], "영어 문항 검사")
        run(["scripts/english/check_all.py", "all", "--data", str(folder)], "영어 검사 묶음")
        return
    for line in run([str(HERE / "check_mock.py"), subject, str(data)], f"{subject} 공통 검사").splitlines():
        if line.startswith("알림"):                  # 멈추지 않는 알림(선지 차례, 건너뛸 수 있는 핵심 보기)은 보여 준다
            print(f"[{subject}] {line}", flush=True)
    if checker is None:
        if subject in MUST_VERIFY:
            raise StepFailed(f"{subject}는 검산 파일이 있어야 함(--verify). 본보기: examples/suneung/{MUST_VERIFY[subject]}/verify_mock.py")
        return
    if not checker.is_file():
        raise StepFailed(f"검산 파일이 없음: {checker}")
    run([str(checker), str(data)], f"{subject} 검산")


def typeset(subject: str, data: Path, work: Path, title: str, layout: list[str] | None = None) -> dict[str, Path]:
    projects = {}
    for kind, tool in KINDS:
        out = work / kind
        extra = (layout or []) if kind == "문제지" else []          # 조판 선택(교시·홀수형 빼기 등)은 문제지에만
        run([str(HERE / tool), subject, str(data), str(out), *(["--title", title] if title else []), *extra], f"{subject} {kind} 짜기")
        run(["scripts/check_pages.py", str(out / "png"), str(out / "project")], f"{subject} {kind} 넘침 검사")
        projects[kind] = out / "project"
    return projects


def save_module():
    """scripts/hwpx/save.py(저장 꼴 FLAT, 고친 hwpx 알아보기)."""
    hwpx_dir = str(SKILL / "scripts" / "hwpx")
    if hwpx_dir not in sys.path:
        sys.path.insert(0, hwpx_dir)
    import save
    return save


def file_names(name: str) -> list[str]:
    """두 문서의 저장 이름. 무료판(save.FLAT)은 <이름>_문제지처럼 파일 이름으로 나눈다(사용자 12-12)."""
    flat = save_module().FLAT
    return [f"{name}_{kind}" if flat else f"{name} {kind}" for kind, _ in KINDS]


def default_name(subject: str) -> str:
    return f"{subject}-실전모의고사" if save_module().FLAT else f"{subject} 실전 모의고사"


def edited_outputs(dest: Path, names: list[str]) -> list[str]:
    """저장 폴더에 있는 hwpx 가운데 강사가 한글에서 고친 것."""
    edited = save_module().edited
    return [f"{n}.hwpx" for n in names if (dest / f"{n}.hwpx").exists() and edited(dest / f"{n}.hwpx")]


def outputs(folder: Path, names: list[str]) -> list[Path]:
    return [folder / f"{n}{ext}" for n in names for ext in (".pdf", ".hwpx")]


def busy(paths: list[Path]) -> list[str]:
    """이미 있는 파일 가운데 다른 프로그램(한글, PDF 보기)이 열고 있어 바꿀 수 없는 것."""
    out = []
    for p in paths:
        if p.exists():
            try:
                with open(p, "r+b"):
                    pass
            except OSError:
                out.append(p.name)
    return out


def check_dest(dest: Path, names: list[str], replace: bool) -> list[Path]:
    """저장폴더에 둘 네 파일. 같은 이름이 이미 있으면(--replace 없이) 또는 열려 있어 바꿀 수 없으면 멈춘다."""
    finals = outputs(dest, names)
    there = [p.name for p in finals if p.exists()]
    if there and not replace:
        touched = edited_outputs(dest, names)
        why = ("한글에서 고친 hwpx가 있음: " + ", ".join(touched)) if touched else ("같은 이름의 결과가 이미 있음(다른 회차일 수 있음): " + ", ".join(there))
        raise StepFailed(why + ". 바꿔도 되면 --replace를 붙이거나 다른 --name·저장폴더를 주세요. 두 문서 모두 저장하지 않았습니다.")
    if locked := busy(finals):
        raise StepFailed("다른 프로그램이 열고 있어 바꿀 수 없음: " + ", ".join(locked) + ". 닫고 다시 돌리세요. 두 문서 모두 저장하지 않았습니다.")
    return finals


def save(projects: dict[str, Path], dest: Path, name: str, work: Path, replace: bool, hangul: bool) -> str:
    """두 문서를 작업 폴더에 먼저 저장하고, 둘 다 확인을 마치면 저장폴더로 함께 옮긴다(한 문서만 새 판이 되지 않게)."""
    names = [n for n, (kind, _) in zip(file_names(name), KINDS) if kind in projects]
    finals = check_dest(dest, names, replace)
    stage = STAGE / name                         # 저장 이름마다 한 자리: 저장 기록(save.py의 .cache)이 돌릴 때마다 쌓이지 않게
    shutil.rmtree(stage, ignore_errors=True)
    batch = work / "batch.json"
    entries = [{"project": str(p), "folder": str(stage), "names": [n]} for p, n in zip(projects.values(), names)]
    batch.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    report = run(["scripts/hwpx/save.py", "--batch", str(batch), *([] if hangul else ["--no-hangul"])], "저장")
    made = outputs(stage, names)
    if missing := [p.name for p in made if not p.is_file()]:
        raise StepFailed(f"만들지 못한 파일: {', '.join(missing)}. 두 문서 모두 저장폴더에 옮기지 않았습니다.\n{report}")
    check_dest(dest, names, replace)             # 저장하는 몇 분 사이에 강사가 옛 파일을 열었을 수 있다
    move_all(made, finals)
    return report.replace(str(stage), str(dest))


def move_all(made: list[Path], finals: list[Path]) -> None:
    """네 파일을 함께 옮긴다. 하나라도 못 옮기면 옮긴 것을 지우고 옛 파일을 되돌린다(문제지만 새 판이 되지 않게)."""
    finals[0].parent.mkdir(parents=True, exist_ok=True)
    kept: list[tuple[Path, Path]] = []           # (옛 파일 사본 자리, 원래 자리)
    moved: list[Path] = []
    try:
        for dst in finals:
            if dst.exists():
                old = dst.with_name(dst.name + ".old")
                os.replace(dst, old)
                kept.append((old, dst))
        for src, dst in zip(made, finals):
            shutil.move(str(src), str(dst))
            moved.append(dst)
    except OSError as e:
        for dst in moved:
            dst.unlink(missing_ok=True)
        for old, dst in kept:
            os.replace(old, dst)
        raise StepFailed(f"저장폴더로 옮기지 못함({e}). 옛 파일을 그대로 두었습니다. 열려 있는 파일을 닫고 다시 돌리세요.") from e
    for old, _ in kept:
        old.unlink(missing_ok=True)


def make(a: argparse.Namespace, work: Path) -> None:
    data = a.data.resolve()
    if not data.is_file():
        raise StepFailed(f"자료 파일이 없음: {data}")
    name = a.name or default_name(a.subject)
    if BAD_NAME.search(name) or name != name.strip() or name.endswith("."):
        raise StepFailed(f"파일 이름으로 쓸 수 없는 저장 이름: {name!r} (\\ / : * ? \" < > | 와 끝의 빈칸·마침표를 뺀다)")
    check_dest(a.dest.resolve(), file_names(name), a.replace)     # 오래 걸리는 조판 전에 먼저
    print(f"[{a.subject}] 검산", flush=True)
    verify(a.subject, data, a.verify.resolve() if a.verify else None)
    print(f"[{a.subject}] 문제지·해설지 짜기, 넘침 검사", flush=True)
    from suneung_sheet import layout_args
    projects = typeset(a.subject, data, work, a.title, layout_args(a))
    print(f"[{a.subject}] 저장", flush=True)
    print(save(projects, a.dest.resolve(), name, work, a.replace, not a.no_hangul))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="수능 꼴 실전 모의고사 문제지·해설지 만들기")
    ap.add_argument("subject", choices=SUBJECTS, metavar="과목", help=", ".join(SUBJECTS))
    ap.add_argument("data", type=Path, help="자료 json(영어는 mock_<회>.json)")
    ap.add_argument("dest", type=Path, help="PDF·hwpx를 둘 폴더")
    ap.add_argument("--verify", type=Path, help="검산 파일(수학·통합과학은 꼭, 다른 과목은 있으면)")
    ap.add_argument("--name", default="", help="저장 이름 앞부분")
    ap.add_argument("--title", default="", help="문제지 맨 위 시험 이름")
    ap.add_argument("--work", type=Path, help="중간 파일 폴더(주지 않으면 임시)")
    ap.add_argument("--replace", action="store_true", help="같은 이름의 결과(한글에서 고친 hwpx 포함)를 바꿈")
    ap.add_argument("--no-hangul", action="store_true", help="한글로 쪽 수를 확인하지 않음")
    from suneung_sheet import add_layout_args, check_layout
    add_layout_args(ap)
    a = ap.parse_args()
    check_layout(a.subject, a.per_col, a.compact)                  # 검산 전에 조판 선택부터 확인
    try:
        if a.work:
            a.work.mkdir(parents=True, exist_ok=True)
            make(a, a.work.resolve())
        else:
            with tempfile.TemporaryDirectory(prefix="suneung_", ignore_cleanup_errors=True) as tmp:
                make(a, Path(tmp))
    except StepFailed as e:
        print(f"[{a.subject}] 멈춤: {e}")
        return 1
    print(f"[{a.subject}] 끝: 모두 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
