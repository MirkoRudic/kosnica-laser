"""Košnica Laser - launcher (based on PDFactory.pyw 0.6.x).

    KosnicaLaser.pyw                 opens the window (starts the server if needed)
    KosnicaLaser.pyw --tiho          server + tray icon, no window
    KosnicaLaser.pyw --restart       after an update: stops the old server and starts the new code
    KosnicaLaser.pyw --instaliraj    desktop shortcut (called by "Install Kosnica Laser.vbs")
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
_sp = Path(sys.executable).parent / "Lib" / "site-packages"
if (Path(sys.executable).parent / "python._pth").exists() or any(Path(sys.executable).parent.glob("python3*._pth")):
    import site                     # installed build (embedded Python): runs pywin32.pth & co.
    site.addsitedir(str(_sp))
sys.path.insert(0, str(APP_DIR / "app"))
DATA = APP_DIR / "data"
PORT = int(os.environ.get("KOSNICA_LASER_PORT", "8803"))
URL = f"http://127.0.0.1:{PORT}/"
TITLE = "Košnica Laser"

import applog

applog.setup(DATA / "logs", "kosnica_laser")
log = applog.get("launcher")
import winsetup

winsetup.init(name="Košnica Laser", launcher="KosnicaLaser.pyw", icon="assets/kosnica_laser.ico")


def health():
    try:
        with urllib.request.urlopen(URL + "health", timeout=1.5) as r:
            d = json.loads(r.read() or b"{}")
            return d if d.get("app") == "kosnica-laser" else None
    except Exception:
        return None


def post(path, body=None, timeout=3):
    req = urllib.request.Request(URL + path, data=json.dumps(body or {}).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def edge():
    for exe in (shutil.which("msedge"), r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", shutil.which("chrome"),
                r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if exe and Path(exe).exists():
            return exe
    return None


def app_windows():
    if sys.platform != "win32":
        return []
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        if u.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(256)
            u.GetWindowTextW(h, b, 256)
            c = ctypes.create_unicode_buffer(64)
            u.GetClassNameW(h, c, 64)
            if b.value.startswith(TITLE) and c.value.startswith("Chrome_WidgetWin"):
                found.append(h)
        return True
    u.EnumWindows(each, 0)
    return found


def focus_window():
    try:
        import ctypes
        u = ctypes.windll.user32
        w = app_windows()
        if not w:
            return False
        if u.IsIconic(w[0]):
            u.ShowWindow(w[0], 9)          # SW_RESTORE
        u.SetForegroundWindow(w[0])
        return True
    except Exception as e:
        log.warning("focus: %s", e)
        return False


def close_windows():
    """P4: shutting down also closes the app window (Edge would stay as an empty window)."""
    try:
        import ctypes
        for h in app_windows():
            ctypes.windll.user32.PostMessageW(h, 0x0010, 0, 0)   # WM_CLOSE
    except Exception as e:
        log.warning("close windows: %s", e)


def edge_prefs(profile: Path):
    """Edge settings for the app's own profile (P3), written while no app window is open (Edge rewrites the file on exit):
    no mini menu over selected text (edge_quick_search.show_mini_menu, measured on 24.11.2026)."""
    f = Path(profile) / "Default" / "Preferences"
    try:
        d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        q = d.setdefault("edge_quick_search", {})
        if q.get("show_mini_menu") is False:
            return
        q["show_mini_menu"] = False
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), encoding="utf-8")
        os.replace(tmp, f)
    except Exception as e:
        log.warning("edge prefs: %s", e)


def open_window():
    exe = edge()
    if not exe:
        import webbrowser
        webbrowser.open(URL)
        return
    if not app_windows():
        edge_prefs(DATA / "edge")
    subprocess.Popen([exe, f"--app={URL}", f"--user-data-dir={DATA / 'edge'}", "--no-first-run",
                      "--no-default-browser-check", "--disable-sync", "--start-maximized",
                      # no Edge writing assistant ("Ask Edge to help me write") over text boxes. Edge's feature
                      # names are not documented; unknown names are ignored, so the known variants are all listed.
                      "--disable-features=Compose,ComposeInline,msEdgeCompose,msEdgeComposeInline,msComposeInline,"
                      "msEdgeWritingAssistance,msWritingAssistance,msEdgeCopilotCompose,msCopilotCompose,"
                      "msEdgeRewrite,msEdgeInlineRewrite,EdgeCompose,msEdgeHelpMeWrite"])
    threading.Thread(target=taskbar_icon, name="ikonica-na-traci", daemon=True).start()


def taskbar_icon():
    """The app window (Edge --app) gets the app icon and its own taskbar group (from Ghostcut)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        import uuid
        from ctypes import wintypes
        u, sh, ole = ctypes.windll.user32, ctypes.windll.shell32, ctypes.windll.ole32
        ole.CoInitialize(None)
        ico = str(APP_DIR / "assets" / "kosnica_laser.ico")
        import winsetup
        cmd = f'"{winsetup.app_exe()}" "{APP_DIR / "KosnicaLaser.pyw"}"'

        class GUID(ctypes.Structure):
            _fields_ = [("d1", ctypes.c_ulong), ("d2", ctypes.c_ushort), ("d3", ctypes.c_ushort), ("d4", ctypes.c_ubyte * 8)]

        def guid(t):
            g = GUID()
            ctypes.memmove(ctypes.byref(g), uuid.UUID(t).bytes_le, 16)
            return g

        class PKEY(ctypes.Structure):
            _fields_ = [("fmtid", GUID), ("pid", ctypes.c_ulong)]

        class PROPVARIANT(ctypes.Structure):
            _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort), ("r3", ctypes.c_ushort),
                        ("p", ctypes.c_void_p), ("p2", ctypes.c_void_p)]

        FMT = "9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"
        IID_PS = guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")
        vals = [(5, "VAJB.KosnicaLaser"), (2, cmd), (3, ico + ",0"), (4, TITLE)]
        bufs = [ctypes.create_unicode_buffer(v) for _, v in vals]
        u.LoadImageW.restype = ctypes.c_void_p
        u.LoadImageW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        u.SendMessageTimeoutW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, ctypes.c_void_p,
                                          ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t)]
        hicon = u.LoadImageW(None, ico, 1, 0, 0, 0x10 | 0x40)
        sh.SHGetPropertyStoreForWindow.argtypes = [wintypes.HWND, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]

        def mark(h):
            ps = ctypes.c_void_p()
            if sh.SHGetPropertyStoreForWindow(h, ctypes.byref(IID_PS), ctypes.byref(ps)) != 0 or not ps:
                return
            vt = ctypes.cast(ctypes.cast(ps, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            SetValue = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(PKEY), ctypes.POINTER(PROPVARIANT))(vt[6])
            Commit = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vt[7])
            Release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])
            for (pid, _), b in zip(vals, bufs):
                SetValue(ps, ctypes.byref(PKEY(guid(FMT), pid)), ctypes.byref(PROPVARIANT(vt=31, p=ctypes.cast(b, ctypes.c_void_p))))
            Commit(ps)
            Release(ps)
            if hicon:
                r = ctypes.c_size_t(0)
                for big in (0, 1):
                    u.SendMessageTimeoutW(h, 0x80, big, hicon, 2, 200, ctypes.byref(r))
        done = set()
        for _ in range(60):                       # ~30 s: the window appears, Edge may re-set its icon once
            for h in app_windows():
                if h not in done:
                    done.add(h)
                    mark(h)
            time.sleep(0.5)
    except Exception as e:
        log.warning("taskbar icon: %s", e)


