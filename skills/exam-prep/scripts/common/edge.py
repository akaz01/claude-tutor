"""화면 없는 브라우저 하나를 함께 쓴다(조각 높이 재기, 줄 단위 흘리기). 프로그램이 끝날 때 닫는다."""
from __future__ import annotations

import atexit
import sys
from pathlib import Path
from typing import Any

sys.path.append(str(Path(__file__).resolve().parent.parent / "hwpx"))
from extract import driver, launch, serve_fonts, wait_fonts  # noqa: E402

_shared: dict[str, Any] = {}


def _close() -> None:
    """브라우저만 닫는다. 구동기는 extract.driver()가 저장 도구와 함께 쓰고 프로그램 끝에 끈다(리뷰 11-26)."""
    if _shared:
        try:
            _shared["browser"].close()
        except Exception:  # noqa: BLE001 (이미 닫힌 브라우저)
            pass
        _shared.clear()


_hooked: list[bool] = []


def _tab() -> Any:
    if _shared and not _shared["browser"].is_connected():
        _shared.clear()
    if not _shared:
        browser = launch(driver())
        _shared.update(browser=browser, tab=serve_fonts(browser.new_page()))      # 글꼴은 스킬 안 파일로
        if not _hooked:                               # 구동기보다 늦게 등록해 먼저 닫힌다(끝날 때는 거꾸로 부름)
            atexit.register(_close)
            _hooked.append(True)
    return _shared["tab"]


def open_doc(doc: str) -> Any:
    """문서를 띄우고 글꼴까지 기다린 탭."""
    tab = _tab()
    tab.set_content(doc)
    return tab


def measure(doc: str, script: str) -> Any:
    tab = open_doc(doc)
    wait_fonts(tab)
    return tab.evaluate(script)
