"""캔버스 쪽 파일(.dc.html)을 화면 없는 Edge로 열어 그림으로 뜨고, 넘친 칸을 알린다.

사용법: python check_pages.py <그림폴더> <출력폴더/project 또는 쪽 파일들>   (폴더와 별표는 스스로 푼다)
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent / "hwpx"))
from extract import launch, serve_fonts, wait_fonts  # noqa: E402

CHECK = """
() => {
  const root = document.querySelector('x-dc > div') || document.body.firstElementChild;
  const rb = root.getBoundingClientRect();
  const out = [];
  for (const el of root.querySelectorAll('*')) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (el.hasAttribute('data-lines') && r.height < 60) out.push('쓰는 줄 칸이 낮음(' + Math.round(r.height) + 'px)');
    if (el.closest('[data-lines]')) continue;          // 잘라 내는 쓰는 줄
    if (r.bottom > rb.bottom + 1 || r.right > rb.right + 1) out.push('쪽 밖: ' + (el.textContent || '').trim().slice(0, 40));
    const cs = getComputedStyle(el);
    if (cs.overflow === 'hidden' && (el.scrollWidth > el.clientWidth + 4 || el.scrollHeight > el.clientHeight + 4))
      out.push('잘림: ' + (el.textContent || '').trim().slice(0, 40));
    if (el.parentElement && getComputedStyle(el.parentElement).display === 'grid' && el.querySelector('math'))
      for (const m of el.querySelectorAll('math')) {                       // 단이나 칸보다 넓은 식
        const q = m.getBoundingClientRect();
        if (q.right > r.right + 2 || q.left < r.left - 2) out.push('식이 칸을 넘음: ' + m.textContent.slice(0, 40));
      }
    if (cs.display === 'flex' && cs.flexWrap === 'nowrap' && el.scrollWidth > el.clientWidth + 2)      // 한 줄에 늘어놓은 선지가 단을 넘음
      out.push('가로 넘침: ' + (el.textContent || '').trim().slice(0, 40));
    if ((el.children.length === 0 || cs.display !== 'inline') && el.scrollWidth > el.clientWidth + 2 && cs.whiteSpace === 'nowrap')
      out.push('가로 넘침: ' + (el.textContent || '').trim().slice(0, 40));
  }
  for (const el of root.querySelectorAll('div[style*="position: absolute"]')) {
    const span = el.firstElementChild;
    if (span && span.getBoundingClientRect().height > el.getBoundingClientRect().height - 4)
      out.push('도식 칸 넘침: ' + (el.textContent || '').trim().slice(0, 40));
  }
  const hd = root.querySelector('header');
  if (hd) {
    const low = hd.getBoundingClientRect().bottom + 3;
    for (const el of root.querySelectorAll('*')) {
      if (el.closest('header') || el.contains(hd) || el.children.length) continue;
      const r = el.getBoundingClientRect();
      if (r.width && r.height && r.top < low) out.push('머리와 겹침: ' + (el.textContent || '').trim().slice(0, 40));
    }
  }
  const ft = root.querySelector('footer');
  if (ft) {
    const top = ft.getBoundingClientRect().top;
    for (const el of root.querySelectorAll('*')) {
      if (el.closest('footer') || el.contains(ft) || el.closest('[data-lines]') || el.closest('svg')) continue;
      const r = el.getBoundingClientRect();
      if (r.width && r.height && r.bottom > top - 4) out.push('바닥글과 겹침: ' + (el.textContent || '').trim().slice(0, 40));
    }
  }
  return [...new Set(out)].slice(0, 30);
}
"""


def page_files(given: list[str]) -> list[Path]:
    """폴더와 별표를 풀어 쪽 파일 목록으로."""
    out: list[Path] = []
    for g in given:
        path = Path(g)
        out += sorted(path.glob("*.dc.html")) if path.is_dir() else sorted(path.parent.glob(path.name)) if "*" in path.name else [path]
    missing = [str(p) for p in out if not p.exists()]
    if missing or not out:
        raise SystemExit(f"쪽 파일이 없음: {', '.join(missing or given) or '(적지 않음)'}")
    return out


def main(out_dir: str, given: list[str]) -> int:
    """그림을 뜨고 알림 수를 돌려준다(있으면 종료 코드 1)."""
    found, files = 0, page_files(given)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = launch(p)
        page = serve_fonts(browser.new_page(viewport={"width": 1200, "height": 1200}, device_scale_factor=1.5), disk=True)
        for f in files:
            path = Path(f).resolve()
            page.goto(path.as_uri())
            wait_fonts(page)
            png = out / (path.name.replace(".dc.html", "") + ".png")
            page.locator("x-dc > div").first.screenshot(path=str(png))
            problems = page.evaluate(CHECK)
            found += len(problems)
            print(f"{path.name}: {png}")
            for line in problems:
                print("   ", line)
        browser.close()
    return found


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if main(sys.argv[1], sys.argv[2:]) else 0)
