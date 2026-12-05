"""VAJB winsetup 1.5 - Windows integration of a local app (RULES.md P1, P8, P9, UI4). Based on PDFactory winsetup.py.
Everything per-user (HKCU), no admin rights.

    import winsetup
    winsetup.init(name="Košnica Print", launcher="KosnicaPrint.pyw", icon="assets/app.ico",
                  assoc=None)                     # or {"ext": ".pdf", "progid": "MyApp.PDF", "icon": "assets/file.ico",
                                                  #     "desc": "PDF document", "app_desc": "Read and edit PDF files"}
    winsetup.INSTALLED                            # True = installed by <App>-Setup.exe (own Python in <app>/python)
    winsetup.refresh()                            # at every start: exe with icon, shortcut (dev copy), registration
    winsetup.desktop_shortcut(); winsetup.set_autostart(True/False); winsetup.autostart_enabled()
    winsetup.register(); winsetup.unregister(); winsetup.uninstall()        # P9 (Settings -> Deinstaliraj)
    winsetup.is_default(); winsetup.open_default_apps()                     # only with assoc
    winsetup.ask_open(...); winsetup.ask_save(...); winsetup.ask_folder(...); winsetup.show_in_folder(path)
    winsetup.edge_prefs(DATA / "edge")         # before opening the window (P3): no Edge mini menu over selected text

Launcher flags the installer calls (see moduli/installer/UPUTSTVO.md): --tiho, --uninstall, --want-default.
Needs: applog, tempdir (for PowerShell scripts), pywin32 (exe icon in a dev copy).
"""
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

import applog

log = applog.get("windows")
WIN = sys.platform == "win32"
NOWIN = 0x08000000
APP_DIR = Path(__file__).resolve().parents[1]      # module lives in <app>/app/
NAME = "App"
EXE = "App.exe"
LAUNCHER = APP_DIR / "app.pyw"
ICON = APP_DIR / "assets" / "app.ico"
ASSOC: dict | None = None
INSTALLED = False
T = {"open": "Otvori", "save": "Sačuvaj kao", "folder": "Izaberi folder", "all": "Svi fajlovi"}


def init(name: str, launcher: str, icon: str, assoc: dict | None = None, labels: dict | None = None, publisher: str = "VAJB"):
    global NAME, EXE, LAUNCHER, ICON, ASSOC, INSTALLED, PUBLISHER
    NAME, ASSOC, PUBLISHER = name, assoc, publisher
    EXE = re.sub(r"[^A-Za-z0-9]", "", _ascii(name)) + ".exe"
    LAUNCHER, ICON = APP_DIR / launcher, APP_DIR / icon
    INSTALLED = (APP_DIR / "python" / EXE).exists()
    T.update(labels or {})


PUBLISHER = "VAJB"


def _ascii(s: str) -> str:
    return s.translate(str.maketrans("čćžšđČĆŽŠĐ", "cczsdCCZSD"))


def _slug() -> str:
    return re.sub(r"[^A-Za-z0-9]", "", _ascii(NAME))


def pythonw() -> str:
    exe = Path(sys.executable)
    w = exe.with_name("pythonw.exe")
    return str(w if w.exists() else exe)


_exe_lock = threading.Lock()


def app_exe() -> str:
    """<App>.exe: Windows takes the program's name and icon from the .exe (with pythonw.exe it says 'Python')."""
    if INSTALLED:                  # made with rcedit at build time
        return str(APP_DIR / "python" / EXE)
    with _exe_lock:                # launcher threads call this at the same time (measured: EndUpdateResource error 110)
        return _app_exe()


