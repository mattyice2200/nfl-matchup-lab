"""Read an R .rds file (gzip, XDR) into plain Python lists and dicts. Covers what nflverse's raw files use."""
import gzip, struct

def load(blob):
    b, p, refs = gzip.decompress(blob), 0, []
    def i4():
        nonlocal p
        p += 4
        return struct.unpack_from('>i', b, p - 4)[0]
    if b[:2] != b'X\n':
        raise ValueError('not an XDR rds file')
    p = 2
    version = i4(); i4(); i4()
    if version == 3:
        n = i4(); p += n  # native encoding name
    def size():
        n = i4()
        return n if n >= 0 else (i4() << 32) + i4()
    def pairs(flag):
        out = {}
        while flag & 255 in (2,):
            if flag & 0x200: item()
            tag = item() if flag & 0x400 else ''
            out[tag] = item()
            flag = i4()
        return out
    def item():
        nonlocal p
        flag = i4(); t = flag & 255
        if t in (254, 242, 253, 251, 252): return None
        if t == 255: return refs[(flag >> 8 or i4()) - 1]
        if t == 1:
            refs.append(item()); return refs[-1]
        if t == 9:
            n = i4()
            if n < 0: return None
            p += n
            return b[p - n:p].decode('utf-8', 'replace')
        if t == 2: return pairs(flag)
        if t in (10, 13):
            n = size(); v = list(struct.unpack_from(f'>{n}i', b, p)); p += 4 * n
            v = [None if x == -2147483648 else bool(x) if t == 10 else x for x in v]
        elif t == 14:
            n = size(); v = [None if x != x else x for x in struct.unpack_from(f'>{n}d', b, p)]; p += 8 * n
        elif t in (16, 19):
            v = [item() for _ in range(size())]
        elif t == 238:
            item(); state = item(); item()
            return state
        else:
            raise ValueError(f'unsupported R type {t}')
        attr = pairs(i4()) if flag & 0x200 else {}
        if attr.get('names') and t in (10, 13, 14, 16, 19):
            return dict(zip(attr['names'], v))
        return v
    return item()
