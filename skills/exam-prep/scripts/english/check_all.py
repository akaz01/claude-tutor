"""검사 묶음 실행기: 한 지문의 모든 자료 검사를 한 번에.

사용법: python check_all.py <번호>[,<번호>…]|all [--data <자료 폴더>]   (--data가 없으면 지금 폴더)
  (0) 번호를 직접 주었는데 그 번호의 자료 파일이 하나도 없으면 문제
  (1) 있던 검사: 지문 자료(validate_passage) · 변형 점검(check_variants) · 변형 강의안(gen_variants.check_lecture)
      · 워크북(docs.check_workbook, 네 컷 four_cuts.check 포함) · 동형(gen_isomorph.check) · 문장 정리(digest.check)
  (2) checks/*.py의 run(no, data) 모두(이름이 _로 시작하는 파일은 함께 쓰는 도구라 부르지 않는다), notes(no, data)가 있으면 그 알림도
  all이면 합본 자료(지문이 여럿인 지문 자료의 validate_passage, mock_*.json의 check_mock)와
  checks/*.py의 run_folder(data)(폴더 전체를 한 번 보는 검사)도 부른다.
지문 자료 파일은 이름이 아니라 내용으로 찾는다(맨 위가 {"passages": [...]}인 json, checks/_data.py).
지문마다 "통과" 또는 "문제 n건"과 문제 문장을 적는다. 알림(문제로 세지 않음)은 따로 적는다. 문제가 하나라도 있으면 종료 코드 1.
검사가 멈추면(자료를 못 읽음 등) 그것도 문제로 적는다.
"""
from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Callable

HERE = Path(__file__).resolve().parent
CHECKS = HERE / "checks"
sys.path[:0] = [str(HERE.parent / d) for d in ("common", "english", "korean", "math")] + [str(CHECKS)]

import check_mock  # noqa: E402
import check_variants  # noqa: E402
import digest  # noqa: E402
import docs  # noqa: E402
import gen_isomorph  # noqa: E402
import gen_variants  # noqa: E402
import validate_passage  # noqa: E402
from _data import combined_copies, files_of, home_files, numbers_in, passage_files, passage_of, unreadable  # noqa: E402
import answer_keys  # noqa: E402  (예상 문제지에도 쓴다)
import shared_examples  # noqa: E402  (예상 회차끼리도 견준다)
import scoring_order  # noqa: E402  (예상 문제지 서술형에도 쓴다)
from variants import load, load_set  # noqa: E402

DATA = Path(".")                                          # --data가 없으면 지금 폴더
NUMBERED = re.compile(r"^(?:variants|workbook|isomorph|digest|blueprint|lecture)_(\d+)\.json$")   # 지문 자료 밖의 번호 붙은 자료


@dataclass(frozen=True)
class Result:
    name: str
    problems: list[str]
    notes: list[str] = field(default_factory=list)


Found = tuple[list[str], list[str]]               # (문제, 알림)


# ---------------------------------------------------------------- 있던 검사(고치지 않고 불러 쓴다)

def broken_check(data: Path) -> Found:
    """json으로 못 읽는 파일은 지문 자료인지 알 수 없어 빠지므로, 숨기지 않고 문제로 적는다(폴더마다 한 번, 11-28 리뷰)."""
    return [f"{f.name}: json으로 읽지 못함(지문 자료인지 알 수 없음)" for f in unreadable(data)], []


def passage_check(no: str, data: Path) -> Found:
    """그 번호 지문의 원본 파일(지문 하나만 든 파일, 없으면 그 번호가 든 여러 지문 파일)."""
    return [e for f in home_files(no, data) for e in validate_passage.validate(str(f))], []


def presence_check(no: str, data: Path) -> Found:
    """번호를 잘못 주면 검사할 것이 없어 '통과'로 보이므로, 그 번호의 자료가 하나도 없으면 문제로 적는다."""
    found = any(NUMBERED.match(f.name) for f in data.glob(f"*_{no}.json")) or any(files_of(no, data))
    return ([] if found else [f"{no}번 자료 파일이 이 폴더에 하나도 없음"]), []


def variants_check(no: str, data: Path) -> Found:
    f = data / f"variants_{no}.json"
    if not f.exists():
        return [], []
    return [msg for ok, msg in check_variants.run(str(f)) if not ok], []      # 두 문항이 서로 답을 보이면 실패(2문항 규칙, 11-26)


def lecture_check(no: str, data: Path) -> Found:
    f, lec = data / f"variants_{no}.json", data / f"lecture_{no}.json"
    if not (f.exists() and lec.exists()):
        return [], []
    v, _, _ = load_set(str(f))
    return gen_variants.check_lecture(load(str(lec)), v["items"]), []


def workbook_check(no: str, data: Path) -> Found:
    w = docs.load_workbook(data, no)
    return (docs.check_workbook(w, passage_of(no, data)) if w else []), []


def isomorph_check(no: str, data: Path) -> Found:
    f = data / f"isomorph_{no}.json"
    if not f.exists():
        return [], []
    v, _, p = gen_isomorph.open_set(str(f))
    return gen_isomorph.check(v, p), []


def digest_check(no: str, data: Path) -> Found:
    d = digest.load_digest(data, no)
    return (digest.check(d, passage_of(no, data)) if d else []), []


BUILTIN: tuple[tuple[str, Callable[[str, Path], Found]], ...] = (
    ("자료 있음", presence_check), ("지문 자료", passage_check), ("변형 점검", variants_check), ("변형 강의안", lecture_check),
    ("워크북·네 컷", workbook_check), ("동형", isomorph_check), ("문장 정리", digest_check),
)


