"""Core tests (no browser): python tests/test_core.py  or  pytest tests/test_core.py"""
import io
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "tests"))
import numpy as np
from PIL import Image

from laser import job, rd
import rdpis_ref

GOLD = ROOT / "tests" / "golden"


def _lines():
    random.seed(1)
    return [[(round(random.uniform(0, 50), 3), y / 10), (round(random.uniform(50, 100), 3), y / 10)] for y in range(50)]


def test_same_bytes_as_proven_writer():
    lin, kon = _lines(), [[(0, 0), (100, 0), (100, 60), (0, 60), (0, 0)]]
    a = rdpis_ref.napravi([dict(mod="scan", brzina=200, snaga=50, putanje=lin), dict(brzina=20, snaga=50, putanje=kon)])
    b = rd.write([dict(mode="scan", speed=200, power=50, color=(0, 0, 0), paths=lin),
                  dict(mode="cut", speed=20, power=50, color=(0, 0, 255), paths=kon)])
    assert a == b


def test_read_back():
    lin, kon = _lines(), [[(0, 0), (100, 0), (100, 60), (0, 60), (0, 0)]]
    raw = rd.write([dict(mode="scan", speed=200, power=50, color=(0, 0, 0), paths=lin),
                    dict(mode="cut", speed=20, power=50, color=(229, 72, 77), paths=kon)])
    p = rd.parse(raw)["layers"]
    assert [(L["mode"], L["speed"], L["power"], L["color"]) for L in p] == [("scan", 200, 50, (0, 0, 0)), ("cut", 20, 50, (229, 72, 77))]
    assert p[0]["paths"] == [[tuple(map(float, a)), tuple(map(float, b))] for a, b in lin]
    assert p[1]["paths"] == [[tuple(map(float, q)) for q in kon[0]]]


def _job(mirror=False):
    return {"sheet": {"w": 100, "h": 60}, "mirror": mirror,
            "layers": [{"id": "grav", "mode": "fill", "speed": 200, "power": 50, "interval": 0.5, "color": "#e07b24", "output": True},
                       {"id": "sec", "mode": "cut", "speed": 20, "power": 50, "color": "#e5484d", "output": True}],
            "objects": [{"kind": "shape", "shape": "rect", "x": 10, "y": 10, "w": 40, "h": 20, "r": 0, "layer": "grav"},
                        {"kind": "shape", "shape": "circle", "x": 60, "y": 10, "w": 30, "h": 30, "layer": "sec"}]}


def test_fill_rect_lines():
    L = job.build(_job(mirror=True), {})
    assert [x["mode"] for x in L] == ["scan", "cut"]
    ys = sorted({p[0][1] for p in L[0]["paths"]})
    assert len(ys) == 40 and abs(ys[0] - 10.25) < 1e-6           # 20 mm / 0.5 mm interval, line in the middle of the row
    xs = {round(min(p[0][0], p[1][0]), 3) for p in L[0]["paths"]} | {round(max(p[0][0], p[1][0]), 3) for p in L[0]["paths"]}
    assert xs == {10.0, 50.0}
    assert L[0]["paths"][0][0][0] < L[0]["paths"][0][1][0] and L[0]["paths"][1][0][0] > L[0]["paths"][1][1][0]   # back and forth


def test_mirror_off_flips_x():
    a = job.build(_job(mirror=True), {})[1]["paths"][0]
    b = job.build(_job(mirror=False), {})[1]["paths"][0]
    assert all(abs(p[0] + q[0] - 100) < 1e-6 and p[1] == q[1] for p, q in zip(a, b))


def test_text_holes_stay_open():
    o = {"kind": "text", "text": "O", "x": 0, "y": 0, "w": 20, "h": 20, "layer": "g"}
    m = job.engrave_mask([o], 20, 20, 0.2, {})
    assert m.any() and not m[50, 50]              # middle of the O is not burned


def test_image_dither_and_threshold():
    im = Image.linear_gradient("L").resize((100, 100))
    buf = io.BytesIO(); im.save(buf, "PNG")
    g = job.load_image(buf.getvalue())
    d = job.process(g, 100, 100, {"mode": "dither"})
    t = job.process(g, 100, 100, {"mode": "threshold", "threshold": 128})
    assert 0.3 < d.mean() < 0.7 and 0.45 < t.mean() < 0.55
    assert t[0].all() and not t[-1].any()          # dark at the top = burned


def test_empty_job_message():
    j = _job(); j["objects"] = []
    try:
        job.build(j, {})
        assert False
    except job.JobError as e:
        assert "Nema" in str(e)


def test_svg_import_mm():
    svg = (b'<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="50mm" viewBox="0 0 100 50">'
           b'<circle cx="25" cy="25" r="20" fill="#000"/><rect x="60" y="10" width="30" height="30" fill="none" stroke="#ff0000"/></svg>')
    g = job.import_svg(svg)
    f = [x for x in g if x["fill"]][0]
    s = [x for x in g if not x["fill"]][0]
    assert abs(f["ow"] - 40) < 0.1 and abs(f["x"] - 5) < 0.1 and s["color"] == "#ff0000" and abs(s["ow"] - 30) < 0.01
    assert s["paths"][0]["closed"]


def test_golden_job_file():
    """Fixed job -> fixed bytes. For the later JavaScript core: the same job must give this file."""
    raw = rd.write(job.build(_job(mirror=True), {}))
    f = GOLD / "job_rect_circle.rd"
    if not f.exists():
        GOLD.mkdir(exist_ok=True)
        f.write_bytes(raw)
        (GOLD / "job_rect_circle.json").write_text(json.dumps(_job(mirror=True), ensure_ascii=False, indent=1), encoding="utf-8")
    assert f.read_bytes() == raw


def _raises(fn, exc, word=""):
    try:
        fn()
    except exc as e:
        assert word in str(e), str(e)
        return
    assert False, f"no {exc.__name__}"


def test_power_speed_out_of_range_refused():
    """QA 05.12 L1: power 150 was written as 50, -10 as 90 (14-bit overflow), negative speed went into the file."""
    for key, val in [("power", 150), ("power", -10), ("power", 100.5), ("speed", -20), ("speed", 0), ("power", None),
                     ("interval", 0), ("interval", -0.1)]:
        j = _job(); j["layers"][0][key] = val
        _raises(lambda: job.build(j, {}), job.JobError, "Sloj")
    j = _job(); j["layers"][0]["power"] = 100; j["layers"][1]["power"] = 0
    job.build(j, {})                                            # the edges 0 and 100 are allowed
    _raises(lambda: rd.p14(150), ValueError)                   # second guard: the writer never overflows
    _raises(lambda: rd.p14(-10), ValueError)
    _raises(lambda: rd.write([dict(mode="cut", speed=-20, power=50, color=(0, 0, 0), paths=[[(0, 0), (10, 0)]])]), ValueError)


if __name__ == "__main__":
    for k, fn in list(globals().items()):
        if k.startswith("test_"):
            fn()
            print("ok", k)