def _app_exe() -> str:
    """Dev copy: copy of the venv's pythonw.exe with our icon; falls back to pythonw.exe if the copy doesn't start the venv."""
    if not WIN:
        return pythonw()
    src = Path(pythonw())
    dst = src.with_name(EXE)
    ok_flag = dst.with_suffix(".ok")
    try:
        stamp = f"{src.stat().st_size}:{src.stat().st_mtime_ns}:{ICON.stat().st_mtime_ns}"
        if dst.exists() and ok_flag.exists() and ok_flag.read_text() == stamp:
            return str(dst)
        tmp = dst.with_suffix(".new.exe")
        import shutil
        shutil.copy2(src, tmp)
        _set_exe_icon(tmp, ICON)
        r = subprocess.run([str(tmp), "-c", "import sys;print('PREFIX=' + sys.prefix)"], capture_output=True, text=True,
                           timeout=60, creationflags=NOWIN)
        # libraries may print warnings on stdout: only the marked line counts (measured: PyMuPDF "fitz API is deprecated")
        prefix = next((l[7:] for l in (r.stdout or "").splitlines() if l.startswith("PREFIX=")), "").strip()
        if r.returncode or Path(prefix).resolve() != src.parents[1].resolve():
            log.warning("%s does not start the venv (rc=%s, %s %s)", EXE, r.returncode, prefix, r.stderr[-200:])
            tmp.unlink(missing_ok=True)
            return str(src)
        old = dst.with_name(dst.stem + ".old.exe")
        try:
            old.unlink(missing_ok=True)
        except OSError:
            pass  # namerno: najbolji pokušaj, ne sme da obori rad
        try:
            if dst.exists():
                os.replace(dst, old)     # a running .exe can't be overwritten, but it can be renamed
            os.replace(tmp, dst)
        except OSError:
            tmp.unlink(missing_ok=True)
            log.warning("%s in use, icon updated on next start", EXE)
            return str(dst) if dst.exists() else str(src)
        ok_flag.write_text(stamp)
        log.info("%s ready", EXE)
        return str(dst)
    except Exception:
        log.exception("%s not made", EXE)
        return str(dst) if dst.exists() else str(src)


def _set_exe_icon(exe: Path, ico: Path):
    """Replaces the icon group of an .exe with the icons from an .ico (pywin32 resource API)."""
    import struct
    import win32api
    import win32con
    data = ico.read_bytes()
    _, _, count = struct.unpack_from("<HHH", data, 0)
    entries = [struct.unpack_from("<BBBBHHII", data, 6 + 16 * i) for i in range(count)]
    mod = win32api.LoadLibraryEx(str(exe), 0, 0x2)  # LOAD_LIBRARY_AS_DATAFILE
    try:
        groups = win32api.EnumResourceNames(mod, win32con.RT_GROUP_ICON) or [1]
        langs = win32api.EnumResourceLanguages(mod, win32con.RT_GROUP_ICON, groups[0]) or [1033]
    finally:
        win32api.FreeLibrary(mod)
    h = win32api.BeginUpdateResource(str(exe), False)
    grp = struct.pack("<HHH", 0, 1, count)
    for i, (w, hh, colors, res, planes, bits, size, off) in enumerate(entries):
        rid = 200 + i
        win32api.UpdateResource(h, win32con.RT_ICON, rid, data[off:off + size], langs[0])
        grp += struct.pack("<BBBBHHIH", w, hh, colors, res, planes, bits, size, rid)
    win32api.UpdateResource(h, win32con.RT_GROUP_ICON, groups[0], grp, langs[0])
    win32api.EndUpdateResource(h, False)


def _ps(script: str) -> bool:
    """Runs a PowerShell script from a file in data/tmp (quotes in -Command get mangled by Windows)."""
    import tempdir
    f = tempdir.file(".ps1", "ps")
    f.write_text(script, encoding="utf-8-sig")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(f)],
                           capture_output=True, text=True, creationflags=NOWIN, timeout=60)
    finally:
        f.unlink(missing_ok=True)
    if r.returncode:
        log.error("powershell: %s", (r.stderr or r.stdout)[-400:])
    return r.returncode == 0


def _psq(v) -> str:
    """Text for a PowerShell single-quoted string. PowerShell also ends such a string at ‘ ’ ‚ ‛, not only
    at ' (a folder like "Mirko’s files" broke the shortcut script), so every one of them is doubled."""
    return "".join(c * 2 if c in "'\u2018\u2019\u201a\u201b" else c for c in str(v))


def _shortcut(lnk: Path, args: str = ""):
    q = _psq
    s = (f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{q(lnk)}')\n"
         f"$s.TargetPath = '{q(app_exe())}'\n"
         f"$s.Arguments = '\"{q(LAUNCHER)}\" {q(args)}'\n"
         f"$s.WorkingDirectory = '{q(APP_DIR)}'\n"
         f"$s.IconLocation = '{q(ICON)},0'\n"
         f"$s.Description = '{q(NAME)}'\n"
         "$s.Save()\n")
    return _ps(s)


