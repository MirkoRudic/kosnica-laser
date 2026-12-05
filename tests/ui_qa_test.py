"""UI tests for the QA 05.12 fixes (Playwright, own server): python tests/ui_qa_test.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from playwright.sync_api import sync_playwright
from uitest import serve


def fresh(page, url):
    page.goto(url)
    page.evaluate("localStorage.clear()")
    page.goto(url)
    page.wait_for_selector("#layerList .layer")
    page.click("#bMaterial"); page.click(".aw-menu button:has-text('Laserska guma')")


def layer(page, lid):
    return page.evaluate(f"S.layers.find((L) => L.id === '{lid}')")


def test_l1_power_out_of_range(page, url):
    """L1: 150 % in the layer field must not reach the job (the .rd writer made it 50 %)."""
    fresh(page, url)
    page.click("#aRect")
    for val, key in (("150", "power"), ("-10", "power"), ("-20", "speed"), ("0", "speed")):
        before = layer(page, "sec")[key]
        lab = "%" if key == "power" else "mm/s"
        page.fill(f"input[aria-label='Sečenje: {lab}']", val)
        page.keyboard.press("Enter")
        page.wait_for_selector(".vd-overlay")
        page.keyboard.press("Escape"); page.wait_for_selector(".vd-overlay", state="detached")
        assert layer(page, "sec")[key] == before, (val, layer(page, "sec"))
    page.fill("input[aria-label='Sečenje: %']", "100"); page.keyboard.press("Enter")
    page.wait_for_timeout(200)
    assert layer(page, "sec")["power"] == 100
    # a value out of range already in the job (old saved work): red check, no file
    page.evaluate("S.layers.find((L) => L.id === 'sec').power = 150; changed()")
    assert "Bez brzine/snage" in page.inner_text("#checks")
    page.click("#modes button[data-mode=panel]"); page.wait_for_timeout(500)
    assert page.is_disabled("#bSave")


TESTS = [test_l1_power_out_of_range]


def main():
    errors = []
    with serve("main:app", cwd=ROOT / "app") as url, sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 900})
        page.on("pageerror", lambda e: errors.append(str(e)))
        for t in TESTS:
            t(page, url)
            print("ok", t.__name__)
        b.close()
    assert not errors, errors
    print("UI QA ok")


if __name__ == "__main__":
    main()
