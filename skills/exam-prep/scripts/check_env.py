"""쓰는 곳 점검: 어디서 돌아가는지(claude.ai, Claude Code), 자료를 만드는 데 필요한 것이 있는지, 결과물을 어디에 둘지 알려 준다.

    python scripts/check_env.py              # 점검하고, 빠진 꾸러미·브라우저는 묻지 않고 설치한 뒤 다시 점검 (다 있으면 끝내기 번호 0, 그래도 빠진 것이 있으면 1)
    python scripts/check_env.py --no-install # 점검만
    python scripts/check_env.py --project <작업 폴더>   # Claude Code: 강사가 Claude Code를 연 폴더 아래에 결과물을 둔다

필요한 것: 파이썬 3.11 이상, playwright, pymupdf, 쪽을 그릴 브라우저(엣지, 크롬, 크로미엄), 스킬 안 글꼴(assets/fonts, 인터넷에서 받지 않음).
결과물 자리: claude.ai는 /mnt/user-data/outputs(앱에 내려받기 단추가 생김), Claude Code는 지금 작업 폴더 아래 시험대비자료.
"""
from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
CLAUDE_AI_DATA = Path("/mnt/user-data")
OUTPUT_FOLDER = "시험대비자료"
PACKAGES = {"playwright": "playwright", "fitz": "pymupdf"}         # 불러올 이름 → 설치할 이름
FONT_DIR = HERE.parent / "assets" / "fonts"
FONT_FILES = ("NotoSansKR.woff2", "NotoSerifKR.woff2", "STIXTwoMath.woff2",       # hwpx/extract.py의 FONT_FACES와 같다(시험)
              "Tinos-Regular.woff2", "Tinos-Bold.woff2", "Tinos-Italic.woff2")
MIN_PYTHON = (3, 11)
NOT_INSTALLABLE = ("파이썬", "글꼴(스킬 안)", "결과물 자리")        # 설치 명령으로 채울 수 없는 것


class Check(NamedTuple):
    name: str
    ok: bool
    detail: str


def place(data: Path = CLAUDE_AI_DATA) -> str:
    """Claude 데스크톱 앱(claude.ai)의 코드 실행 칸이면 'claude.ai', 아니면 'Claude Code'."""
    return "claude.ai" if data.is_dir() else "Claude Code"


def project_folder(given: str | None = None, cwd: Path | None = None, skill: Path = HERE.parent) -> Path:
    """Claude Code에서 결과물을 둘 바탕 폴더: 강사가 Claude Code를 연 작업 폴더(--project).
    주지 않았으면 지금 폴더, 다만 스킬 폴더 안이면(플러그인 설치 자리에 섞이지 않게) 사용자 폴더."""
    if given:
        return Path(given).expanduser().resolve()
    here = (cwd or Path.cwd()).resolve()
    skill = skill.resolve()
    if here == skill or skill in here.parents:
        return Path.home()
    return here


def folders(where: str, project: Path | None = None) -> tuple[Path, Path]:
    """(결과물 저장 자리, 중간 파일 자리). 자료마다 이 아래에 '<자료 이름>' 폴더를 둔다."""
    if where == "claude.ai":
        return CLAUDE_AI_DATA / "outputs", Path("/tmp/exam-prep")
    base = (project or project_folder()) / OUTPUT_FOLDER
    return base, base / "_작업"


def check_python(version: tuple[int, ...] = tuple(sys.version_info[:3])) -> Check:
    shown = ".".join(map(str, version))
    if tuple(version[:2]) >= MIN_PYTHON:
        return Check("파이썬", True, shown)
    return Check("파이썬", False, f"{shown} (3.11 이상이 필요함)")


def check_packages() -> list[Check]:
    out = []
    for module, package in PACKAGES.items():
        found = importlib.util.find_spec(module) is not None
        out.append(Check(package, found, "있음" if found else "없음"))
    return out


def check_browser() -> Check:
    """쪽을 그릴 브라우저를 실제로 한 번 열어 본다(자료 생성기와 같은 차례)."""
    if importlib.util.find_spec("playwright") is None:
        return Check("브라우저", False, "playwright가 없어 확인하지 못함")
    sys.path.insert(0, str(HERE / "hwpx"))
    from extract import launch  # noqa: PLC0415 (playwright가 있을 때만 불러옴)
    from playwright.sync_api import sync_playwright  # noqa: PLC0415
    try:
        with sync_playwright() as pw:
            browser = launch(pw)
            name = f"{browser.browser_type.name} {browser.version}"
            browser.close()
        return Check("브라우저", True, name)
    except Exception as e:  # noqa: BLE001 (브라우저마다 다른 오류)
        return Check("브라우저", False, str(e).splitlines()[0][:200])