def _desktop() -> Path:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            return Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0]))
    except OSError:
        return Path.home() / "Desktop"


def _startup_dir() -> Path:
    return Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def desktop_shortcut():
    """P1: one shortcut on the Desktop; an older shortcut of this app is replaced."""
    ok = _shortcut(_desktop() / f"{NAME}.lnk")
    log.info("desktop shortcut: %s", ok)
    return ok


def autostart_enabled() -> bool:
    return WIN and (_startup_dir() / f"{NAME}.lnk").exists()


def set_autostart(on: bool):
    if not WIN:
        return False
    lnk = _startup_dir() / f"{NAME}.lnk"
    if on:
        return _shortcut(lnk, "--tiho")
    lnk.unlink(missing_ok=True)
    return True


def edge_prefs(profile) -> None:
    """P3: Edge settings for the app's own profile, written only while Edge with that profile is not running
    (it rewrites the file on exit): no mini menu over selected text (edge_quick_search.show_mini_menu, measured 24.11.2026)."""
    import json
    if (Path(profile) / "lockfile").exists():
        return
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


def register():
    """Program name for Windows (Task Manager, Open with) and, with assoc, the file type for Default apps."""
    if not WIN:
        return False
    import winreg
    exe = app_exe()
    C = winreg.HKEY_CURRENT_USER

    def put(path, name, value):
        with winreg.CreateKey(C, path) as k:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
    mui = r"Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache"
    put(mui, exe + ".FriendlyAppName", NAME)
    put(mui, exe + ".ApplicationCompany", PUBLISHER)
    if ASSOC:
        a = ASSOC
        cmd = f'"{exe}" "{LAUNCHER}" "%1"'
        base = rf"Software\Classes\{a['progid']}"
        put(base, "", a.get("desc", NAME))
        put(base + r"\DefaultIcon", "", f"{APP_DIR / a.get('icon', ICON)},0")
        put(base + r"\shell\open\command", "", cmd)
        put(base + r"\shell\open", "FriendlyAppName", NAME)
        put(base + r"\Application", "ApplicationName", NAME)
        put(base + r"\Application", "ApplicationIcon", f"{ICON},0")
        put(base + r"\Application", "ApplicationCompany", PUBLISHER)
        put(rf"Software\Classes\{a['ext']}\OpenWithProgids", a["progid"], "")
        if Path(exe).name == EXE:      # never on pythonw.exe: that key is shared by every Python app
            app = rf"Software\Classes\Applications\{EXE}"
            put(app, "FriendlyAppName", NAME)
            put(app + r"\shell\open\command", "", cmd)
            put(app + r"\SupportedTypes", a["ext"], "")
        cap = rf"Software\{_slug()}\Capabilities"
        put(cap, "ApplicationName", NAME)
        put(cap, "ApplicationDescription", a.get("app_desc", NAME))
        put(cap, "ApplicationIcon", f"{ICON},0")
        put(cap + r"\FileAssociations", a["ext"], a["progid"])
        put(r"Software\RegisteredApplications", _slug(), cap)
        try:
            import ctypes
            ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)  # SHCNE_ASSOCCHANGED
        except Exception:
            pass  # namerno: najbolji pokušaj, ne sme da obori rad
    log.info("registered")
    return True


def refresh():
    """At every start (P1): exe with icon, registration, Desktop shortcut in a dev copy (the installer makes its own)."""
    if not WIN:
        return
    try:
        register()
        if not INSTALLED:
            desktop_shortcut()
        if autostart_enabled():
            set_autostart(True)       # path may have changed (folder moved)
    except Exception:
        log.exception("windows refresh")


def current_default() -> str:
    """ProgId Windows really uses for the extension (AssocQueryString knows every Windows 11 variant;
    UserChoiceLatest\\ProgId in the registry was missed by a plain registry read)."""
    if not (WIN and ASSOC):
        return ""
    try:
        import ctypes
        from ctypes import wintypes
        f = ctypes.windll.shlwapi.AssocQueryStringW
        f.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        n = wintypes.DWORD(512)
        buf = ctypes.create_unicode_buffer(512)
        if f(0, 20, ASSOC["ext"], None, buf, ctypes.byref(n)) == 0 and buf.value:   # ASSOCSTR_PROGID
            return buf.value
    except Exception:
        log.exception("AssocQueryString")
    return ""


