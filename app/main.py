"""Košnica Laser web server (127.0.0.1 only, P2). Settings / log / update / shutdown parts follow PDFactory main.py."""
import hashlib
import json
import os
import re
import sys
import threading
import time
import uuid
from pathlib import Path

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
APP_DIR = APP.parent
DATA = APP_DIR / "data"

import applog

applog.setup(DATA / "logs", "kosnica_laser")
import hardexit
import localguard
import selfupdate
import settings
import tempdir
import update
import version
import winsetup
from fastapi import Body, FastAPI, File, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from laser import job as lj
from laser import rd

log = applog.get("server")
DEFAULTS = {
    "theme": "dark",
    "last_dir": "",
    "close_to_tray": False,        # X on the window: False = the app quits, True = it stays next to the clock
}
settings.init(DATA / "settings.json", DEFAULTS)
tempdir.init(DATA / "tmp")
winsetup.init(name="Košnica Laser", launcher="KosnicaLaser.pyw", icon="assets/kosnica_laser.ico")
update.init(APP_DIR, version_file="app/version.py", launcher="KosnicaLaser.pyw")
selfupdate.init("MirkoRudic/kosnica-laser", "KosnicaLaser")
applog.auto_trim(500)
selfupdate.clean(DATA / "updates")
IMAGES_DIR = DATA / "images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR = DATA / "izlaz"                     # where .rd goes when there is no Windows "Save as" (tests, Linux)
IMG_CACHE: dict = {}

app = FastAPI()
localguard.install(app, log)          # F9
app.state.quit = None
app.state.stop = None
app.state.show = None
app.state.visible = None
ASK_QUIT = False
SEEN = {"t": 0.0}
DIRTY = {"v": False}


def err(msg: str, code=400):
    return JSONResponse({"error": msg}, status_code=code)


@app.exception_handler(lj.JobError)
async def _job_error(_req: Request, e: lj.JobError):
    return err(str(e))


@app.exception_handler(Exception)
async def _any_error(req: Request, e: Exception):
    log.error("%s %s", req.method, req.url.path, exc_info=e)
    return err("Nešto nije uspelo. Detalji su u dnevniku.", 500)


# ---------- page ----------

