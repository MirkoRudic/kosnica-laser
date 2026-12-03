"""Pisanje Ruida .rd (RDWorks V8, MBL GS1410C) — po strukturi fajla T2SRCE.rd koji je RDWorks napravio.
Za sada samo slojevi SEČENJA (vektori)."""
def sw(b, magic=0x88):
    # inverz od rd.unsw
    fb=b&0x80; lb=b&1; b=b-fb-lb; b|=lb<<7; b|=fb>>7; b^=magic; return (b+1)&0xFF
def enc(data): return bytes(sw(b) for b in data)
def a35(mm):
    v=int(round(mm*1000)) & ((1<<35)-1); return bytes(((v>>(7*i))&0x7F) for i in range(4,-1,-1))
def p14(pct):
    v=int(round(pct/100*16383)); return bytes([(v>>7)&0x7F, v&0x7F])
def xy(x,y): return a35(x)+a35(y)
BOJE=[bytes(5), bytes.fromhex('00077C0000')]  # 0 crna, 1 plava (iz T2SRCE)
def napravi(slojevi):
    """slojevi: lista dict(brzina mm/s, snaga %, putanje=[[(x,y),...],...]) – mm, x,y >= 0"""
    pts=[p for s in slojevi for q in s['putanje'] for p in q]
    X0=min(p[0] for p in pts); Y0=min(p[1] for p in pts); X1=max(p[0] for p in pts); Y1=max(p[1] for p in pts)
    o=bytearray()
    o+=b'\xD8\x12'+b'\xF0'+b'\xF1\x02\x00'+b'\xD8\x00'
    o+=b'\xE7\x06'+xy(0,0)+b'\xE7\x03'+xy(X0,Y0)+b'\xE7\x07'+xy(X1,Y1)+b'\xE7\x50'+xy(X0,Y0)+b'\xE7\x51'+xy(X1,Y1)
    o+=b'\xE7\x04\x00\x01\x00\x01'+xy(0,0)+b'\xE7\x05\x00'
    for i,s in enumerate(slojevi):
        ps=[p for q in s['putanje'] for p in q]
        mn=xy(min(p[0] for p in ps),min(p[1] for p in ps)); mx=xy(max(p[0] for p in ps),max(p[1] for p in ps))
        o+=b'\xC9\x04'+bytes([i])+a35(s['brzina'])
        for c in (0x31,0x32,0x41,0x42): o+=bytes([0xC6,c,i])+p14(s['snaga'])
        o+=b'\xCA\x06'+bytes([i])+BOJE[i%len(BOJE)]
        o+=b'\xCA\x41'+bytes([i, 2 if s.get('mod')=='scan' else 0])   # kao T2SRCE: 2 = gravura, 0 = sečenje
        o+=b'\xE7\x52'+bytes([i])+mn+b'\xE7\x53'+bytes([i])+mx+b'\xE7\x61'+bytes([i])+mn+b'\xE7\x62'+bytes([i])+mx
    o+=b'\xCA\x22'+bytes([len(slojevi)-1])
    for i in range(len(slojevi)): o+=b'\xE7\x54'+bytes([i])+bytes(5)
    for i in range(len(slojevi)): o+=b'\xE7\x55'+bytes([i])+bytes(5)
    o+=b'\xF1\x03'+xy(0,0)+b'\xF1\x00\x00'+b'\xF1\x01\x00'+b'\xF2\x00\x00'+b'\xF2\x01\x00'
    o+=b'\xF2\x02'+bytes.fromhex('052A391C41046A150820')
    o+=b'\xF2\x03'+xy(X0,Y0)+b'\xF2\x04'+xy(X1,Y1)+b'\xF2\x06'+xy(0,0)+b'\xF2\x07\x00'
    o+=b'\xF2\x05\x00\x01\x00\x01'+xy(-X1,Y1)
    o+=b'\xEA\x00'+b'\xE7\x60\x00'+b'\xE7\x13'+xy(X0,Y0)+b'\xE7\x17'+xy(X1,Y1)+b'\xE7\x23'+xy(0,0)+b'\xE7\x24\x00'
    o+=b'\xE7\x37'+xy(-X1,Y1)+b'\xE7\x08\x00\x01\x00\x01'+xy(-X1,Y1)
    for i,s in enumerate(slojevi):
        sc=s.get('mod')=='scan'
        o+=b'\xCA\x01'+(b'\x01' if sc else b'\x00')+b'\xCA\x02'+bytes([i])+b'\xCA\x01\x30'+b'\xCA\x01\x10'+b'\xCA\x01\x13'
        o+=b'\xC9\x02'+a35(s['brzina'])
        if sc:
            for c in (0x01,0x02,0x21,0x22): o+=bytes([0xC6,c])+p14(s['snaga'])
            o+=b'\xC6\x12'+a35(0)+b'\xC6\x13'+a35(0)+b'\xCA\x03\x3F'
        else:
            o+=b'\xC6\x12'+a35(0)+b'\xC6\x13'+a35(0)
            for c in (0x50,0x51,0x01,0x02,0x21,0x22): o+=bytes([0xC6,c])+p14(s['snaga'])
            o+=b'\xCA\x03\x3F'+b'\xCA\x10\x00'
        for q in s['putanje']:
            o+=b'\x88'+xy(*q[0])
            for p in q[1:]: o+=b'\xA8'+xy(*p)
        if i==len(slojevi)-1: o+=b'\xEB'
        o+=b'\xE7\x00'
    o+=b'\xDA\x01\x06\x20'+xy(23.449,23.449)+b'\xD7'
    return enc(o)