_last_default = None


def is_default() -> bool:
    global _last_default
    cur = current_default()
    if cur != _last_default:          # logged once per change
        log.info("default for %s is %r", ASSOC and ASSOC["ext"], cur)
        _last_default = cur
    return bool(ASSOC) and (cur == ASSOC["progid"] or EXE.lower() in cur.lower())


def _front_settings_window(timeout=8.0):
    """Settings opened by the background server starts behind the app (Windows foreground lock).
    Finds its window and brings it to the front (Alt-key trick unlocks SetForegroundWindow)."""
    import ctypes
    import time
    from ctypes import wintypes
    u = ctypes.windll.user32
    titles = ("Settings", "Postavke", "Settings", "Postavke sustava", "Einstellungen")
    end = time.time() + timeout
    while time.time() < end:
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def each(h, _):
            if u.IsWindowVisible(h):
                b = ctypes.create_unicode_buffer(128)
                u.GetWindowTextW(h, b, 128)
                c = ctypes.create_unicode_buffer(64)
                u.GetClassNameW(h, c, 64)
                if b.value in titles and c.value == "ApplicationFrameWindow":
                    found.append(h)
            return True
        u.EnumWindows(each, 0)
        if found:
            h = found[0]
            u.keybd_event(0x12, 0, 0, 0)        # Alt down
            u.keybd_event(0x12, 0, 2, 0)        # Alt up
            if u.IsIconic(h):
                u.ShowWindow(h, 9)
            u.SetForegroundWindow(h)
            u.BringWindowToTop(h)
            log.info("settings window in front")
            return True
        time.sleep(0.25)
    log.warning("settings window not found")
    return False


# a tiny file of the type, only so Windows shows its "Open with" list; when it comes back to this app
# (the user picked it), the launcher just brings the window forward (is_marker)
MARKER = "choose-default"


def is_marker(path) -> bool:
    return bool(path) and Path(path).stem == MARKER


def _marker(ext: str) -> Path:
    d = Path(__file__).resolve().parents[1] / "data" / "tmp"
    d.mkdir(parents=True, exist_ok=True)
    f = d / (MARKER + ext)
    body = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n")
    f.write_bytes(body if ext == ".pdf" else b"")
    return f


def _open_with_dialog(ext: str) -> bool:
    """Windows' own "How do you want to open this file?" with "Always use this app" (SHOpenWithDialog, P10).
    Measured 26.11.2026, Windows 10: OAIF_REGISTER_EXT / FORCE_REGISTRATION only show "To change your default
    apps, go to Settings" and return S_OK; Settings → Default apps there has no search. So a real file + EXEC."""
    import ctypes
    from ctypes import wintypes

    class OPENASINFO(ctypes.Structure):
        _fields_ = [("pcszFile", wintypes.LPCWSTR), ("pcszClass", wintypes.LPCWSTR), ("oaifInFlags", ctypes.c_int)]

    f = ctypes.windll.shell32.SHOpenWithDialog
    f.argtypes = [wintypes.HWND, ctypes.POINTER(OPENASINFO)]
    f.restype = ctypes.c_long
    info = OPENASINFO(str(_marker(ext)), None, 0x01 | 0x04)     # OAIF_ALLOW_REGISTRATION | OAIF_EXEC
    ctypes.windll.ole32.CoInitialize(None)
    hr = f(None, ctypes.byref(info)) & 0xFFFFFFFF
    log.info("open-with dialog %s: 0x%08X", ext, hr)
    return hr in (0, 0x800704C7)                    # S_OK or cancelled by the user


def _choose_default():
    try:
        if ASSOC and _open_with_dialog(ASSOC["ext"]):
            return
    except Exception:
        log.exception("open-with dialog failed")
    os.startfile(f"ms-settings:defaultapps?registeredAppUser={_slug()}")
    _front_settings_window()


def open_default_apps() -> threading.Thread:
    """Windows lets only the user pick the default program: its "Open with" list, else Settings (P10)."""
    register()
    t = threading.Thread(target=_choose_default, name="choose-default", daemon=True)
    t.start()
    return t