def _hash(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()[:8]


STATIC = ("base.css", "app.css", "dialog.js", "settingsnav.js", "version.js", "appwindow.js", "app.js")


@app.get("/", response_class=HTMLResponse)
def index():
    html = (APP / "static" / "index.html").read_text(encoding="utf-8")
    for f in STATIC:                                                    # UI11
        html = html.replace(f'"{f}"', f'"/static/{f}?v={_hash(APP / "static" / f)}"')
    s = settings.load()
    theme = s.get("theme") if s.get("theme") in ("dark", "light") else "dark"
    html = html.replace('data-theme="dark"', f'data-theme="{theme}"')
    return HTMLResponse(html, headers={"Cache-Control": "no-store"})


@app.get("/static/{name}")
def static(name: str):
    p = (APP / "static" / name).resolve()
    if p.parent != (APP / "static").resolve() or not p.exists():
        return Response(status_code=404)
    return FileResponse(p, headers={"Cache-Control": "max-age=31536000"})


@app.get("/font.otf")
def font():
    return FileResponse(lj.FONT, headers={"Cache-Control": "max-age=31536000"})


@app.get("/favicon.ico")
def favicon():
    return FileResponse(APP_DIR / "assets" / "kosnica_laser.ico")


@app.get("/logo.png")
def logo():
    return FileResponse(APP_DIR / "assets" / "kosnica_laser_256.png", headers={"Cache-Control": "max-age=3600"})


@app.get("/health")
def health():
    return {"app": "kosnica-laser", "version": version.VERSION, "pid": os.getpid()}


# ---------- materials (F7: data/materials.json, filled from app/materials.json) ----------

def _clean_material(m: dict) -> dict:
    """A value out of range (power 0-100 %, speed and interval above 0) becomes empty: the field shows red and the
    file is not made until a right value is typed (QA 05.12 L1: 150 % was written as 50 %)."""
    for mode, vals in (m.get("layers") or {}).items():
        for key in ("speed", "power", "interval"):
            if vals.get(key) is not None and not lj.layer_value_ok(key, vals[key]):
                log.warning("material %s, %s %s = %r out of range: left empty", m.get("id"), mode, key, vals[key])
                vals[key] = None
    return m


def _materials() -> list:
    base = json.loads((APP / "materials.json").read_text(encoding="utf-8"))
    own = DATA / "materials.json"
    if own.exists():
        try:
            mine = json.loads(own.read_text(encoding="utf-8"))
            ids = {m["id"] for m in mine}
            return [_clean_material(m) for m in mine + [m for m in base if m["id"] not in ids]]
        except Exception:
            log.exception("data/materials.json is not valid; using the built-in list")   # L6
    return [_clean_material(m) for m in base]


@app.get("/api/materials")
def materials():
    return {"materials": _materials()}


# ---------- import ----------

IMG_EXT = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif", ".tif", ".tiff"}


def _gray(src: str):
    if src not in IMG_CACHE:
        p = IMAGES_DIR / f"{src}.png"
        if not re.fullmatch(r"[0-9a-f]{12}", src) or not p.exists():
            return None
        IMG_CACHE[src] = lj.load_image(p.read_bytes())
    return IMG_CACHE[src]


@app.post("/api/import")
async def import_file(file: UploadFile = File(...)):
    data = await file.read()
    ext = Path(file.filename or "").suffix.lower()
    name = Path(file.filename or "fajl").stem
    if ext in IMG_EXT:
        gray = lj.load_image(data)
        src = uuid.uuid4().hex[:12]
        gray.save(IMAGES_DIR / f"{src}.png")
        IMG_CACHE[src] = gray
        dpi = 96.0
        try:
            from PIL import Image
            import io
            d = Image.open(io.BytesIO(data)).info.get("dpi")
            if d and float(d[0]) > 1:
                dpi = float(d[0])
        except Exception:
            pass  # no dpi in the file: 96 like a screen image
        w, h = gray.width * 25.4 / dpi, gray.height * 25.4 / dpi
        log.info("image %s %sx%s px (%s)", src, gray.width, gray.height, name)
        return {"kind": "image", "src": src, "name": name, "w": round(w, 2), "h": round(h, 2)}
    if ext == ".svg":
        groups = lj.import_svg(data)
        log.info("svg %s: %d groups", name, len(groups))
        return {"kind": "vector", "name": name, "groups": groups}
    raise lj.JobError("Ovaj format još ne ume da se učita. Radi: PNG, JPG, BMP, WEBP, SVG.")


@app.post("/api/image/{src}/preview")
def image_preview(src: str, body: dict = Body(...)):
    gray = _gray(src)
    if gray is None:
        return err("Slika nije pronađena.", 404)
    png = lj.preview_png(gray, float(body.get("w", 100)), float(body.get("h", 100)), body.get("img", {}))
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})


# ---------- panel preview and export ----------

def _rd_bytes(job: dict) -> tuple[bytes, list]:
    images = {}
    for o in job.get("objects", []):
        if o.get("kind") == "image":
            images[o["src"]] = _gray(o["src"])
    layers = lj.build(job, images)
    return rd.write(layers), layers


def _summary(raw: bytes, built: list) -> dict:
    p = rd.parse(raw)
    out = []
    for L, b in zip(p["layers"], built):
        out.append({"no": L["no"] + 1, "name": b["name"], "mode": L["mode"], "speed": L["speed"], "power": L["power"],
                    "color": "#%02x%02x%02x" % L["color"], "paths": [[c for pt in q for c in pt] for q in L["paths"]]})
    return {"bytes": len(raw), "layers": out}