# ---------------------------------------------------------------- checks/*.py

def load_module(f: Path) -> ModuleType:
    name = f"checks_{f.stem}"
    spec = importlib.util.spec_from_file_location(name, f)
    if spec is None or spec.loader is None:
        raise ImportError(f"검사 파일을 읽지 못함: {f}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module                                # dataclass 등이 모듈을 찾을 수 있게
    spec.loader.exec_module(module)
    return module


def check_modules() -> list[tuple[str, ModuleType | BaseException]]:
    """(이름, 모듈). 읽다 멈춘 파일은 그 까닭을 대신 둔다(지문마다 문제로 적힌다)."""
    out: list[tuple[str, ModuleType | BaseException]] = []
    for f in sorted(CHECKS.glob("*.py")):
        if f.name.startswith("_"):
            continue
        try:
            out.append((f.stem, load_module(f)))
        except (Exception, SystemExit) as e:
            out.append((f.stem, e))
    return out


def module_call(module: ModuleType | BaseException, no: str, data: Path) -> Found:
    if isinstance(module, BaseException):
        raise RuntimeError(f"검사 파일을 읽지 못함 · {type(module).__name__}: {module}")
    notes = module.notes(no, data) if hasattr(module, "notes") else []      # 알림(문제로 세지 않음): notes(no, data)가 있으면
    return module.run(no, data), notes


def guarded(name: str, call: Callable[[], Found]) -> Result:
    """검사 하나. 멈추면 그 까닭을 문제로 적는다(숨기지 않는다)."""
    try:
        problems, notes = call()
    except (Exception, SystemExit) as e:                      # 자료 함수는 못 읽으면 SystemExit을 낸다
        return Result(name, [f"검사가 멈춤 · {type(e).__name__}: {e}"])
    return Result(name, list(problems), list(notes))


def per_passage(module: ModuleType | BaseException) -> bool:
    """지문마다 부르는 모듈인지(run이 있음). 읽다 멈춘 파일도 지문마다 문제로 적는다. run_folder만 있으면 all에서 한 번."""
    return isinstance(module, BaseException) or hasattr(module, "run")


def check_passage(no: str, data: Path, modules: list[tuple[str, ModuleType | BaseException]]) -> list[Result]:
    results = [guarded(name, lambda f=f: f(no, data)) for name, f in BUILTIN]
    return results + [guarded(stem, lambda m=m: module_call(m, no, data)) for stem, m in modules if per_passage(m)]


def combined_checks(data: Path, modules: list[tuple[str, ModuleType | BaseException]] | None = None) -> list[Result]:
    """지문이 여럿인 합본 자료, checks/*.py의 run_folder(data), 예상 문제지."""
    out = [guarded(f"합본 지문 자료 {f.name}", lambda f=f: (validate_passage.validate(str(f)), [])) for f in combined_copies(data)]
    for stem, m in check_modules() if modules is None else modules:
        if not isinstance(m, BaseException) and hasattr(m, "run_folder"):
            out.append(guarded(stem, lambda m=m: (m.run_folder(data), [])))
    for f in sorted(data.glob("mock_*.json")):
        out.append(guarded(f"예상 문제지 {f.name}", lambda f=f: ([m for ok, m in check_mock.run(str(f)) if not ok], [])))
        out.append(guarded(f"예상 정답 값 {f.name}", lambda f=f: (answer_keys.check_file(f), [])))
        out.append(guarded(f"예상 서술형 어순 {f.name}", lambda f=f: (scoring_order.check_file(f), [])))
        mock_no = f.stem.split("_", 1)[1]
        out.append(guarded(f"예상 같은 예문 {f.name}", lambda m=mock_no: (shared_examples.run(f"mock{m}", data), [])))
    return out


# ---------------------------------------------------------------- 실행

def numbers(arg: str, data: Path) -> list[str]:
    """all이면 자료 폴더에 있는 지문 번호 모두: 번호 붙은 자료 이름(variants_<번호> 등)의 번호와 지문 자료 안의 no.
    (합본 파일 이름의 숫자는 지문 번호가 아니라 세지 않는다.)"""
    if arg != "all":
        return [x.strip() for x in arg.split(",") if x.strip()]
    found = {m.group(1) for f in data.glob("*.json") if (m := NUMBERED.match(f.name))}
    found |= {n for f in passage_files(data) for n in numbers_in(f)}
    return sorted(found, key=lambda n: (not n.isdigit(), int(n) if n.isdigit() else 0, n))


def report(title: str, results: list[Result]) -> int:
    """한 덩이의 결과를 적고 문제 수를 돌려준다."""
    count = sum(len(r.problems) for r in results)
    print(f"== {title} · " + (f"문제 {count}건" if count else "통과"))
    for r in results:
        for msg in r.problems:
            print(f"  [{r.name}] {msg}")
    for r in results:
        for msg in r.notes:
            print(f"  알림 · [{r.name}] {msg}")
    return count


def main(argv: list[str]) -> int:
    if not argv or (len(argv) == 3 and argv[1] != "--data") or len(argv) not in (1, 3):
        print(__doc__)
        return 2
    data = Path(argv[2]) if len(argv) == 3 else DATA
    if not data.is_dir():
        print(f"자료 폴더가 없음: {data}")
        return 2
    modules = check_modules()
    total = report("자료 폴더", [guarded("깨진 파일", lambda: broken_check(data))])
    total += sum(report(f"{no}번", check_passage(no, data, modules)) for no in numbers(argv[0], data))
    if argv[0] == "all":
        total += report("합본·예상 문제지", combined_checks(data, modules))
    print(f"모두 · 문제 {total}건" if total else "모두 · 통과")
    return 1 if total else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
