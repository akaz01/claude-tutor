"""만든 쪽을 PDF와 hwpx로 함께 저장한다.

사용법: python save.py <출력폴더/project> <저장폴더> <이름> [이름2 …] [--split 해설] [--replace] [--no-hangul]
        python save.py --batch <목록.json> [--replace] [--no-hangul]  (묶음 여럿을 한글 한 번으로: [{"project","folder","names","split"}])
          세트 꼴: names 대신 "set": "<세트 이름>", "outputs": 부분마다 [["학생용"|"강사용", "01 문제지"], …]
  이름: 지문(문항)마다 하나. 캔버스에 문서 목록이 있으면(영어) <이름>/강사용·학생용/<이름> 강사용·학생용 <문서>로 나누어 저장하고,
        없으면 줄마다 문서 하나이다(영어 예상은 문제 줄, 해설 줄의 둘).
  --split 말: 쪽 제목에 이 말이 든 쪽부터는 '<이름> - 해설지'로, 앞쪽은 '<이름> - 문제지'로 따로 저장한다(수학).
  --replace: 강사가 한글에서 고친 hwpx도 새것으로 바꾼다. 없으면 고친 파일은 건드리지 않고 멈춘다.
  --no-hangul: 한글을 켜지 않는다(쪽 수는 확인하지 않음). 자료를 고치는 동안에는 이것을 쓰고, 마지막 저장에서만 한글로 확인한다.
저장하기 전에 (1) 쪽의 글자·수식이 hwpx에 빠짐없이 있는지 (2) 한글이 있는 PC에서는 쪽 수가 같고 글자가 쪽마다 다 보이는지 보고,
넘치는 쪽만 조금 줄여 다시 만든다. 모두 통과해야 PDF와 hwpx를 함께 저장 폴더에 둔다.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import io
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from collections import Counter
from html import unescape
from pathlib import Path
from typing import Any, NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import CONTROL, MAKER, OUR_MAKERS, build  # noqa: E402
from emit import CIRCLED  # noqa: E402
from extract import FONT_DIR, FONT_FACES, Browser, board_rows, close_tab, open_page, read_open_page, read_pages  # noqa: E402

HERE = Path(__file__).resolve().parent
STEPS = [(0.97, 1.0), (0.95, 0.98), (0.93, 0.96), (0.90, 0.94), (0.87, 0.92)]          # 넘치는 쪽에 차례로 써 볼 (세로, 글자) 배율
LETTER = re.compile(r"[가-힣A-Za-z0-9]")
UNSEEN = "⁠​﻿­"              # 자리를 차지하지 않는 글자
SECURITY = Path(os.environ.get("LOCALAPPDATA", "")) / "HwpAutomationSecurity" / "Initialize-HwpAutomation.ps1"
TIMEOUT = 180                                    # 한글이 문서 하나를 여는 데 기다리는 시간(초)
BAD_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]|[ .]$|^(?:con|prn|aux|nul|com\d|lpt\d)(?:\.|$)', re.I)
PT = 0.75                                        # 1px = 0.75pt
HEAD_ROOM = 12                                   # 머리 아래로 더 보는 높이(pt)
RETRY_WAITS = (5, 20)                            # 잠깐 실패를 다시 하기 전 기다리는 초(두 번까지)
GIVE_UP = 3                                      # 잠깐 실패가 문서 이만큼 잇달아 나면 묶음을 멈춘다(브라우저가 거듭 죽음 등)
UNCHECKED = "쪽 수는 확인하지 못함"                # make_hwpx가 한글로 쪽을 확인하지 못했을 때 결과 글에 넣는 말
SAME_CHECKED = "앞서 확인한 것과 같은 내용"        # make_hwpx가 앞서 한글로 확인한 것과 같은 hwpx일 때 결과 글에 넣는 말
PASSING = re.compile(r"Timeout \d+ms exceeded|Target page, context or browser has been closed"
                     r"|Target crashed|Connection closed while reading from the driver")   # 뒤의 둘: 쪽 그리개·구동기가 죽음(메모리, 리뷰 11-26)


# 크롬은 스킬 안 글꼴을 Type3 꼴로 넣는다. garbage 3 이상(같은 객체 합치기)은 글꼴끼리 글자 모양을 섞어
# '홀수형'이 ' 수형', '통합사회'가 '통합사N'으로 찍혔다(12-12 검토에서 발견). 쓰지 않는 객체만 지운다.
PDF_GARBAGE = 2


def same_text(sources: list[str], doc: Any, what: str) -> None:
    """합친 PDF의 쪽마다 글자가 낱장과 같은지. 다르면 멈춘다(글자가 바뀐 PDF를 내보내지 않는다)."""
    for k, (want, sheet) in enumerate(zip(sources, doc), 1):
        if plain_letters(want) != plain_letters(sheet.get_text()):
            lost = plain_letters(want) - plain_letters(sheet.get_text())
            raise RuntimeError(f"{what} {k}쪽 글자가 합치면서 바뀜(빠진 글자 {''.join(lost.elements())[:30]})")


class Target(NamedTuple):
    name: str
    files: list[str]
    titles: list[str]


def save_pdf(project: Path, names: list[str], out: Path, shots: Path | None = None, browser: Browser | None = None) -> list[dict[str, Any]] | None:
    """쪽마다 PDF 한 쪽을 뽑아 out에 모은다. shots를 주면 같은 쪽을 연 김에 hwpx에 쓸 나무도 읽어 돌려준다
    (11-26 시간 기록: 쪽을 PDF용·hwpx용으로 두 번 열었음)."""
    import fitz
    own = browser is None
    browser = browser or Browser()
    doc, pages, tab, texts = fitz.open(), [], None, []
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    try:
        tab = browser.tab()
        for n, name in enumerate(names):
            open_page(tab, project, name)
            made = tab.pdf(width="794px", height="1123px", print_background=True, page_ranges="1", margin=dict.fromkeys(("top", "bottom", "left", "right"), "0"))
            with fitz.open(stream=io.BytesIO(made), filetype="pdf") as one:
                texts.append(one[0].get_text())
                doc.insert_pdf(one)
            if shots:
                pages.append(read_open_page(tab, n, name, shots))
        doc.save(str(out), deflate=True, garbage=PDF_GARBAGE)
        with fitz.open(out) as saved:
            same_text(texts, saved, out.name)
    finally:
        close_tab(tab)                                               # 실패해도 탭을 닫는다(리뷰 11-26)
        doc.close()
        if own:
            browser.reset()
    return pages if shots else None


# ---------------------------------------------------------------- 글자 확인

def letters(text: str) -> Counter:
    """빈칸을 뺀 모든 글자(동그라미 수는 수로)."""
    for k, mark in enumerate(CIRCLED, 1):
        text = text.replace(mark, str(k))
    return Counter(c for c in text if not c.isspace() and c not in UNSEEN)


def plain_letters(text: str) -> Counter:
    """한글·영문·숫자만(한글에서 뜬 PDF와 견줄 때. 수식과 기호는 글자 꼴이 달라질 수 있다)."""
    return Counter({c: n for c, n in letters(text).items() if LETTER.match(c)})


def hwpx_section(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        return z.read("Contents/section0.xml").decode("utf-8")


def hwpx_text(path: Path) -> str:
    xml = re.sub(r"<hp:footer .*?</hp:footer>", "", hwpx_section(path), flags=re.S)
    body = " ".join(re.findall(r"<hp:t>(.*?)</hp:t>", xml, re.S)) + " ".join(re.findall(r'composeText="([^"]*)"', xml))
    return unescape(re.sub(r"<[^>]+>", "", body))


def lost_letters(pages: list[dict[str, Any]], path: Path) -> dict[str, int]:
    """쪽에는 있는데 hwpx에 없는 글자(와 수식)."""
    lost = dict(letters(" ".join(p["letters"] for p in pages)) - letters(hwpx_text(path)))
    maths = sum(p["maths"] for p in pages) - hwpx_section(path).count("<hp:equation ")
    return {**lost, "수식": maths} if maths > 0 else lost


def check_source(pages: list[dict[str, Any]]) -> None:
    """hwpx로 옮기지 못하는 꼴이 쪽에 있으면 멈춘다."""
    for p in pages:
        if p["odd"]:
            raise ValueError(f"{p['name']}: hwpx로 옮기지 못하는 꼴 {', '.join(p['odd'])}")
        if bad := sorted({f"U+{ord(c):04X}" for c in CONTROL.findall(p["letters"])}):
            raise ValueError(f"{p['name']}: 자료에 문서에 쓸 수 없는 제어 글자 {', '.join(bad)}")


# ---------------------------------------------------------------- 한글에서 쪽 확인

def shell() -> str:
    return shutil.which("pwsh") or shutil.which("powershell") or ""


def running_hangul() -> dict[int, int]:
    """돌고 있는 작업 전용(자동화) 한글: 번호 → 켜진 때."""
    ask = ("Get-CimInstance Win32_Process -Filter \"Name='Hwp.exe'\" | Where-Object { $_.CommandLine -match '-Automation' } | "
           "ForEach-Object { '{0} {1}' -f $_.ProcessId, ([DateTimeOffset]$_.CreationDate).ToUnixTimeSeconds() }")
    seen = subprocess.run([shell(), "-NoProfile", "-Command", ask], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60).stdout
    return {int(pid): int(born) for pid, born in (line.split() for line in seen.splitlines() if line.strip())}


class Hangul:
    """쪽 확인에 쓰는 작업 전용 한글 하나. 처음 쓸 때 켜고, 저장 명령이 끝날 때 한 번만 끈다
    (한글은 꺼질 때 드물게 한컴 감시 창을 잘못 띄우므로 켜고 끄는 횟수를 줄인다)."""

    def __init__(self, use: bool = True) -> None:
        self.use = use
        self.proc: subprocess.Popen | None = None
        self.lines: queue.Queue[str] = queue.Queue()
        self.since = 0.0
        self.why = ""
        self.count = 0
        self.spent = 0.0                                  # 한글이 문서를 열고 PDF로 내보내는 데 쓴 시간(초)
        self.temp = tempfile.TemporaryDirectory(prefix="tutor_hangul_", ignore_cleanup_errors=True)
        self.folder = Path(self.temp.name)

    def __enter__(self) -> Hangul:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
        self.temp.cleanup()

    def checks(self) -> bool:
        """이 판에서 한글로 쪽을 확인하려 하는지. 무료판(hangul.ps1 없음)은 아니므로, 한글 확인 없는 기록도 그대로 쓴다(리뷰 11-28)."""
        return self.use and (HERE / "hangul.ps1").exists()

    def missing(self) -> str:
        """한글로 확인할 수 없는 까닭(할 수 있으면 빈 글)."""
        if not self.use:
            return "한글 확인을 껐으므로"
        if not (HERE / "hangul.ps1").exists():           # 무료판: 한글을 켜지 않는다(한글 판·허용창 문제를 피함, hwpx는 그대로 만듦)
            return "한글로 쪽을 확인하지 않는 판이라"
        if not SECURITY.exists():
            return "한글 자동화(보안 모듈)가 준비되지 않아"
        return self.why or ("" if shell() else "파워셸이 없어")

    def start(self) -> None:
        self.since = time.time()
        self.lines = queue.Queue()
        self.proc = subprocess.Popen([shell(), "-NoProfile", "-File", str(HERE / "hangul.ps1"), "-PidFile", str(self.folder / "pid.txt")],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
        threading.Thread(target=self.listen, args=(self.proc, self.lines), daemon=True).start()
        if self.answer() != "started":
            self.why = "한글을 시작하지 못해"
            self.close()

    @staticmethod
    def listen(proc: subprocess.Popen, lines: queue.Queue[str]) -> None:
        for line in proc.stdout:
            lines.put(line.strip().lstrip("\ufeff"))
        lines.put("error 한글이 끝남")

    def answer(self) -> str:
        try:
            return self.lines.get(timeout=TIMEOUT)
        except queue.Empty:
            closed = self.stop()
            raise RuntimeError(f"한글이 {TIMEOUT}초 안에 답하지 않음(" + ("작업용 한글은 닫음)" if closed else "작업용 한글을 닫지 못함: 작업 관리자에서 확인)")) from None

    def pdf(self, path: Path) -> tuple[Path | None, str]:
        """hwpx를 한글에서 PDF로. 확인할 수 없으면 (None, 까닭). 문서가 잘못되어 못 열면 멈춘다."""
        if why := self.missing():
            return None, why
        if not self.proc:
            self.start()
            if self.why:
                return None, self.why
        self.count += 1
        source, out = self.folder / f"{self.count}.hwpx", self.folder / f"{self.count}.pdf"
        shutil.copyfile(path, source)
        self.proc.stdin.write(f"{source}\t{out}\n")
        self.proc.stdin.flush()
        began = time.time()
        try:
            said = self.answer()
        finally:
            self.spent += time.time() - began
        if said != "ok" or not out.exists():
            if said == "error 한글이 끝남" or self.proc.poll() is not None:
                self.close()                              # 한글이 끝났을 때만 닫는다. 문서 하나가 잘못된 것이면 다음 문서에 그대로 쓴다
            raise RuntimeError(f"한글에서 열지 못함: {said.removeprefix('error ')}")
        return out, ""

    def close(self) -> None:
        """줄을 끝내면 한글이 스스로 닫힌다(Clear·Quit)."""
        proc, self.proc = self.proc, None
        if not proc:
            return
        try:
            proc.stdin.close()
            proc.wait(timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            self.proc = proc
            self.stop()

    def stop(self) -> bool:
        """답이 없을 때만: 우리가 적어 둔 번호(적기 전이면 그 뒤에 새로 뜬 하나)의 작업용 한글만 닫는다."""
        proc, self.proc = self.proc, None
        if proc:
            proc.kill()
            proc.wait(timeout=30)
        noted, running = self.folder / "pid.txt", running_hangul()
        ours = [int(x) for x in noted.read_text(encoding="utf-8-sig").split()] if noted.exists() else [pid for pid, born in running.items() if born >= int(self.since)]
        if len(ours) != 1 or ours[0] not in running:
            return not ours
        return subprocess.run(["taskkill", "/PID", str(ours[0]), "/F"], capture_output=True, timeout=60).returncode == 0


def has_head(sheet: Any, page: dict[str, Any]) -> bool:
    """종이 맨 위에 이 쪽의 머리 글자가 모두 있나."""
    import fitz
    mark = plain_letters(page["headText"])
    clip = fitz.Rect(0, 0, sheet.rect.width, page["headEnd"] * PT + HEAD_ROOM) if mark else sheet.rect
    return (mark or plain_letters(page["letters"][:80])) <= plain_letters(sheet.get_text(clip=clip))


def overflow(pdf: Path, pages: list[dict[str, Any]]) -> list[int]:
    """한 쪽을 넘친 쪽의 번호(0부터). 쪽마다 맨 위에 머리가 있으므로, 다음 쪽의 머리가 없는 종이는 앞 쪽이 넘친 것이다."""
    import fitz
    with fitz.open(pdf) as doc:
        if len(doc) == len(pages):
            return []
        out, at = [], -1
        for sheet in doc:
            if at + 1 < len(pages) and has_head(sheet, pages[at + 1]):
                at += 1
            else:
                out.append(max(at, 0))
        if at != len(pages) - 1 or not out:
            raise RuntimeError(f"한글에서 {len(doc)}쪽인데 {len(pages)}쪽이어야 하고, 어느 쪽이 다른지 찾지 못함")
    return sorted(set(out))


def unseen(pdf: Path, pages: list[dict[str, Any]]) -> dict[int, str]:
    """쪽(1부터) → 한글에서 떠 보면 종이에 보이지 않는 글자(꼬리말과 쪽 번호까지)."""
    import fitz
    out = {}
    with fitz.open(pdf) as doc:
        for k, (sheet, page) in enumerate(zip(doc, pages), 1):
            lost = plain_letters(f'{page["letters"]} {page["footText"]}') - plain_letters(sheet.get_text(clip=sheet.rect))
            if lost:
                out[k] = "".join(lost.elements())[:60]
    return out


class Checked:
    """한글로 이미 확인한 문서의 모음(출력 폴더의 파일). 같은 내용이면 한글을 다시 켜지 않는다."""

    def __init__(self, file: Path) -> None:
        self.file = file

    def all(self) -> dict[str, Any]:
        try:
            return json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def find(self, key: str) -> dict[int, tuple[float, float]] | None:
        """확인했을 때의 배율(확인한 적이 없으면 None)."""
        found = self.all().get(key)
        return None if found is None else {int(k): tuple(v) for k, v in found.items()}

    def keep(self, key: str, scales: dict[int, tuple[float, float]]) -> None:
        self.file.write_text(json.dumps({**self.all(), key: scales}), encoding="utf-8")


def fingerprint(path: Path) -> str:
    """줄이기 전 hwpx의 내용(본문과 모양)."""
    with zipfile.ZipFile(path) as z:
        return hashlib.sha256(z.read("Contents/section0.xml") + z.read("Contents/header.xml")).hexdigest()


def make_hwpx(project: Path, names: list[str], out: Path, title: str, work: Path, hangul: Hangul, checked: Checked,
              pages: list[dict[str, Any]] | None = None) -> str:
    """hwpx를 만들고 확인한 결과 한 줄. pages가 없으면 쪽을 새로 읽는다."""
    pages = pages if pages is not None else read_pages(project, names, work / "shots")
    check_source(pages)
    build(pages, out, title)
    key = fingerprint(out)
    scales, steps = checked.find(key) or {}, {}
    known = checked.find(key) is not None
    while True:
        if scales:
            build(pages, out, title, scales)
        if lost := lost_letters(pages, out):
            raise RuntimeError(f"hwpx에 빠진 글자 {lost}")
        done = f"한글에서 {len(pages)}쪽" + (f" (줄인 쪽 {sorted(k + 1 for k in scales)})" if scales else "")
        if known:
            return f"글자 확인함, {done} — {SAME_CHECKED}"
        pdf, why = hangul.pdf(out)
        if pdf is None:
            return f"글자 확인함, {why} {UNCHECKED}"
        over = overflow(pdf, pages)
        if not over:
            if hidden := unseen(pdf, pages):
                raise RuntimeError(f"한글에서 보이지 않는 글자 {hidden}")
            checked.keep(key, scales)
            return f"글자 확인함, {done}"
        for k in over:
            if steps.get(k, 0) >= len(STEPS):
                raise RuntimeError(f"{k + 1}쪽이 한글에서 한 쪽을 넘침")
            scales[k], steps[k] = STEPS[steps.get(k, 0)], steps.get(k, 0) + 1


# ---------------------------------------------------------------- 저장

def edited(path: Path) -> bool:
    """우리가 만든 뒤 한글에서 다시 저장한 hwpx인가(알 수 없으면 그렇다고 본다)."""
    try:
        with zipfile.ZipFile(path) as z:
            text = z.read("Contents/content.hpf").decode("utf-8")
        return not any(f'name="lastsaveby" content="text">{m}<' in text for m in OUR_MAKERS)
    except (OSError, KeyError, zipfile.BadZipFile):
        return True


def put(made: dict[Path, Path], replace: bool) -> None:
    """확인을 마친 파일들을 저장 폴더에 함께 둔다(하나라도 못 두면 아무것도 바꾸지 않는다)."""
    for out in made.values():
        if out.suffix == ".hwpx" and out.exists() and not replace and edited(out):
            raise RuntimeError(f"{out.name}은 한글에서 고친 파일이라 바꾸지 않음(다른 이름으로 저장하거나 --replace)")
        if out.exists():
            try:
                out.open("r+b").close()
            except OSError:
                raise RuntimeError(f"{out.name}이 열려 있어 바꿀 수 없음(닫고 다시)") from None
    for temp, out in made.items():
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(temp, out)


def check_names(names: list[str]) -> None:
    if bad := [n for n in names if not n or BAD_NAME.search(n)]:
        raise SystemExit(f'파일 이름으로 쓸 수 없는 이름(<>:"/\\|?*, 끝의 빈칸과 점): {", ".join(bad)}')
    if twice := [n for n, c in Counter(n.casefold() for n in names).items() if c > 1]:
        raise SystemExit(f"같은 이름이 둘 이상: {', '.join(twice)}")


SIDE_TAG = {"학생용": "학생", "강사용": "강사"}
LEAD_NO = re.compile(r"^(\d+)")

# 저장 꼴. FLAT이면 저장폴더(과목 폴더) 하나에 파일 이름으로만 나누고, 합본은 시험마다 통합본만 만든다
# (사용자 2026-12-12 "그냥 과목으로만 나누고 파일 이름으로 분류하자", 고른 안 "번호 먼저", "통합본만 남김").
FLAT = True


GROUPS = (("3 평가", ("변형문제", "동형문제", "실전예상", "문제지", "해설지")),        # 앞에서부터 처음 맞는 묶음
          ("2 복습", ("해석", "문장 요약", "단어 시험", "어법")),
          ("1 수업", ("원본 문제", "한 장 요약", "수업자료", "단어 목록", "지문분석")))


def group_of(title: str) -> str:
    """수업 흐름 묶음(사용자 2026-11-26 "세 묶음: 수업·복습·평가"): 수업 시간에 / 수업 뒤 워크북·과제 / 시험.
    강사는 수업자료(문장 분석)에 어법이 달려 있어 05-3 어법은 학생 연습지라 복습에 둔다. 파일 이름처럼 띄어쓰기가 없어도 알아본다."""
    flat = title.replace(" ", "")
    return next((g for g, words in GROUPS if any(w.replace(" ", "") in flat for w in words)), "1 수업")


EXAMS = {"27수능": ("2027", "수능", "고3")}                     # 세트 이름의 시험 → (학년도, 시험명, 학년)
SET_NAME = re.compile(r"^(?P<subject>\S+) (?P<exam>\d{2}수능) (?:(?P<no>\d+(?:~\d+)?)번|실전예상 (?P<mock>\d+)회)(?: (?P<kind>.+))?$")


def _parts(name: str) -> tuple[str, str, str] | None:
    """(시험 폴더, 세트 번호 부분, 유형). 꼴에 맞지 않으면 None."""
    m = SET_NAME.match(name)
    if not m or m["exam"] not in EXAMS:
        return None
    year, exam, grade = EXAMS[m["exam"]]
    part = f"실전예상{m['mock']}회" if m["mock"] else f"{m['no'].replace('~', '-')}번"
    return f"{m['subject']}-{year}_{exam}_{grade}", part, re.sub(r"\s+", "_", (m["kind"] or "").strip())


def _plain(name: str) -> str:
    return re.sub(r"\s+", "_", name.split(" - ")[0].strip())


def exam_folder(name: str) -> str:
    """맨 위 폴더: 과목-학년도_시험명_학년(사용자 2026-11-27 "과목-연도_시험이름_학년으로 하고 여기에서 강사용-학생용 폴더를 나눔").
    예: 영어 27수능 31번 빈칸 → 영어-2027_수능_고3."""
    p = _parts(name)
    return p[0] if p else _plain(name)


def set_key(name: str) -> str:
    """파일 이름 앞부분: 시험 폴더 + 번호(예: 영어-2027_수능_고3_31번, …_실전예상01회, 국어-2027_수능_고3_14-17번)."""
    p = _parts(name)
    return f"{p[0]}_{p[1]}" if p else _plain(name)


def set_folder(name: str) -> str:
    """세트 폴더: 번호 + 유형·제목(예: 31번_빈칸, 실전예상01회, 14-17번_독서_법)."""
    p = _parts(name)
    if not p:
        return _plain(name)
    return p[1] + (f"_{p[2]}" if p[2] else "")


def doc_file(name: str, side: str, title: str) -> str:
    """<시험 폴더>/<강사용|학생용>/<세트 폴더>/<1 수업|2 복습|3 평가>/<시험 폴더>_<번호>_<두 자리 번호><자료>_<강사|학생>
    (사용자 2026-11-27 최종 정리: "과목-연도_시험이름_학년으로 하고 여기에서 강사용-학생용 폴더를 나눔. 각 폴더에는 모든 문항에
    대한 통합본 1개, 그리고 분리된 자료 배치", 고른 안 "세트 폴더 + 묶음 폴더", "세트 합본도 둠", "새 꼴로 + 꼬리표 유지").
    강사용·학생용 폴더 맨 위에 통합본, 세트 폴더 맨 위에 세트 합본(bundle_pdfs)."""
    doc = LEAD_NO.sub(lambda m: f"{int(m[1]):02d}", title).replace(" ", "")
    tail = f"{set_key(name)}_{doc}_{SIDE_TAG.get(side, side)}"
    if FLAT:                                                       # 폴더 없이 이름만: <시험>_<번호>_<자료>_<강사|학생>
        return tail
    return f"{exam_folder(name)}/{side}/{set_folder(name)}/{group_of(title)}/{tail}"


def part_name(name: str, part: str) -> str:
    """--split으로 나눈 문서의 이름(문제지·해설지 등)."""
    return f"{name}_{part}" if FLAT else f"{name} - {part}"


def exam_of(stem: str) -> str | None:
    """<시험>_<번호>_<자료>_<강사|학생> 꼴 파일 이름의 시험 부분. 꼬리표나 번호 칸이 없으면 None(통합본에 넣지 않는다)."""
    parts = stem.rsplit("_", 3)
    if len(parts) != 4 or parts[3] not in SIDE_TAG.values() or not all(parts):
        return None
    return parts[0]


def bundle_name(key: str, tag: str) -> str:
    return f"{key}_합본_{tag}.pdf"


def whole_name(exam: str, tag: str) -> str:
    return f"{exam}_통합본_{tag}.pdf"


def set_order(folder: Path) -> tuple:
    """세트 차례: 번호 세트(작은 번호부터) → 실전예상."""
    m = re.match(r"^(\d+)", folder.name)
    return (0, int(m[1]), folder.name) if m else (1, 0, folder.name)


def merge_pdfs(out: Path, parts: list[Path], base: Path) -> bool:
    """parts를 이어 out에. 낱개가 out보다 새것이거나 넣을 목록이 달라졌으면 다시 만든다(리뷰 11-27). 목록은 PDF 정보(keywords)에.
    만들었으면 True."""
    import fitz
    listed = json.dumps([str(f.relative_to(base)).replace("\\", "/") for f in parts], ensure_ascii=False)
    if out.exists() and out.stat().st_mtime >= max(f.stat().st_mtime for f in parts) and bundle_list(out) == listed:
        return False
    doc, texts = fitz.open(), []
    for f in parts:
        with fitz.open(f) as one:
            texts += [sheet.get_text() for sheet in one]
            doc.insert_pdf(one)
    doc.set_metadata({**doc.metadata, "keywords": listed})
    temp = out.with_suffix(".tmp")
    doc.save(str(temp), deflate=True, garbage=PDF_GARBAGE)
    doc.close()
    try:
        with fitz.open(temp) as saved:
            same_text(texts, saved, out.name)
    except RuntimeError:
        temp.unlink(missing_ok=True)
        raise
    temp.replace(out)
    return True


def bundle_pdfs(folder: Path, exam: str) -> list[str]:
    """<시험 폴더>/<강사용|학생용>마다: 세트 폴더 맨 위에 세트 합본(묶음 차례 1 수업 → 2 복습 → 3 평가, 번호 차례),
    강사용·학생용 폴더 맨 위에 모든 세트를 이은 통합본 1개(세트 차례). 만든 파일 이름들을 돌려준다."""
    made = []
    for side, tag in SIDE_TAG.items():
        sidedir = folder / exam / side
        if not sidedir.is_dir():
            continue
        bundles = []
        for setdir in sorted((d for d in sidedir.iterdir() if d.is_dir()), key=set_order):
            parts = sorted((f for f in setdir.glob("*/*.pdf") if f.name.endswith(f"_{tag}.pdf")), key=lambda f: (f.parent.name, f.name))
            if not parts:
                continue
            out = setdir / bundle_name(parts[0].name.rsplit("_", 2)[0], tag)
            if merge_pdfs(out, parts, setdir):
                made.append(out.name)
            bundles.append(out)
        if bundles:
            out = sidedir / whole_name(exam, tag)
            if merge_pdfs(out, bundles, sidedir):
                made.append(out.name)
    return made


def flat_order(f: Path) -> tuple:
    """통합본 차례: 번호(작은 번호부터, 숫자가 아닌 번호는 뒤) → 자료 번호."""
    _, no, doc, _ = f.stem.rsplit("_", 3)
    m = LEAD_NO.match(no)
    return (0, int(m[1]), no, doc) if m else (1, 0, no, doc)


def flat_bundles(folder: Path, exam: str) -> list[str]:
    """저장폴더(과목 폴더)에서 이 시험의 낱개 PDF를 강사·학생마다 이어 <시험>_통합본_<강사|학생>.pdf 하나로. 세트 합본은 없다."""
    made = []
    for tag in SIDE_TAG.values():
        parts = sorted((f for f in folder.glob(f"*_{tag}.pdf")                      # 다른 시험의 통합본은 낱개가 아니다(리뷰 12-12)
                        if exam_of(f.stem) == exam and not f.name.endswith(f"_통합본_{tag}.pdf")), key=flat_order)
        if not parts:
            continue
        out = folder / whole_name(exam, tag)
        if merge_pdfs(out, parts, folder):
            made.append(out.name)
    return made


def bundles(folder: Path, exam: str) -> list[str]:
    """저장 꼴에 맞는 합본(FLAT: 시험마다 통합본만, 아니면 세트 합본 + 통합본)."""
    return flat_bundles(folder, exam) if FLAT else bundle_pdfs(folder, exam)


def bundle_targets(groups: list[tuple[Path, Path, list[Target], bool]]) -> list[tuple[Path, str]]:
    """합본을 만들 (저장폴더, 시험). FLAT은 파일 이름의 시험 부분, 아니면 맨 위 폴더(이름에 / 가 든 세트 저장만)."""
    if FLAT:
        found = {(folder, exam) for _, folder, jobs, _ in groups for t in jobs if (exam := exam_of(t.name))}
    else:
        found = {(folder, t.name.split("/")[0]) for _, folder, jobs, _ in groups for t in jobs if "/" in t.name}
    return sorted(found)


def bundle_list(pdf: Path) -> str:
    """합본에 넣은 낱개 목록(merge_pdfs가 PDF 정보에 적은 것). 읽지 못하면 빈 글(다시 만들게)."""
    import fitz
    try:
        with fitz.open(pdf) as d:
            return d.metadata.get("keywords") or ""
    except (RuntimeError, ValueError):
        return ""


def set_targets(docs: list[dict[str, Any]], boards: dict[str, Any], names: list[str]) -> list[Target]:
    """지문마다 여러 문서(파일 이름은 doc_file)."""
    count = max(d["set"] for d in docs) + 1
    if len(names) != count:
        raise SystemExit(f"이름 {len(names)}개, 지문 {count}개(지문마다 이름 하나)")
    check_names(names)
    out = []
    for d in docs:
        name, (side, title) = names[d["set"]], d["name"].split("/")
        out.append(Target(doc_file(name, side, title), d["files"], [boards[f]["title"] for f in d["files"]]))
    return out


def targets(project: Path, names: list[str], split: str) -> list[Target]:
    rows = board_rows(project)
    canvas = json.loads((project / "canvas.json").read_text(encoding="utf-8"))
    boards = canvas["boards"]
    if canvas.get("docs"):
        return set_targets(canvas["docs"], boards, names)
    titles = [[boards[f]["title"] for f in files] for files in rows]
    if len(rows) != len(names):
        raise SystemExit(f"이름 {len(names)}개, 캔버스의 줄 {len(rows)}개: " + " / ".join(f"{k}) {t[0]} … {t[-1]}" for k, t in enumerate(titles, 1)))
    check_names(names)
    if not split:
        return [Target(*x) for x in zip(names, rows, titles)]
    out = []
    for name, files, heads in zip(names, rows, titles):
        cut = next((k for k, t in enumerate(heads) if split in t), 0)
        if not cut:
            raise SystemExit(f"{name}: 쪽 제목 가운데 '{split}'이 없거나 첫 쪽부터라 나눌 수 없음({', '.join(heads)})")
        out += [Target(part_name(name, "문제지"), files[:cut], heads[:cut]),
                Target(part_name(name, "해설지" if split == "해설" else split), files[cut:], heads[cut:])]
    return out


def cache_folder(skill: Path = HERE.parent.parent) -> Path:
    """저장 기록 자리(결과물 폴더 밖에 둔다. 강사에게 나가는 파일에 섞이지 않게).
    스킬 폴더에 쓸 수 있으면 그 안 .cache, 못 쓰면(claude.ai는 스킬 폴더가 읽기 전용) 사용자 캐시 폴더."""
    for place in (skill / ".cache", Path.home() / ".cache" / "exam-prep", Path(tempfile.gettempdir()) / "exam-prep-cache"):
        try:
            place.mkdir(parents=True, exist_ok=True)
            probe = place / ".write_test"
            probe.write_bytes(b"")
            probe.unlink()
            return place
        except OSError:
            continue
    raise SystemExit("저장 기록을 둘 폴더를 만들 수 없음(스킬 폴더, 사용자 캐시, 임시 폴더 모두 쓰기 막힘)")


CACHE = cache_folder()
TOOL_SUFFIXES = (".py", ".hwpx", ".ps1")         # hwpx 폴더의 이 파일들(코드·골격·한글 확인)이 바뀌면 같은 쪽이어도 다시 저장한다


def content_key(project: Path, t: Target) -> str:
    """문서의 내용 지문: 쪽 그림 파일들 + 저장 도구 코드. 같으면 나오는 PDF·hwpx도 같다."""
    h = hashlib.sha256()
    for f in t.files:
        h.update(f.encode("utf-8") + b"\0" + (project / f).read_bytes() + b"\0")
    for tool in sorted(f for f in HERE.iterdir() if f.is_file() and f.suffix in TOOL_SUFFIXES):
        h.update(tool.name.encode("utf-8") + b"\0" + tool.read_bytes())
    h.update(fonts_key().encode("ascii"))
    return h.hexdigest()


@functools.cache
def fonts_key() -> str:
    """스킬 안 글꼴의 지문(tools/make_fonts.py로 글꼴을 다시 만들면 같은 쪽이어도 다시 저장한다, 리뷰 11-28). 한 번만 읽는다."""
    h = hashlib.sha256()
    for *_, name in FONT_FACES:
        path = FONT_DIR / name
        h.update(name.encode("utf-8") + b"\0" + (path.read_bytes() if path.is_file() else b"-"))
    return h.hexdigest()


class Saved:
    """저장해 둔 문서의 내용 지문과 파일 크기·시각(사용자 2026-11-26 "고칠게 없는 것도 다시 저장할 필요는 없잖아")."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or CACHE / "saved.json"
        try:
            self.seen = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.seen = {}

    @staticmethod
    def stamp(f: Path) -> list[int]:
        st = f.stat()
        return [st.st_size, st.st_mtime_ns]

    @staticmethod
    def where(outs: list[Path]) -> str:
        return str(outs[0].resolve()).casefold()

    def same(self, key: str, outs: list[Path], need_hangul: bool = True) -> bool:
        """지문이 같고, 결과물 파일이 그때 그대로 있으면(지우거나 손대지 않았으면) 참.
        본 저장(need_hangul)은 한글 확인을 마친 기록만, 임시 저장은 한글 없이 확인한 기록도 쓴다
        (11-26 임시 저장을 다시 돌리자 152개를 처음부터 다시 함). hangul 칸이 없는 옛 기록은 한글 확인을 마친 것."""
        rec = self.seen.get(self.where(outs))
        return bool(rec and rec["key"] == key and (rec.get("hangul", True) or not need_hangul)
                    and all(f.exists() for f in outs) and rec["stamps"] == [self.stamp(f) for f in outs])

    def keep(self, key: str, outs: list[Path], hangul: bool = True) -> None:
        self.seen[self.where(outs)] = {"key": key, "stamps": [self.stamp(f) for f in outs], "hangul": hangul}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.seen, ensure_ascii=False, indent=1), encoding="utf-8")