@app.post("/api/panel")
def panel(body: dict = Body(...)):
    """Panel preview drawn from the .rd file itself (written and read back), not from the drawing."""
    raw, built = _rd_bytes(body["job"])
    return _summary(raw, built)


def _clean_name(name: str) -> str:
    n = re.sub(r"[^A-Z0-9_]", "", (name or "").upper())[:8]       # the panel reads up to 8 characters, no diacritics
    if not n:
        raise lj.JobError("Ime fajla: do 8 slova i brojeva, bez kvačica.")
    return n


@app.post("/api/export")
def export(body: dict = Body(...)):
    name = _clean_name(body.get("name", ""))
    raw, built = _rd_bytes(body["job"])
    s = settings.load()
    if winsetup.WIN:
        path = winsetup.ask_save(str(Path(s.get("last_dir") or Path.home()) / f"{name}.rd"), [("Ruida (*.rd)", "*.rd")], "rd")
        if not path:
            return {"ok": False, "cancelled": True}
        path = Path(path)
        if path.suffix.lower() != ".rd":
            path = path.with_suffix(".rd")
    else:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        path = OUT_DIR / f"{name}.rd"
    tmp = path.with_name(path.name + ".klsave")
    tmp.write_bytes(raw)
    os.replace(tmp, path)                                        # F8: never half a file
    s["last_dir"] = str(path.parent)
    settings.save(s)
    log.info("export %s (%d bytes, %d layers)", path, len(raw), len(built))
    return {"ok": True, "path": str(path), "bytes": len(raw)}


@app.post("/api/dirty")
def set_dirty(body: dict = Body(...)):
    DIRTY["v"] = bool(body.get("dirty"))
    SEEN["t"] = time.time()
    return {"ok": True}


@app.get("/api/inbox")
def inbox():
    global ASK_QUIT
    SEEN["t"] = time.time()
    q, ASK_QUIT = ASK_QUIT, False
    return {"ask_quit": q}


# ---------- settings, log, update ----------

@app.get("/api/settings")
def get_settings():
    s = settings.load()
    return {"theme": s["theme"], "version": version.label(), "log_mb": applog.size_mb(),
            "windows": winsetup.WIN, "git": (APP_DIR / ".git").exists() or winsetup.INSTALLED,
            "installed": winsetup.INSTALLED, "close_to_tray": bool(s.get("close_to_tray"))}


@app.post("/api/settings")
def set_settings(body: dict = Body(...)):
    s = settings.load()
    if body.get("theme") in ("dark", "light"):
        s["theme"] = body["theme"]
    if "close_to_tray" in body:
        s["close_to_tray"] = bool(body["close_to_tray"])
    settings.save(s)
    return get_settings()


@app.get("/api/log")
def get_log(days: int = 2, problems: bool = False, q: str = ""):
    return {"lines": applog.read(days, problems, q or None), "mb": applog.size_mb()}


@app.post("/api/log/delete")
def delete_log(body: dict = Body(...)):
    n = applog.delete_older_than(int(body.get("days", 30)))
    return {"deleted": n, "mb": applog.size_mb()}


@app.get("/api/update")
def update_check():
    if winsetup.INSTALLED:
        r = selfupdate.check()
        r["ready"] = selfupdate.ready(DATA / "updates")
        return r
    try:
        return update.status(version.VERSION)
    except Exception as e:
        log.warning("update check: %s", e)
        return {"ok": False}


@app.post("/api/update")
def update_pull():
    if winsetup.INSTALLED:
        r = selfupdate.apply(DATA / "updates")
        if r.get("ok"):
            threading.Timer(1.5, lambda: ((app.state.stop or (lambda: None))(), hard_exit())).start()
        return r
    return update.apply(version.VERSION)


def _window_open() -> bool:
    if app.state.visible:
        return bool(app.state.visible())
    return time.time() - SEEN["t"] < 300


