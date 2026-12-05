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


def test_k2_undo_in_panel(page, url):
    """K2: Ctrl+Z while the Panel is open - the Panel showed the old job and Sačuvaj wrote another one."""
    fresh(page, url)
    page.click("#aRect"); page.click("#aCircle")
    page.click("#modes button[data-mode=panel]")
    page.wait_for_selector("#pLayers .play")
    page.fill("#fname", "POTVRDA")
    big = page.evaluate("panelData.bytes")
    page.click("#panelCanvas")                         # focus out of the name field
    page.keyboard.press("Control+z")
    page.wait_for_function(f"panelData && panelData.bytes !== {big}", timeout=20000)
    shown = page.evaluate("panelData.bytes")
    assert page.evaluate("S.objects.length") == 1 and page.input_value("#fname") == "POTVRDA"
    page.click("#bSave"); page.wait_for_selector(".vd-overlay")
    path = page.inner_text(".vd-overlay .vd-text") if page.locator(".vd-overlay .vd-text").count() else page.inner_text(".vd-overlay")
    page.keyboard.press("Escape")
    f = ROOT / "data" / "izlaz" / "POTVRDA.rd"
    assert "POTVRDA.rd" in path, path
    assert f.stat().st_size == shown, (f.stat().st_size, shown, big)
    # the Undo button too, and Ponovi
    page.keyboard.press("Control+y")
    page.wait_for_function(f"panelData && panelData.bytes === {big}", timeout=20000)
    f.unlink(missing_ok=True)


TESTS = [test_l1_power_out_of_range, test_k2_undo_in_panel]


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