def unregister():
    """Removes what register() and set_autostart() wrote (HKCU only)."""
    if not WIN:
        return
    import winreg
    C = winreg.HKEY_CURRENT_USER

    def rmtree(path):
        try:
            with winreg.OpenKey(C, path) as k:
                subs, i = [], 0
                while True:
                    try:
                        subs.append(winreg.EnumKey(k, i))
                        i += 1
                    except OSError:
                        break
            for sub in subs:
                rmtree(path + "\\" + sub)
            winreg.DeleteKey(C, path)
        except OSError:
            pass  # namerno: najbolji pokušaj, ne sme da obori rad

    def rmval(path, name):
        try:
            with winreg.OpenKey(C, path, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, name)
        except OSError:
            pass  # namerno: najbolji pokušaj, ne sme da obori rad
    if ASSOC:
        rmtree(rf"Software\Classes\{ASSOC['progid']}")
        rmtree(rf"Software\Classes\Applications\{EXE}")
        rmtree(rf"Software\{_slug()}")
        rmval(rf"Software\Classes\{ASSOC['ext']}\OpenWithProgids", ASSOC["progid"])
        rmval(r"Software\RegisteredApplications", _slug())
    (_startup_dir() / f"{NAME}.lnk").unlink(missing_ok=True)
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)
    except Exception:
        pass  # namerno: najbolji pokušaj, ne sme da obori rad
    log.info("unregistered")


def uninstall() -> str:
    """P9, Settings -> Deinstaliraj. Installed: unins000.exe /SILENT starts ~2 s later (after the app has exited, so its
    files can go). Dev copy (git folder): only what the install wrote in Windows is removed; the folder stays.
    The caller then shuts the app down (POST /api/shutdown)."""
    if not WIN:
        return "none"
    if INSTALLED:
        exe = sorted(APP_DIR.glob("unins*.exe"))
        if not exe:
            log.error("uninstall: unins*.exe missing in %s", APP_DIR)
            return "missing"
        subprocess.Popen(f'cmd /c ping -n 3 127.0.0.1 >nul & "{exe[-1]}" /SILENT /SUPPRESSMSGBOXES /NORESTART',
                         creationflags=NOWIN | 0x00000008, close_fds=True)   # CREATE_NO_WINDOW | DETACHED_PROCESS
        return "installed"
    unregister()
    (_desktop() / f"{NAME}.lnk").unlink(missing_ok=True)
    return "dev"


# ---------- file dialogs (standard Windows Open / Save / folder, owned by the app window) ----------
# Plain Win32 (comdlg32 / shell32) through ctypes: no tkinter, which the installed build's embedded Python lacks.

_dlg_lock = threading.Lock()