def check_fonts(folder: Path = FONT_DIR) -> Check:
    """쪽의 글꼴이 스킬 안에 다 있는지(woff2 꼴인지까지). 없으면 생성기가 멈춘다."""
    bad = []
    for name in FONT_FILES:
        try:
            with open(folder / name, "rb") as f:
                if f.read(4) != b"wOF2":
                    bad.append(name)
        except OSError:
            bad.append(name)
    if bad:
        return Check("글꼴(스킬 안)", False, "없거나 깨짐: " + ", ".join(bad))
    return Check("글꼴(스킬 안)", True, f"{len(FONT_FILES)}개 있음")


def check_output(folder: Path) -> Check:
    """결과물 자리를 만들고 파일을 쓸 수 있는지(폴더는 여기서 스스로 만든다)."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / ".exam-prep-write-test"
        probe.write_bytes(b"")
        probe.unlink()
        return Check("결과물 자리", True, str(folder))
    except OSError as e:
        return Check("결과물 자리", False, f"{folder} 에 쓸 수 없음 ({type(e).__name__})")


def run(command: list[str]) -> bool:
    print("실행:", " ".join(command), flush=True)
    return subprocess.run(command, check=False).returncode == 0


def browser_opens() -> bool:
    """새 프로세스에서 생성기와 같은 차례로 브라우저를 열어 본다(방금 설치한 playwright도 보이게)."""
    probe = ("import sys; sys.path.insert(0, sys.argv[1]); from extract import driver, launch; "
             "launch(driver()).close()")
    try:
        return subprocess.run([sys.executable, "-c", probe, str(HERE / "hwpx")], check=False,
                              capture_output=True, timeout=180).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def install() -> None:
    """빠진 꾸러미를 pip으로 설치하고, 브라우저가 열리지 않을 때만 크로미엄을 내려받는다(약 150MB).
    시스템 파이썬(claude.ai, 리눅스·맥)이 막으면 --break-system-packages를 붙여 다시 해 본다. 설치 결과는 main이
    새 프로세스로 다시 점검한다(새로 생긴 사용자 site 폴더는 지금 프로세스에서 보이지 않을 수 있음)."""
    missing = [package for module, package in PACKAGES.items() if importlib.util.find_spec(module) is None]
    if missing:
        pip = [sys.executable, "-m", "pip", "install", "--quiet", *missing]
        if not run(pip):
            run([*pip, "--break-system-packages"])
    if not browser_opens():
        run([sys.executable, "-m", "playwright", "install", "chromium"])


def checks(output: Path) -> list[Check]:
    return [check_python(), *check_packages(), check_browser(), check_fonts(), check_output(output)]


def report(where: str, found: list[Check], output: Path, work: Path) -> str:
    lines = [f"쓰는 곳: {where}"]
    lines += [f"  {'✓' if c.ok else '✗'} {c.name}: {c.detail}" for c in found]
    lines.append(f"결과물 저장 자리: {output}/<자료 이름>/")
    lines.append(f"중간 파일 자리: {work}/<자료 이름>/")
    if where == "claude.ai":
        lines.append("저장한 뒤 파일을 강사에게 보여 주면 앱에 내려받기 단추가 생긴다.")
    bad = [c.name for c in found if not c.ok]
    if bad:
        installable = [name for name in bad if name not in NOT_INSTALLABLE]
        lines.append(f"빠진 것: {', '.join(bad)}" + (" → 설치해도 채워지지 않았다. 무엇이 없는지 강사에게 그대로 알리고 멈춘다."
                                                      if installable else ""))
        if "글꼴(스킬 안)" in bad:
            lines.append("글꼴은 설치로 채울 수 없다. 스킬 파일이 빠진 것이므로 스킬을 다시 올리거나 설치해 달라고 알리고 멈춘다.")
    else:
        lines.append("모두 준비됨.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="쓰는 곳 점검")
    parser.add_argument("--no-install", action="store_true", help="점검만 하고 설치하지 않는다")
    parser.add_argument("--install", action="store_true", help="(예전 이름, 지금은 늘 설치함)")
    parser.add_argument("--project", help="Claude Code를 연 작업 폴더(결과물은 그 아래 시험대비자료)")
    a = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    where = place()
    output, work = folders(where, project_folder(a.project) if where == "Claude Code" else None)
    found = checks(output)
    if not a.no_install and any(not c.ok and c.name not in NOT_INSTALLABLE for c in found):
        # 빠진 꾸러미·브라우저는 묻지 않고 설치한 뒤 새 프로세스로 다시 점검한다(사용자 11-28 "알아서 설치해줘")
        print("빠진 것을 설치함: " + ", ".join(c.name for c in found if not c.ok), flush=True)
        install()
        again = [sys.executable, str(Path(__file__).resolve()), "--no-install", *(["--project", a.project] if a.project else [])]
        return subprocess.run(again, check=False).returncode
    print(report(where, found, output, work))
    return 0 if all(c.ok for c in found) else 1


if __name__ == "__main__":
    raise SystemExit(main())