def serve():
    import uvicorn
    try:
        from main import app
        uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning", log_config=None)
        log.info("server stopped")
    except BaseException:
        log.exception("server crashed")
        raise


def alive():
    """Anything answering /health on our port (also a server of an earlier version)."""
    try:
        with urllib.request.urlopen(URL + "health", timeout=1.5):
            return True
    except Exception:
        return False


def port_free():
    """The old server may stop answering /health before it lets go of the port (3.12 on the laptop: the new server
    then failed with WinError 10048 and nothing was left running). Only a free port means it is gone."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if sys.platform == "win32":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind(("127.0.0.1", PORT))
        return True
    except OSError:
        return False
    finally:
        s.close()


def stop_old():
    """Restart after an update. The old process must go even when it hangs while closing (0.6.6 on the laptop:
    appwindow 1.0 destroy() hung, the old server stayed up without a window and the new one never started)."""
    h = health() or {}
    try:
        post("api/shutdown", {"keep_window": True})   # restart: the open window stays and reloads
    except Exception:
        pass  # old server not running or not answering: the port check below decides
    for _ in range(75):
        if port_free():
            return True
        time.sleep(0.2)
    pid = h.get("pid")
    if pid and pid != os.getpid() and sys.platform == "win32":
        log.warning("old server (pid %s) did not stop in 15 s: ending it", pid)
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True,   # no /T: we are its child
                       creationflags=0x08000000)
        for _ in range(25):
            if port_free():
                return True
            time.sleep(0.2)
    log.error("port %s still taken: restart gave up", PORT)
    return False


def refresh_windows_setup():
    """Every start: exe with icon, registration, desktop shortcut point to this folder (P1)."""
    try:
        winsetup.refresh()
    except Exception:
        log.exception("windows setup refresh")


def install():
    import tempdir
    tempdir.init(DATA / "tmp")
    winsetup.refresh()
    log.info("installed")


def own_window(flags, pystray, Image, web, hard_exit):
    """The app's own window (appwindow, WebView2): X asks before closing, or hides to the tray (Settings)."""
    import appwindow
    import main as m
    quitting = {"v": False}

    def quit_all(icon=None, _=None):
        quitting["v"] = True
        if icon:
            icon.stop()
        appwindow.destroy()
        hard_exit()

    def ask_quit(icon, _):
        m.ASK_QUIT = True
        appwindow.show()

    def closing():
        if quitting["v"]:
            return True
        d = m.close_decision()
        if d == "keep":
            threading.Thread(target=appwindow.hide, name="window-hide", daemon=True).start()
            return False
        return d != "ask"                       # "ask": the window stays, its page asks Save / Don't save

    icon = pystray.Icon("kosnica-laser", Image.open(APP_DIR / "assets" / "kosnica_laser_256.png"), TITLE, menu=pystray.Menu(
        pystray.MenuItem("Otvori Košnicu Laser", lambda i, _: appwindow.show(), default=True),
        pystray.MenuItem("Ugasi", ask_quit)))
    web.state.quit = lambda: quit_all(icon)
    web.state.stop = lambda: (icon.stop(), appwindow.destroy(), hard_exit())   # update: the new version opens its window
    web.state.show = appwindow.show
    web.state.visible = appwindow.visible
    icon.run_detached()
    appwindow.run(URL, TITLE, APP_DIR / "assets" / "kosnica_laser.ico", DATA / "webview",
                  hidden="--tiho" in flags, closing=closing)
    if not quitting["v"]:                       # closed with X, nothing unsaved: quit like the Quit button
        quitting["v"] = True
        m._stop(False)
    hard_exit()


