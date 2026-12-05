"""Server tests without a browser (FastAPI TestClient): python tests/test_api.py  or  pytest tests/test_api.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from fastapi.testclient import TestClient

import main

C = TestClient(main.app, base_url="http://127.0.0.1")


def _job(**layer):
    L = {"id": "sec", "name": "Sečenje", "mode": "cut", "speed": 20, "power": 50, "color": "#e5484d", "output": True}
    L.update(layer)
    return {"sheet": {"w": 100, "h": 60}, "mirror": True, "layers": [L],
            "objects": [{"kind": "shape", "shape": "rect", "x": 10, "y": 10, "w": 40, "h": 20, "r": 0, "layer": "sec"}]}


def test_panel_refuses_power_out_of_range():
    """QA 05.12 L1: 150 % came back from the .rd as 50 %, -10 % as 90 %, with status 200."""
    for kw in ({"power": 150}, {"power": -10}, {"speed": -20}, {"speed": 0}):
        for url in ("/api/panel", "/api/export"):
            r = C.post(url, json={"job": _job(**kw), "name": "TEST"})
            assert r.status_code == 400, (url, kw, r.status_code, r.text)
            assert "Sečenje" in r.json()["error"] and ("snaga" in r.json()["error"] or "brzina" in r.json()["error"]), r.json()
    r = C.post("/api/panel", json={"job": _job(power=100)})
    assert r.status_code == 200 and r.json()["layers"][0]["power"] == 100


def test_materials_out_of_range_become_empty():
    """QA 05.12 L1: a value out of range in data/materials.json must not reach a layer (empty field = red check)."""
    own = main.DATA / "materials.json"
    old = own.read_bytes() if own.exists() else None
    try:
        own.write_text(json.dumps([{"id": "x", "name": "X", "layers": {
            "image": {"speed": 100, "power": 150, "interval": 0.1}, "fill": {"speed": -5, "power": 40, "interval": -1},
            "line": {"speed": 10, "power": 20}, "cut": {"speed": 10, "power": -10}}}]), encoding="utf-8")
        m = [x for x in C.get("/api/materials").json()["materials"] if x["id"] == "x"][0]["layers"]
        assert m["image"] == {"speed": 100, "power": None, "interval": 0.1}, m
        assert m["fill"] == {"speed": None, "power": 40, "interval": None}, m
        assert m["line"] == {"speed": 10, "power": 20} and m["cut"]["power"] is None, m
    finally:
        own.unlink(missing_ok=True)
        if old is not None:
            own.write_bytes(old)


def test_builtin_materials_in_range():
    for m in json.loads((ROOT / "app" / "materials.json").read_text(encoding="utf-8")):
        for v in m["layers"].values():
            assert v.get("power") is None or 0 <= v["power"] <= 100
            assert v.get("speed") is None or v["speed"] > 0
            assert v.get("interval") is None or v["interval"] > 0


def test_uninstall_returns_200():
    """QA 05.12 L12: shutdown() called directly got the Body() default object -> 500 after uninstall."""
    calls = []
    old_u, old_s = main.winsetup.uninstall, main._stop
    main.winsetup.uninstall = lambda: "dev"
    main._stop = lambda keep: calls.append(keep)
    try:
        r = C.post("/api/uninstall", json={})
        assert r.status_code == 200 and r.json()["ok"], (r.status_code, r.text)
        import time
        for _ in range(50):
            if calls:
                break
            time.sleep(0.02)
        assert calls == [False], calls
    finally:
        main.winsetup.uninstall, main._stop = old_u, old_s


def test_localguard_foreign_page():
    """localguard 1.2 (F9): a foreign page is refused for GET too; our own page passes."""
    assert C.get("/api/materials", headers={"sec-fetch-site": "cross-site"}).status_code == 403
    assert C.get("/api/start", headers={"origin": "https://evil.example", "sec-fetch-site": "cross-site"}).status_code == 403
    assert C.get("/api/materials", headers={"sec-fetch-site": "same-origin"}).status_code == 200
    assert C.get("/health").status_code == 200


def test_update_local_full_names():
    """update 1.5: locally changed files keep their full name (1.4 cut the first letter)."""
    import subprocess, tempfile
    import update
    old = update.APP_DIR
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); g = lambda *a, cwd: subprocess.run(["git", *a], cwd=cwd, capture_output=True, check=True)
        g("init", "-q", "--bare", "o.git", cwd=t); g("clone", "-q", "o.git", "w", cwd=t)
        w = t / "w"; (w / "app").mkdir(); (w / "app" / "version.py").write_text('VERSION = "1.0"\n')
        g("add", ".", cwd=w); g("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x", cwd=w); g("push", "-q", "origin", "HEAD", cwd=w)
        (w / "app" / "version.py").write_text('VERSION = "1.1"\n')
        try:
            update.init(w, version_file="app/version.py")
            r = update.check()
        finally:
            update.APP_DIR = old
        assert r["ok"] and r["local"] == ["app/version.py"], r


def test_launcher_allows_foreground_before_show():
    """appwindow 1.4 (P3): the second start passes the focus right to the running app before /api/show."""
    src = (ROOT / "KosnicaLaser.pyw").read_text(encoding="utf-8")
    assert '"VAJB appwindow 1.4' in (ROOT / "app" / "appwindow.py").read_text(encoding="utf-8")[:40] or \
        (ROOT / "app" / "appwindow.py").read_text(encoding="utf-8").startswith('"""VAJB appwindow 1.4')
    a, b = src.find("appwindow.allow_foreground(h.get(\"pid\"))"), src.find('post("api/show")')
    assert 0 < a < b, (a, b)


if __name__ == "__main__":
    for k, fn in list(globals().items()):
        if k.startswith("test_"):
            fn()
            print("ok", k)
