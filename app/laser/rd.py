"""VAJB rd 1.0 (copy of vajb-osnova moduli/laser/rd.py) - Ruida .rd files (RDWorks V8 format, MBL GS1410C) - write and read.

Writer: built from the structure of T2SRCE.rd made by RDWorks for this machine (vajb-osnova moduli/laser/rdpis.py,
3.12.2026). The machine reads and runs RDB.rd and A4PECAT2.rd written this way. tests/test_core.py checks byte by byte
that write() gives the same file as rdpis.napravi() for the proven case (one engraving + one cut layer).

Coordinates in the file: mm, x to the right, y down, origin (0, 0). The caller decides the mirror (job.py).
Layers: dict(mode="scan"|"cut", speed mm/s, power %, color (r, g, b), paths=[[(x, y), ...], ...]).
Scan = engraving: every path is one horizontal line (88 move to start, A8 burn to end). Cut = polylines.
Not proven on the machine (3.12.2026): more than 2 layers, a file with only cut layers (TESTRD1 was not shown).
"""


def _sw(b, magic=0x88):
    fb = b & 0x80
    lb = b & 1
    b = b - fb - lb
    b |= lb << 7
    b |= fb >> 7
    b ^= magic
    return (b + 1) & 0xFF


def _unsw(b, magic=0x88):
    b = (b - 1) & 0xFF
    b ^= magic
    fb = b & 0x80
    lb = b & 1
    b = b - fb - lb
    b |= lb << 7
    b |= fb >> 7
    return b


ENC = bytes(_sw(i) for i in range(256))
DEC = bytes(_unsw(i) for i in range(256))


def encode(data: bytes) -> bytes:
    return bytes(data).translate(ENC)


def decode(data: bytes) -> bytes:
    return bytes(data).translate(DEC)


def _n35(v: int) -> bytes:
    v &= (1 << 35) - 1
    return bytes((v >> (7 * i)) & 0x7F for i in range(4, -1, -1))


def a35(mm: float) -> bytes:
    return _n35(int(round(mm * 1000)))


def p14(pct: float) -> bytes:
    if not 0 <= pct <= 100:                     # 14 bits would wrap: 150 % -> 50 %, -10 % -> 90 % (QA 05.12 L1)
        raise ValueError(f"power out of range 0-100: {pct}")
    v = int(round(pct / 100 * 16383))
    return bytes([(v >> 7) & 0x7F, v & 0x7F])


def xy(x: float, y: float) -> bytes:
    return a35(x) + a35(y)


def color(rgb) -> bytes:
    """Layer color as RDWorks writes it: 0xBBGGRR in 5 x 7 bits (T2SRCE: black 0, blue 00 07 7C 00 00)."""
    r, g, b = rgb
    return _n35((b << 16) | (g << 8) | r)


def write(layers: list[dict]) -> bytes:
    pts = [p for s in layers for q in s["paths"] for p in q]
    if not pts:
        raise ValueError("empty job")
    for s in layers:
        if not s["speed"] > 0:                  # a35 would write a negative speed as a huge number
            raise ValueError(f"speed must be above 0: {s['speed']}")
    X0 = min(p[0] for p in pts)
    Y0 = min(p[1] for p in pts)
    X1 = max(p[0] for p in pts)
    Y1 = max(p[1] for p in pts)
    o = bytearray()
    o += b"\xD8\x12" + b"\xF0" + b"\xF1\x02\x00" + b"\xD8\x00"
    o += b"\xE7\x06" + xy(0, 0) + b"\xE7\x03" + xy(X0, Y0) + b"\xE7\x07" + xy(X1, Y1) + b"\xE7\x50" + xy(X0, Y0) + b"\xE7\x51" + xy(X1, Y1)
    o += b"\xE7\x04\x00\x01\x00\x01" + xy(0, 0) + b"\xE7\x05\x00"
    for i, s in enumerate(layers):
        ps = [p for q in s["paths"] for p in q]
        mn = xy(min(p[0] for p in ps), min(p[1] for p in ps))
        mx = xy(max(p[0] for p in ps), max(p[1] for p in ps))
        o += b"\xC9\x04" + bytes([i]) + a35(s["speed"])
        for c in (0x31, 0x32, 0x41, 0x42):
            o += bytes([0xC6, c, i]) + p14(s["power"])
        o += b"\xCA\x06" + bytes([i]) + color(s["color"])
        o += b"\xCA\x41" + bytes([i, 2 if s["mode"] == "scan" else 0])        # as T2SRCE: 2 = engraving, 0 = cut
        o += b"\xE7\x52" + bytes([i]) + mn + b"\xE7\x53" + bytes([i]) + mx + b"\xE7\x61" + bytes([i]) + mn + b"\xE7\x62" + bytes([i]) + mx
    o += b"\xCA\x22" + bytes([len(layers) - 1])
    for i in range(len(layers)):
        o += b"\xE7\x54" + bytes([i]) + bytes(5)
    for i in range(len(layers)):
        o += b"\xE7\x55" + bytes([i]) + bytes(5)
    o += b"\xF1\x03" + xy(0, 0) + b"\xF1\x00\x00" + b"\xF1\x01\x00" + b"\xF2\x00\x00" + b"\xF2\x01\x00"
    o += b"\xF2\x02" + bytes.fromhex("052A391C41046A150820")          # copied from T2SRCE, meaning unknown
    o += b"\xF2\x03" + xy(X0, Y0) + b"\xF2\x04" + xy(X1, Y1) + b"\xF2\x06" + xy(0, 0) + b"\xF2\x07\x00"
    o += b"\xF2\x05\x00\x01\x00\x01" + xy(-X1, Y1)
    o += b"\xEA\x00" + b"\xE7\x60\x00" + b"\xE7\x13" + xy(X0, Y0) + b"\xE7\x17" + xy(X1, Y1) + b"\xE7\x23" + xy(0, 0) + b"\xE7\x24\x00"
    o += b"\xE7\x37" + xy(-X1, Y1) + b"\xE7\x08\x00\x01\x00\x01" + xy(-X1, Y1)
    for i, s in enumerate(layers):
        sc = s["mode"] == "scan"
        o += b"\xCA\x01" + (b"\x01" if sc else b"\x00") + b"\xCA\x02" + bytes([i]) + b"\xCA\x01\x30" + b"\xCA\x01\x10" + b"\xCA\x01\x13"
        o += b"\xC9\x02" + a35(s["speed"])
        if sc:
            for c in (0x01, 0x02, 0x21, 0x22):
                o += bytes([0xC6, c]) + p14(s["power"])
            o += b"\xC6\x12" + a35(0) + b"\xC6\x13" + a35(0) + b"\xCA\x03\x3F"
        else:
            o += b"\xC6\x12" + a35(0) + b"\xC6\x13" + a35(0)
            for c in (0x50, 0x51, 0x01, 0x02, 0x21, 0x22):
                o += bytes([0xC6, c]) + p14(s["power"])
            o += b"\xCA\x03\x3F" + b"\xCA\x10\x00"
        for q in s["paths"]:
            o += b"\x88" + xy(*q[0])
            for p in q[1:]:
                o += b"\xA8" + xy(*p)
        if i == len(layers) - 1:
            o += b"\xEB"
        o += b"\xE7\x00"
    o += b"\xDA\x01\x06\x20" + xy(23.449, 23.449) + b"\xD7"      # copied from T2SRCE, meaning unknown
    return encode(bytes(o))