def save(project: Path, folder: Path, t: Target, replace: bool, hangul: Hangul, saved: Saved | None = None,
         browser: Browser | None = None) -> str:
    outs = [folder / f"{t.name}.pdf", folder / f"{t.name}.hwpx"]
    key = content_key(project, t)
    if saved and not replace and saved.same(key, outs, hangul.checks()):
        return "앞서 저장한 것과 같은 내용이라 건너뜀"
    begin, opened, waited = time.time(), hangul.count, hangul.spent
    with tempfile.TemporaryDirectory(prefix="tutor_save_", ignore_cleanup_errors=True) as temp:
        work = Path(temp)
        pdf, hwpx = work / "a.pdf", work / "a.hwpx"
        pages = save_pdf(project, t.files, pdf, work / "shots", browser)       # 쪽을 한 번 열어 PDF와 hwpx용 나무를 함께
        mid = time.time()
        result = make_hwpx(project, t.files, hwpx, t.name.split("/")[-1], work, hangul, Checked(CACHE / "hangul_checked.json"), pages)
        put({pdf: outs[0], hwpx: outs[1]}, replace)
    end = time.time()
    if saved:                                                         # 한글 확인을 마친 것만 본 저장도 건너뜀(앞서 한글로 확인한 같은 내용 포함)
        saved.keep(key, outs, hangul=UNCHECKED not in result and (hangul.use or SAME_CHECKED in result))
    times = {"pdf": round(mid - begin, 1), "hwpx": round(end - mid, 1), "hangul": round(hangul.spent - waited, 1), "opened": hangul.count - opened}
    log_time(t.name, times)
    return (f"PDF {len(t.files)}쪽({t.titles[0]} … {t.titles[-1]}), hwpx {result} "
            f"[PDF {times['pdf']}초, hwpx {times['hwpx']}초(한글 {times['hangul']}초, {times['opened']}번 엶)]")


