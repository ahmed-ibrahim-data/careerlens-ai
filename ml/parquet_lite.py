"""Minimal pure-Python Parquet reader (string columns, SNAPPY/UNCOMPRESSED/GZIP, PLAIN + dictionary encoding).
Only used as a FALLBACK when pyarrow is not installed. With pyarrow, pandas.read_parquet is used instead."""
import struct, zlib
import pandas as pd

# ---------- thrift compact protocol (just enough for the Parquet footer / page headers)
class _R:
    def __init__(s, b, p=0): s.b, s.p = b, p
    def byte(s): v = s.b[s.p]; s.p += 1; return v
    def varint(s):
        r = sh = 0
        while True:
            x = s.byte(); r |= (x & 0x7F) << sh; sh += 7
            if not x & 0x80: return r
    def zz(s): n = s.varint(); return (n >> 1) ^ -(n & 1)
    def binary(s): n = s.varint(); v = s.b[s.p:s.p + n]; s.p += n; return v
    def val(s, t):
        if t in (1, 2): return t == 1
        if t == 3: return s.byte()
        if t in (4, 5, 6): return s.zz()
        if t == 7: v = struct.unpack('<d', s.b[s.p:s.p + 8])[0]; s.p += 8; return v
        if t == 8: return s.binary()
        if t in (9, 10):
            h = s.byte(); n = h >> 4; et = h & 15
            if n == 15: n = s.varint()
            return [s.val(et) for _ in range(n)]
        if t == 12: return s.struct()
        if t == 11:
            n = s.varint()
            if n == 0: return {}
            kv = s.byte(); return {s.val(kv >> 4): s.val(kv & 15) for _ in range(n)}
        raise ValueError("thrift type %d" % t)
    def struct(s):
        d = {}; last = 0
        while True:
            h = s.byte()
            if h == 0: return d
            t = h & 15; dl = h >> 4
            fid = last + dl if dl else s.zz()
            last = fid; d[fid] = s.val(t)

# ---------- snappy (raw block format)
def snappy_decompress(buf):
    r = _R(buf); n = r.varint(); out = bytearray(); p = r.p; L = len(buf)
    while p < L:
        tag = buf[p]; p += 1; t = tag & 3
        if t == 0:
            ln = tag >> 2
            if ln >= 60:
                nb = ln - 59; ln = int.from_bytes(buf[p:p + nb], 'little'); p += nb
            ln += 1; out += buf[p:p + ln]; p += ln
        else:
            if t == 1: ln = ((tag >> 2) & 7) + 4; off = ((tag >> 5) << 8) | buf[p]; p += 1
            elif t == 2: ln = (tag >> 2) + 1; off = buf[p] | (buf[p + 1] << 8); p += 2
            else: ln = (tag >> 2) + 1; off = int.from_bytes(buf[p:p + 4], 'little'); p += 4
            s = len(out) - off
            if off >= ln: out += out[s:s + ln]
            else:
                for i in range(ln): out.append(out[s + i])
    assert len(out) == n, "snappy length mismatch"
    return bytes(out)

def _decomp(codec, b):
    if codec == 0: return b
    if codec == 1: return snappy_decompress(b)
    if codec == 2: return zlib.decompress(b, 31)
    raise NotImplementedError("compression codec %d (install pyarrow)" % codec)

# ---------- RLE / bit-packed hybrid
def _hybrid(buf, p, bw, count):
    out = []; bpb = (bw + 7) // 8
    while len(out) < count:
        r = _R(buf, p); h = r.varint(); p = r.p
        if h & 1:
            n = (h >> 1) * 8; nbytes = (h >> 1) * bw
            if bw == 0: out += [0] * n
            else:
                bits = int.from_bytes(buf[p:p + nbytes], 'little'); mask = (1 << bw) - 1
                out += [(bits >> (i * bw)) & mask for i in range(n)]
            p += nbytes
        else:
            n = h >> 1; v = int.from_bytes(buf[p:p + bpb], 'little') if bpb else 0; p += bpb
            out += [v] * n
    return out[:count], p

def _plain_strings(buf, n):
    out = []; p = 0
    for _ in range(n):
        l = int.from_bytes(buf[p:p + 4], 'little'); p += 4
        out.append(buf[p:p + l].decode('utf-8', 'replace')); p += l
    return out

def _read_chunk(f, cm, max_def):
    start = cm.get(11) or cm[9]
    if cm.get(11) is None and cm.get(9) is None: raise ValueError("no offsets")
    f.seek(min(x for x in (cm.get(11), cm[9]) if x)); data = f.read(cm[7]); p = 0
    codec = cm[4]; total = cm[5]; dictionary = None; values = []
    while p < len(data) and len(values) < total:
        r = _R(data, p); h = r.struct(); p = r.p; csize = h[3]; raw = data[p:p + csize]; p += csize
        if h[1] == 2:                                   # dictionary page
            dictionary = _plain_strings(_decomp(codec, raw), h[7][1]); continue
        if h[1] == 0:                                   # data page v1
            dh = h[5]; n = dh[1]; enc = dh[2]; page = _decomp(codec, raw); q = 0; defs = None
            if max_def:
                l = int.from_bytes(page[:4], 'little'); defs, _ = _hybrid(page, 4, 1, n); q = 4 + l
            body = page[q:]
        else:                                           # data page v2
            dh = h[8]; n = dh[1]; enc = dh[4]; dl = dh.get(5, 0); rl = dh.get(6, 0)
            defs = _hybrid(raw, rl, 1, n)[0] if max_def and dl else None
            body = raw[rl + dl:]
            if dh.get(7, True): body = _decomp(codec, body)
        nn = n if defs is None else sum(1 for d in defs if d == max_def)
        if enc in (2, 8):
            idx, _ = _hybrid(body, 1, body[0], nn); vals = [dictionary[i] for i in idx]
        elif enc == 0: vals = _plain_strings(body, nn)
        else: raise NotImplementedError("encoding %d (install pyarrow)" % enc)
        if defs is None: values += vals
        else:
            it = iter(vals); values += [next(it) if d == max_def else None for d in defs]
    return values

def read_parquet_lite(path, columns=None, max_rows=None):
    with open(path, 'rb') as f:
        f.seek(-8, 2); n = struct.unpack('<I', f.read(4))[0]; f.seek(-8 - n, 2)
        meta = _R(f.read(n)).struct()
        schema = meta[2][1:]
        names = [e[4].decode() for e in schema]; types = [e[1] for e in schema]
        want = [i for i, (nm, ty) in enumerate(zip(names, types)) if ty == 6 and (columns is None or nm in columns)]
        cols = {names[i]: [] for i in want}; total = 0
        for rg in meta[4]:
            for i in want:
                cm = rg[1][i][3]; cols[names[i]] += _read_chunk(f, cm, 1)
            total += rg[3]
            if max_rows and total >= max_rows: break
    return pd.DataFrame(cols)

def load_parquet(path, columns=None):
    try:
        return pd.read_parquet(path, columns=columns)
    except ImportError:
        print("pyarrow not found -> using built-in parquet_lite reader (slower)")
        return read_parquet_lite(path, columns)