def main():
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if "--instaliraj" in flags:
        install()
    if "--uninstall" in flags:          # called by the uninstaller (Setup.exe)
        import winsetup
        try:
            post("api/shutdown")
        except Exception:
            pass  # app not running: nothing to stop before unregistering
        winsetup.unregister()
        return
    if "--restart" in flags and alive():
        stop_old()
    h = health()
    if h:
        if "--tiho" not in flags:
            # Windows gave this start (double click) the right to take focus: pass it to the running app,
            # otherwise its window opens behind the current one (appwindow 1.4, PDFactory 4.12.2026)
            try:
                import appwindow
                appwindow.allow_foreground(h.get("pid"))
            except Exception:
                log.exception("allow foreground")
            try:
                shown = post("api/show").get("ok")       # own window (appwindow) of the running app
            except Exception:
                shown = False
            if not shown and not focus_window():
                open_window()
        return
    t = threading.Thread(target=serve, name="server", daemon=True)
    t.start()
    for _ in range(100):
        if health():
            break
        time.sleep(0.15)
    else:
        log.error("server not up after 15 s")
        return
    threading.Thread(target=refresh_windows_setup, name="windows-setup", daemon=True).start()
    # after a silent update the installer starts us with --updated: the old window is still open and reloads by itself
    # after a restart (Update now in a git copy) the old window is still open and reloads by itself too
    import appwindow
    own = sys.platform == "win32" and "--edge" not in flags and appwindow.available()
    log.info("window: %s", "own (WebView2)" if own else "Edge --app")
    if not own and "--tiho" not in flags and not (("--updated" in flags or "--restart" in flags) and app_windows()):
        open_window()
    try:
        import pystray
        from PIL import Image
        from main import app as web, hard_exit

        def quit_all(icon=None, _=None):
            close_windows()
            if icon:
                icon.stop()
            hard_exit()
        def ask_quit(icon, _):
            """P4: the question is asked in the app window, not here."""
            import main as m
            m.ASK_QUIT = True
            if not focus_window():
                open_window()
        if own:
            own_window(flags, pystray, Image, web, hard_exit)
            return
        icon = pystray.Icon("kosnica-laser", Image.open(APP_DIR / "assets" / "kosnica_laser_256.png"), TITLE, menu=pystray.Menu(
            pystray.MenuItem("Otvori Košnicu Laser", lambda i, _: (focus_window() or open_window()), default=True),
            pystray.MenuItem("Ugasi", ask_quit)))
        web.state.quit = lambda: quit_all(icon)

        def watch_window():
            """X on the window: Edge just closes it, the server cannot tell. When no app window has been
            open for 3 s (a reload keeps the window), main.window_closed() quits unless "keep in tray"."""
            import main as m
            seen, gone = False, 0
            while True:
                time.sleep(1)
                if app_windows():
                    seen, gone = True, 0
                elif seen:
                    gone += 1
                    if gone == 3:
                        seen = False
                        if m.window_closed() == "ask":
                            open_window()          # it asks Save / Don't save, then quits or stays
        if sys.platform == "win32":
            threading.Thread(target=watch_window, name="prozor-zatvoren", daemon=True).start()
        web.state.stop = lambda: (icon.stop(), hard_exit())      # update: server only, the window waits and reloads
        icon.run()
    except Exception as e:
        log.warning("tray not available: %s", e)
        t.join()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.exception("launcher crashed")
        raise