def _owner():
    """The app window, so the dialog opens in front of it and is modal to it."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        if u.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(256)
            u.GetWindowTextW(h, b, 256)
            if b.value.startswith(NAME):
                found.append(h)
        return True
    u.EnumWindows(each, 0)
    if found:
        u.keybd_event(0x12, 0, 0, 0)
        u.keybd_event(0x12, 0, 2, 0)
        u.SetForegroundWindow(found[0])
    return found[0] if found else None


def _ofn(title, initial_dir, initial_file, filters, flags, save=False, def_ext=None):
    import ctypes
    from ctypes import wintypes

    class OPENFILENAMEW(ctypes.Structure):
        _fields_ = [("lStructSize", wintypes.DWORD), ("hwndOwner", wintypes.HWND), ("hInstance", wintypes.HINSTANCE),
                    ("lpstrFilter", wintypes.LPCWSTR), ("lpstrCustomFilter", wintypes.LPWSTR), ("nMaxCustFilter", wintypes.DWORD),
                    ("nFilterIndex", wintypes.DWORD), ("lpstrFile", ctypes.c_void_p), ("nMaxFile", wintypes.DWORD),
                    ("lpstrFileTitle", wintypes.LPWSTR), ("nMaxFileTitle", wintypes.DWORD), ("lpstrInitialDir", wintypes.LPCWSTR),
                    ("lpstrTitle", wintypes.LPCWSTR), ("Flags", wintypes.DWORD), ("nFileOffset", wintypes.WORD),
                    ("nFileExtension", wintypes.WORD), ("lpstrDefExt", wintypes.LPCWSTR), ("lCustData", wintypes.LPARAM),
                    ("lpfnHook", ctypes.c_void_p), ("lpTemplateName", wintypes.LPCWSTR), ("pvReserved", ctypes.c_void_p),
                    ("dwReserved", wintypes.DWORD), ("FlagsEx", wintypes.DWORD)]
    n = 65536
    buf = ctypes.create_unicode_buffer(n)
    if initial_file:
        buf.value = initial_file
    o = OPENFILENAMEW()
    o.lStructSize = ctypes.sizeof(OPENFILENAMEW)
    o.hwndOwner = _owner()
    o.lpstrFilter = "".join(f"{a}\0{b}\0" for a, b in filters) + "\0"
    o.lpstrFile = ctypes.cast(buf, ctypes.c_void_p)
    o.nMaxFile = n
    o.lpstrInitialDir = initial_dir
    o.lpstrTitle = title
    o.Flags = flags
    o.lpstrDefExt = def_ext
    fn = ctypes.windll.comdlg32.GetSaveFileNameW if save else ctypes.windll.comdlg32.GetOpenFileNameW
    if not fn(ctypes.byref(o)):
        return None
    raw = ctypes.wstring_at(ctypes.addressof(buf), n)
    return raw.split("\0\0", 1)[0].split("\0")


def ask_open(initial_dir: str | None = None, multiple=True, filters=None) -> list[str]:
    """filters: [("PDF", "*.pdf"), ...]"""
    with _dlg_lock:
        OFN_EXPLORER, OFN_FILEMUSTEXIST, OFN_ALLOWMULTISELECT, OFN_HIDEREADONLY = 0x80000, 0x1000, 0x200, 0x4
        parts = _ofn(T["open"], initial_dir or str(Path.home() / "Documents"), None, filters or [(T["all"], "*.*")],
                     OFN_EXPLORER | OFN_FILEMUSTEXIST | OFN_HIDEREADONLY | (OFN_ALLOWMULTISELECT if multiple else 0))
        if not parts:
            return []
        if len(parts) == 1:
            return parts
        return [str(Path(parts[0]) / f) for f in parts[1:]]       # folder, then the file names


def ask_save(initial: str, filters=None, def_ext: str | None = None) -> str | None:
    """initial: suggested full path (folder + name)."""
    with _dlg_lock:
        OFN_EXPLORER, OFN_OVERWRITEPROMPT, OFN_HIDEREADONLY = 0x80000, 0x2, 0x4
        p = Path(initial)
        parts = _ofn(T["save"], str(p.parent), p.name, filters or [(T["all"], "*.*")],
                     OFN_EXPLORER | OFN_OVERWRITEPROMPT | OFN_HIDEREADONLY, save=True, def_ext=def_ext)
        return parts[0] if parts else None


def ask_folder(initial: str | None) -> str | None:
    with _dlg_lock:
        import ctypes
        from ctypes import wintypes

        class BROWSEINFOW(ctypes.Structure):
            _fields_ = [("hwndOwner", wintypes.HWND), ("pidlRoot", ctypes.c_void_p), ("pszDisplayName", wintypes.LPWSTR),
                        ("lpszTitle", wintypes.LPCWSTR), ("ulFlags", wintypes.UINT), ("lpfn", ctypes.c_void_p),
                        ("lParam", wintypes.LPARAM), ("iImage", ctypes.c_int)]
        ctypes.windll.ole32.CoInitialize(None)
        name = ctypes.create_unicode_buffer(260)
        bi = BROWSEINFOW(hwndOwner=_owner(), pszDisplayName=name, lpszTitle=T["folder"], ulFlags=0x0041)  # NEWDIALOGSTYLE | RETURNONLYFSDIRS
        sh = ctypes.windll.shell32
        sh.SHBrowseForFolderW.restype = ctypes.c_void_p
        pidl = sh.SHBrowseForFolderW(ctypes.byref(bi))
        if not pidl:
            return None
        path = ctypes.create_unicode_buffer(1024)
        sh.SHGetPathFromIDListW.argtypes = [ctypes.c_void_p, wintypes.LPWSTR]
        ok = sh.SHGetPathFromIDListW(pidl, path)
        ctypes.windll.ole32.CoTaskMemFree(ctypes.c_void_p(pidl))
        return path.value if ok else None


def show_in_folder(path: str):
    if WIN:
        subprocess.Popen(["explorer", "/select,", str(Path(path))], creationflags=NOWIN)