def _update_on_quit():
    try:
        if winsetup.INSTALLED:
            v = selfupdate.ready(DATA / "updates")
            if v:
                selfupdate.run(DATA / "updates" / f"KosnicaLaser-Setup-{v}.exe", DATA / "updates", relaunch="none")
        elif (APP_DIR / ".git").exists():
            r = update.check()
            if r.get("ok") and r.get("behind"):
                update.pull()
    except Exception:
        log.exception("update on quit")


def _auto_update():
    """V5: checks at start and every hour; installs only when no window is open (or on quit)."""
    time.sleep(90)
    last = 0.0
    pending = False
    while True:
        try:
            if time.time() - last > 3600:
                last = time.time()
                if winsetup.INSTALLED:
                    selfupdate.check()
                    selfupdate.download(DATA / "updates")
                    pending = bool(selfupdate.ready(DATA / "updates"))
                else:
                    r = update_check()
                    pending = bool(r.get("ok") and (r.get("behind") or r.get("restart")))
            if pending and not _window_open():
                if winsetup.INSTALLED:
                    v = selfupdate.ready(DATA / "updates")
                    log.info("background update to %s", v)
                    selfupdate.run(DATA / "updates" / f"KosnicaLaser-Setup-{v}.exe", DATA / "updates", relaunch="tiho")
                    time.sleep(1.5)
                    (app.state.stop or (lambda: None))()
                    hard_exit()
                r = update.pull()
                if r.get("ok"):
                    log.info("background update (git)")
                    update.restart("--tiho")
                    return
                pending = False
        except Exception:
            log.exception("background update")
        time.sleep(60)


if winsetup.WIN:
    threading.Thread(target=_auto_update, name="auto-update", daemon=True).start()


# ---------- window and shutdown (P3, P4) ----------

def hard_exit():
    hardexit.exit()


def _stop(keep_window: bool):
    time.sleep(0.3)
    if keep_window:
        if app.state.stop:
            app.state.stop()
    else:
        _update_on_quit()
        if app.state.quit:
            app.state.quit()
    hard_exit()


def window_closed() -> str:
    """Edge --app fallback: the launcher saw the last window close."""
    global ASK_QUIT
    if settings.load().get("close_to_tray"):
        return "keep"
    if DIRTY["v"]:
        ASK_QUIT = "close"
        return "ask"
    (DATA / "clear_ws").write_text("1", encoding="utf-8")
    threading.Thread(target=_stop, args=(False,), daemon=True).start()
    return "quit"


def close_decision() -> str:
    """X on the own window: "keep" = hide to the tray, "ask" = unsaved work (the page asks), "quit"."""
    global ASK_QUIT
    if settings.load().get("close_to_tray"):
        return "keep"
    if DIRTY["v"]:
        ASK_QUIT = "close"
        return "ask"
    (DATA / "clear_ws").write_text("1", encoding="utf-8")
    log.info("window closed: quitting")
    return "quit"


@app.post("/api/show")
def show_window():
    if app.state.show:
        app.state.show()
        return {"ok": True}
    return {"ok": False}


@app.get("/api/start")
def start_info():
    f = DATA / "clear_ws"
    clear = f.exists()
    f.unlink(missing_ok=True)
    return {"clear": clear}


def _shutdown(keep: bool):
    log.info("shutdown from the app%s", " (restart, window stays)" if keep else "")
    threading.Thread(target=_stop, args=(keep,), daemon=True).start()


@app.post("/api/shutdown")
def shutdown(body: dict = Body(default={})):
    _shutdown(bool(body.get("keep_window")))
    return {"ok": True}


@app.post("/api/uninstall")
def uninstall():
    mode = winsetup.uninstall()
    log.info("uninstall: %s", mode)
    _shutdown(False)    # not shutdown(): called directly, its body would be the Body() default object (QA 05.12 L12)
    return {"ok": True, "mode": mode}
