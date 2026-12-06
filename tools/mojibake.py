import re
CP = {}
for b in range(0x80, 0x100):
    try: CP[bytes([b]).decode('cp1252')] = b
    except Exception: CP[chr(b)] = b
MARK = re.compile('[ÃÂâ][' + re.escape(''.join(chr(b) for b in range(0x80,0xc0))) + re.escape(''.join(k for k,v in CP.items() if v>=0x80 and ord(k)>255)) + ']')
def _to_bytes(seg):
    out = bytearray()
    for ch in seg:
        o = ord(ch)
        if o < 0x80: out.append(o)
        elif ch in CP: out.append(CP[ch])
        else: return None
    return bytes(out)
def fix_mojibake(s, rounds=3):
    if not s: return s, 0
    total = 0
    for _ in range(rounds):
        if not MARK.search(s): break
        chars = list(s)
        i = 0; out = []; changed = 0
        # process runs of chars that are latin1/cp1252 encodable; try to decode utf-8
        n = len(chars)
        while i < n:
            # gather a run
            j = i
            while j < n and (ord(chars[j]) < 0x80 or chars[j] in CP): j += 1
            run = ''.join(chars[i:j])
            if j > i:
                b = _to_bytes(run)
                if b is not None and MARK.search(run):
                    try:
                        dec = b.decode('utf-8')
                        if dec != run: changed += 1
                        out.append(dec)
                    except UnicodeDecodeError:
                        # partial: decode greedily with replacement of invalid sequences left as-is
                        out.append(b.decode('utf-8', errors='surrogateescape').encode('utf-8','surrogateescape').decode('latin-1') if False else run)
                else:
                    out.append(run)
                i = j
            else:
                out.append(chars[i]); i += 1
        s = ''.join(out)
        total += changed
        if not changed: break
    return s, total
