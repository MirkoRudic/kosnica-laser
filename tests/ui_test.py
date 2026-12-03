"""UI test in a real browser (R7, R10): python tests/ui_test.py  (own server on a free port)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from playwright.sync_api import sync_playwright
from uitest import covered, serve

SVG = ROOT / "tests" / "test.svg"
SHOTS = ROOT / "data" / "ui_shots"


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    SVG.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="60mm" height="40mm" viewBox="0 0 60 40">'
                   '<circle cx="20" cy="20" r="15" fill="#000"/><rect x="40" y="5" width="15" height="30" fill="none" stroke="#f00"/></svg>')
    errors = []
    with serve("main:app", cwd=ROOT / "app") as url, sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 900})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and errors.append(m.text))
        page.goto(url)
        page.wait_for_selector("#layerList .layer")
        # materials menu: visible and clickable
        page.click("#bMaterial")
        assert not covered(page, ".aw-menu button"), covered(page, ".aw-menu button")
        page.click(".aw-menu button:has-text('Laserska guma')")
        # add: image, svg, text, shapes
        page.set_input_files("#fileImage", str(ROOT / "tests" / "foto.png"))
        page.wait_for_selector("#objList .obj")
        page.set_input_files("#fileSvg", str(SVG))
        page.click("#aText"); page.click("#aRect"); page.click("#aCircle")
        assert page.locator("#objList .obj").count() == 6, page.locator("#objList .obj").count()
        # undo / redo
        page.click("#bUndo"); assert page.locator("#objList .obj").count() == 5
        page.click("#bRedo"); assert page.locator("#objList .obj").count() == 6
        # select image, switch to threshold
        page.click("#objList .obj:has-text('foto')")
        page.click("#props .seg button:has-text('Prag')")
        assert page.locator("#r-threshold").count() == 1
        # drag the selected object on the sheet
        box = page.locator("#sheet [data-id]").first.bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.down(); page.mouse.move(box["x"] + box["width"] / 2 + 30, box["y"] + box["height"] / 2 + 10, steps=4); page.mouse.up()
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOTS / "ui_dizajn.png"))
        # panel
        page.click("#modes button[data-mode=panel]")
        page.wait_for_selector("#pLayers .play", timeout=60000)
        page.fill("#fname", "proba čš 12345")
        assert page.input_value("#fname") == "PROBA123", page.input_value("#fname")
        page.screenshot(path=str(SHOTS / "ui_panel.png"))
        page.click("#bSave")
        page.wait_for_selector(".vd-overlay")
        assert "PROBA123.rd" in page.inner_text(".vd-overlay")
        page.keyboard.press("Escape")
        # settings: every area visible
        page.click("#bSettings")
        page.wait_for_selector(".vsn-nav button")
        for name in ["Izgled", "Prozor", "Dnevnik", "O programu", "Verzija", "Deinstaliraj"]:
            page.click(f".vsn-nav button:has-text('{name}')")
        assert not covered(page, ".vsn-nav button"), covered(page, ".vsn-nav button")
        page.click(".vsn-nav button:has-text('Verzija')")
        page.screenshot(path=str(SHOTS / "ui_settings.png"))
        page.click(".vsn-nav button:has-text('Dnevnik')")
        page.click("button:has-text('Prikaži dnevnik')")
        page.wait_for_selector(".log-box")
        page.screenshot(path=str(SHOTS / "ui_log.png"))
        page.keyboard.press("Escape"); page.keyboard.press("Escape")
        # quit asks (dirty after export? exported = nothing unsaved -> simple confirm)
        page.click("#modes button[data-mode=dizajn]")
        page.click("#bQuit"); page.wait_for_selector(".vd-overlay")
        assert not covered(page, ".vd-buttons button")
        page.keyboard.press("Escape")
        # reload keeps the work (UI16)
        page.reload(); page.wait_for_selector("#objList .obj")
        assert page.locator("#objList .obj").count() == 6
        # narrow window
        page.set_viewport_size({"width": 900, "height": 800}); page.wait_for_timeout(300)
        page.screenshot(path=str(SHOTS / "ui_narrow.png"), full_page=True)
        b.close()
    assert not errors, errors
    print("UI ok")


if __name__ == "__main__":
    main()