def save_retrying(project: Path, folder: Path, t: Target, replace: bool, hangul: Hangul, saved: Saved | None,
                  browser: Browser | None = None) -> str:
    """잠깐 실패(브라우저 시간 넘김·닫힘)면 그 문서만 기다렸다가 다시 한다(11-26 다섯 문서). 다른 실패는 바로 알린다.
    다시 하기 전에 함께 쓰는 브라우저를 끈다(닫힌 브라우저를 다시 쓰지 않게, 다음에 쓸 때 새로 켬)."""
    for wait in RETRY_WAITS:
        try:
            return save(project, folder, t, replace, hangul, saved, browser)
        except Exception as e:  # noqa: BLE001 (브라우저 오류는 종류가 여럿이라 글로 가린다)
            if not PASSING.search(str(e)):
                raise
            print(f"{t.name}: 잠깐 실패해 {wait}초 뒤 다시 함 — {str(e).splitlines()[0]}", flush=True)
            if browser:
                browser.reset(e)
            time.sleep(wait)
    return save(project, folder, t, replace, hangul, saved, browser)


def log_time(name: str, times: dict[str, Any]) -> None:
    """어디서 시간이 드는지 나중에 보려고 남긴다(.cache/save_times.jsonl)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / "save_times.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), "name": name, **times}, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("project", nargs="?")
    args.add_argument("folder", nargs="?")
    args.add_argument("names", nargs="*")
    args.add_argument("--split", default="")
    args.add_argument("--replace", action="store_true")
    args.add_argument("--no-hangul", action="store_true")
    args.add_argument("--batch", default="", help='묶음 목록 json [{"project","folder","names","split"?,"replace"?}]: 한글을 한 번만 켜고 모두 저장')
    a = args.parse_args(argv)
    if a.batch:
        if a.project or a.split:
            raise SystemExit("--batch를 쓸 때는 project·folder·이름·--split을 따로 주지 않는다(목록 json에 적는다)")
        groups = batch_groups(Path(a.batch), a.replace)
    else:
        if not (a.project and a.folder and a.names):
            raise SystemExit("사용법: save.py <project> <저장폴더> <이름> … 또는 save.py --batch <목록.json>")
        groups = [(Path(a.project), Path(a.folder), targets(Path(a.project), a.names, a.split), a.replace)]
    failed, saved, streak = 0, Saved(), 0
    with Hangul(not a.no_hangul) as hangul, Browser() as browser:    # 한글과 브라우저는 모든 묶음에 걸쳐 한 번만 켠다
        for project, folder, jobs, replace in groups:
            for t in jobs:                                           # 저장 폴더는 put()이 만든다(못 만들면 그 문서만 실패)
                if streak >= GIVE_UP:                                # 브라우저가 거듭 죽으면 남은 문서마다 기다리지 않는다
                    failed += 1
                    print(f"{t.name}: 저장하지 못함 — 앞 문서들의 잠깐 실패로 멈춤", flush=True)
                    continue
                try:
                    print(f"{t.name}: {save_retrying(project, folder, t, replace, hangul, saved, browser)}", flush=True)
                    streak = 0
                except Exception as e:  # noqa: BLE001 (브라우저·PDF·한글의 오류가 나머지 저장을 막지 않게)
                    failed += 1
                    browser.reset(e)                                 # 실패한 문서의 브라우저를 다음 문서가 쓰지 않게
                    streak = streak + 1 if PASSING.search(str(e)) else 0
                    print(f"{t.name}: 저장하지 못함 — {str(e).splitlines()[0] if str(e) else type(e).__name__}", flush=True)
                    if streak == GIVE_UP:
                        print(f"잠깐 실패(브라우저)가 문서 {GIVE_UP}개에서 잇달아 나서 멈춤 → 메모리를 확인하고 다시 돌린다"
                              "(끝난 문서는 건너뜀)", flush=True)
    for folder, name in bundle_targets(groups):
        try:
            for made in bundles(folder, name):
                print(f"{name}: {made} 만듦", flush=True)
        except Exception as e:  # noqa: BLE001 (합본이 실패해도 낱개 저장은 그대로, 실패로 센다)
            failed += 1
            print(f"{name}: 합본을 만들지 못함 — {str(e).splitlines()[0] if str(e) else type(e).__name__}", flush=True)
    return 1 if failed else 0


def set_layout(project: Path, e: dict[str, Any]) -> list[Target]:
    """세트 꼴 저장(사용자 2026-11-26 "파일명을 체계적으로" → 모든 과목 영어 세트 꼴):
    "set": "수학 27수능 12번 …", "outputs": 캔버스 부분(줄, --split이면 줄마다 문제지·해설지)마다 [[쪽, 자료 이름], …].
    한 부분을 여러 곳에 둘 수 있다(문제지를 학생용과 강사용에 함께). null인 부분은 이 세트에 넣지 않는다.
    파일은 <set>/<쪽>/<번호 자료> - <set> [학생|강사]. set은 영어처럼 "<과목> 27수능 <번호> <제목>"(시험이 앞)."""
    canvas = json.loads((project / "canvas.json").read_text(encoding="utf-8"))
    if canvas.get("docs"):
        raise SystemExit("문서 목록이 있는 캔버스(영어 세트)는 set·outputs 없이 names로 저장한다")
    rows = board_rows(project)
    parts = targets(project, [f"부분{i + 1}" for i in range(len(rows))], e.get("split", ""))
    outs, name = e.get("outputs"), str(e["set"])
    if not isinstance(outs, list) or len(outs) != len(parts):
        raise SystemExit(f"outputs {len(outs) if isinstance(outs, list) else 0}개, 캔버스 부분 {len(parts)}개: "
                         + " / ".join(f"{i}) {t.titles[0]} … {t.titles[-1]}" for i, t in enumerate(parts, 1)))
    check_names([name])
    out: list[Target] = []
    for part, pairs in zip(parts, outs):
        if pairs is None:                                             # 이 세트에 넣지 않는 부분(한 캔버스에 지문이 여럿일 때)
            continue
        if not pairs or any(not isinstance(x, list) or len(x) != 2 or x[0] not in SIDE_TAG for x in pairs):
            raise SystemExit(f"outputs의 한 칸은 [[\"학생용\"|\"강사용\", \"01 자료\"], …] 꼴이어야 함: {pairs}")
        if bad := [t for _, t in pairs if not t or BAD_NAME.search(t)]:
            raise SystemExit(f"파일 이름으로 쓸 수 없는 자료 이름: {', '.join(bad)}")
        out += [Target(doc_file(name, side, title), part.files, part.titles) for side, title in pairs]
    if not out:
        raise SystemExit("outputs가 모두 null이라 저장할 것이 없음")
    return out


def batch_groups(path: Path, replace_all: bool) -> list[tuple[Path, Path, list[Target], bool]]:
    """묶음 목록 json을 읽어, 한글을 켜기 전에 모든 묶음의 이름·쪽 목록을 먼저 확인한다(하나라도 틀리면 아무것도 저장하지 않음)."""
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SystemExit(f"묶음 목록을 읽지 못함: {path} ({e})") from None
    if not isinstance(entries, list) or not entries:
        raise SystemExit(f"묶음 목록은 비지 않은 목록이어야 함: {path}")
    groups, seen = [], {}
    base = path.resolve().parent                                     # 목록 안의 상대 경로는 목록 파일 자리에서 푼다
    for k, e in enumerate(entries, 1):
        if not isinstance(e, dict) or not e.get("project") or not e.get("folder") or not (e.get("names") or e.get("set")):
            raise SystemExit(f"묶음 목록 {k}번째: project·folder와 names(또는 set·outputs)가 있어야 함")
        if not isinstance(e.get("names", []), list) or not isinstance(e.get("split", ""), str):
            raise SystemExit(f"묶음 목록 {k}번째: names는 목록, split은 글이어야 함")
        project, folder = base / e["project"], base / e["folder"]
        try:
            jobs = (set_layout(project, e) if e.get("set") else targets(project, [str(n) for n in e["names"]], e.get("split", "")))
        except SystemExit as err:
            raise SystemExit(f"묶음 목록 {k}번째({project}): {err}") from None
        for t in jobs:
            key = (str(folder.resolve()).casefold(), t.name.casefold())
            if key in seen:
                raise SystemExit(f"묶음 목록 {seen[key]}번째와 {k}번째가 같은 파일로 저장됨: {folder / t.name}")
            seen[key] = k
        groups.append((project, folder, jobs, replace_all or bool(e.get("replace"))))
    return groups


if __name__ == "__main__":
    sys.exit(main())