# ---------- reading (panel preview is drawn from the file itself) ----------

def _abs35(d) -> float:
    v = 0
    for x in d:
        v = (v << 7) | (x & 0x7F)
    if v >= 1 << 34:
        v -= 1 << 35
    return v / 1000


def _rel14(d) -> float:
    v = ((d[0] & 0x7F) << 7) | (d[1] & 0x7F)
    if v >= 1 << 13:
        v -= 1 << 14
    return v / 1000


def _p14(d) -> float:
    return round((((d[0] & 0x7F) << 7) | (d[1] & 0x7F)) * 100 / 16383, 1)


def parse(raw: bytes) -> dict:
    """{"layers": [{"no", "speed", "power", "mode", "color", "paths": [[(x, y), ...]]}]} from an .rd file.
    Reads absolute (88/A8) and relative (89/8A/8B, A9/AA/AB) moves; other commands are skipped by their known length."""
    d = decode(raw)
    n = len(d)
    info: dict[int, dict] = {}

    def lay(i):
        return info.setdefault(i, {"no": i, "speed": None, "power": None, "mode": None, "color": None, "paths": []})

    cur_layer = 0
    x = y = 0.0
    cur = None
    i = 0
    while i < n:
        c = d[i]
        if c == 0x88:
            x, y = _abs35(d[i + 1:i + 6]), _abs35(d[i + 6:i + 11])
            cur = [(x, y)]
            lay(cur_layer)["paths"].append(cur)
            i += 11
        elif c == 0xA8:
            x, y = _abs35(d[i + 1:i + 6]), _abs35(d[i + 6:i + 11])
            if cur is None:
                cur = [(x, y)]
                lay(cur_layer)["paths"].append(cur)
            else:
                cur.append((x, y))
            i += 11
        elif c in (0x89, 0xA9):
            x += _rel14(d[i + 1:i + 3])
            y += _rel14(d[i + 3:i + 5])
            if c == 0x89 or cur is None:
                cur = [(x, y)]
                lay(cur_layer)["paths"].append(cur)
            else:
                cur.append((x, y))
            i += 5
        elif c in (0x8A, 0xAA, 0x8B, 0xAB):
            if c in (0x8A, 0xAA):
                x += _rel14(d[i + 1:i + 3])
            else:
                y += _rel14(d[i + 1:i + 3])
            if c in (0x8A, 0x8B) or cur is None:
                cur = [(x, y)]
                lay(cur_layer)["paths"].append(cur)
            else:
                cur.append((x, y))
            i += 3
        elif c == 0xC9 and d[i + 1] == 0x04:
            lay(d[i + 2])["speed"] = _abs35(d[i + 3:i + 8])
            i += 8
        elif c == 0xC6 and d[i + 1] == 0x31:
            lay(d[i + 2])["power"] = _p14(d[i + 3:i + 5])
            i += 5
        elif c == 0xCA and d[i + 1] == 0x06:
            v = 0
            for b in d[i + 3:i + 8]:
                v = (v << 7) | (b & 0x7F)
            lay(d[i + 2])["color"] = (v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF)
            i += 8
        elif c == 0xCA and d[i + 1] == 0x41:
            lay(d[i + 2])["mode"] = "scan" if d[i + 3] == 2 else "cut"
            i += 4
        elif c == 0xCA and d[i + 1] == 0x02:
            cur_layer = d[i + 2]
            cur = None
            i += 3
        else:
            i += 1
    layers = []
    for k in sorted(info):
        L = info[k]
        L["paths"] = [p for p in L["paths"] if len(p) > 1]
        layers.append(L)
    return {"layers": layers}
