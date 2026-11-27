#!/usr/bin/env python3
"""THE WORLD -- Thursday 26 November 2026, second edition.

One newspaper page summing up the day's world news, drawn in pure
standard-library Python. The bitmap, the serif type (a small TrueType
rasterizer over the bundled Liberation Serif fonts) and the PNG writer
are all built here, so two runs of the program produce byte-identical
output. 44 stories, 10 regions, 15 drawn scenes, statistics strip on
top, WHY IT MATTERS under the three lead stories.
"""
import math
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (253, 252, 247)
INK = (22, 22, 22)
SOFT = (92, 90, 82)
RED = (176, 30, 36)
BLUE = (28, 68, 138)
SKY = (212, 229, 238)
LAND = (214, 210, 194)
GOLD = (198, 148, 32)
GREEN = (38, 120, 70)
ORANGE = (214, 110, 30)
RULE = (180, 176, 166)
DARK = (32, 34, 44)
CREAM = (245, 240, 224)
PALE = (238, 234, 222)

canvas = bytearray(W * H * 3)
for _i in range(W * H):
    canvas[_i * 3] = PAPER[0]
    canvas[_i * 3 + 1] = PAPER[1]
    canvas[_i * 3 + 2] = PAPER[2]


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        canvas[o] = c[0]
        canvas[o + 1] = c[1]
        canvas[o + 2] = c[2]


def fill_rect(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        canvas[o:o + len(row)] = row


def h_rule(x, y, w, c, t=1):
    fill_rect(x, y, w, t, c)


def v_rule(x, y, h, c, t=1):
    fill_rect(x, y, t, h, c)


def outline(x, y, w, h, c, t=1):
    h_rule(x, y, w, c, t)
    h_rule(x, y + h - t, w, c, t)
    v_rule(x, y, h, c, t)
    v_rule(x + w - t, y, h, c, t)


def draw_line(x0, y0, x1, y1, c):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        set_px(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def fill_disc(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        d = yy - cy
        if abs(d) > r:
            continue
        dx = int(math.sqrt(r * r - d * d))
        fill_rect(cx - dx, yy, dx * 2 + 1, 1, c)


def draw_ring(cx, cy, r, c):
    for a in range(360):
        t = a * math.pi / 180.0
        set_px(cx + int(r * math.cos(t)), cy + int(r * math.sin(t)), c)


def fill_tri(x0, y0, x1, y1, x2, y2, c):
    pts = sorted([(y0, x0), (y1, x1), (y2, x2)])
    (ya, xa), (yb, xb), (yc, xc) = pts
    for y in range(ya, yc + 1):
        if y < yb:
            f = (y - ya) / (yb - ya) if yb != ya else 0.0
            xl = xa + (xb - xa) * f
            f2 = (y - ya) / (yc - ya) if yc != ya else 0.0
            xr = xa + (xc - xa) * f2
        else:
            f = (y - yb) / (yc - yb) if yc != yb else 0.0
            xl = xb + (xc - xb) * f
            f2 = (y - ya) / (yc - ya) if yc != ya else 0.0
            xr = xa + (xc - xa) * f2
        if xl > xr:
            xl, xr = xr, xl
        fill_rect(int(xl), y, int(xr) - int(xl) + 1, 1, c)


def fill_poly(points, c):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_rect(int(xs[i]), y, int(xs[i + 1]) - int(xs[i]) + 1, 1, c)


# ---------------------------------------------------------------------------
# Minimal TrueType reader: cmap format 4, hmtx, kern format 0, loca/glyf
# (simple + composite), quadratic outlines flattened to segments, then a
# 4x-supersampled scanline fill with non-zero winding. Deterministic.
# ---------------------------------------------------------------------------
class SerifFace:
    def __init__(self, path):
        self.raw = open(path, 'rb').read()
        d = self.raw
        ntab = struct.unpack('>H', d[4:6])[0]
        self.dir = {}
        for i in range(ntab):
            off = 12 + i * 16
            tag = d[off:off + 4].decode('latin1')
            _ck, toff, tlen = struct.unpack('>III', d[off + 4:off + 16])
            self.dir[tag] = (toff, tlen)
        o, _ = self.dir['head']
        self.units = struct.unpack('>H', d[o + 18:o + 20])[0]
        self.loc_long = struct.unpack('>h', d[o + 50:o + 52])[0] == 1
        o, _ = self.dir['maxp']
        self.nglyphs = struct.unpack('>H', d[o + 4:o + 6])[0]
        o, _ = self.dir['hhea']
        self.ascender = struct.unpack('>h', d[o + 4:o + 6])[0]
        self.descender = struct.unpack('>h', d[o + 6:o + 8])[0]
        self.nmetrics = struct.unpack('>H', d[o + 34:o + 36])[0]
        self.cap = 0
        if 'OS/2' in self.dir:
            o, _ = self.dir['OS/2']
            try:
                self.cap = struct.unpack('>h', d[o + 88:o + 90])[0]
            except struct.error:
                self.cap = 0
        if not self.cap:
            self.cap = int(self.units * 0.716)
        self._read_cmap()
        self._read_kern()
        self._glyphs = {}
        self._lines = {}

    def _read_cmap(self):
        d = self.raw
        o, _ = self.dir['cmap']
        nsub = struct.unpack('>H', d[o + 2:o + 4])[0]
        pick = None
        fallback = None
        for i in range(nsub):
            plat, enc, soff = struct.unpack('>HHI', d[o + 4 + i * 8:o + 12 + i * 8])
            fmt = struct.unpack('>H', d[o + soff:o + soff + 2])[0]
            if fmt != 4:
                continue
            if (plat, enc) == (3, 1):
                pick = o + soff
                break
            if fallback is None:
                fallback = o + soff
        sub = pick if pick is not None else fallback
        self.cmap = {}
        nseg = struct.unpack('>H', d[sub + 6:sub + 8])[0] // 2
        end0 = sub + 14
        start0 = end0 + 2 * nseg + 2
        delta0 = start0 + 2 * nseg
        range0 = delta0 + 2 * nseg
        for i in range(nseg):
            end = struct.unpack('>H', d[end0 + 2 * i:end0 + 2 * i + 2])[0]
            start = struct.unpack('>H', d[start0 + 2 * i:start0 + 2 * i + 2])[0]
            delta = struct.unpack('>h', d[delta0 + 2 * i:delta0 + 2 * i + 2])[0]
            roff = struct.unpack('>H', d[range0 + 2 * i:range0 + 2 * i + 2])[0]
            if start == 0xFFFF and end == 0xFFFF:
                break
            for cp in range(start, end + 1):
                if roff == 0:
                    gid = (cp + delta) % 65536
                else:
                    addr = range0 + 2 * i + roff + 2 * (cp - start)
                    gid = struct.unpack('>H', d[addr:addr + 2])[0]
                    if gid:
                        gid = (gid + delta) % 65536
                if gid:
                    self.cmap[cp] = gid

    def _read_kern(self):
        self.kern = {}
        if 'kern' not in self.dir:
            return
        d = self.raw
        o, _ = self.dir['kern']
        ntab = struct.unpack('>H', d[o + 2:o + 4])[0]
        p = o + 4
        for _ in range(ntab):
            _ver, length, fmt = struct.unpack('>HHH', d[p:p + 6])
            if fmt == 0:
                npairs = struct.unpack('>H', d[p + 6:p + 8])[0]
                q = p + 14
                for _i in range(npairs):
                    left, right, val = struct.unpack('>HHh', d[q:q + 6])
                    self.kern[(left, right)] = val
                    q += 6
            p += length

    def glyph_id(self, ch):
        return self.cmap.get(ord(ch), 0)

    def advance_units(self, gid):
        d = self.raw
        o, _ = self.dir['hmtx']
        if gid < self.nmetrics:
            return struct.unpack('>H', d[o + gid * 4:o + gid * 4 + 2])[0]
        return struct.unpack('>H', d[o + (self.nmetrics - 1) * 4:
                                      o + (self.nmetrics - 1) * 4 + 2])[0]

    def _glyph_span(self, gid):
        d = self.raw
        o, _ = self.dir['loca']
        if self.loc_long:
            a = struct.unpack('>I', d[o + gid * 4:o + gid * 4 + 4])[0]
            b = struct.unpack('>I', d[o + (gid + 1) * 4:o + (gid + 1) * 4 + 4])[0]
        else:
            a = struct.unpack('>H', d[o + gid * 2:o + gid * 2 + 2])[0] * 2
            b = struct.unpack('>H', d[o + (gid + 1) * 2:o + (gid + 1) * 2 + 2])[0] * 2
        go, _ = self.dir['glyf']
        return go + a, go + b

    def outline(self, gid):
        """(contours, xmin, ymin, xmax, ymax); contour points are
        (x, y, on_curve) in font units, y up."""
        if gid in self._glyphs:
            return self._glyphs[gid]
        d = self.raw
        a, b = self._glyph_span(gid)
        if b <= a:
            res = ([], 0, 0, 0, 0)
            self._glyphs[gid] = res
            return res
        ncont, xmn, ymn, xmx, ymx = struct.unpack('>hhhhh', d[a:a + 10])
        if ncont < 0:
            res = self._composite(a, xmn, ymn, xmx, ymx)
            self._glyphs[gid] = res
            return res
        p = a + 10
        ends = [struct.unpack('>H', d[p + 2 * i:p + 2 * i + 2])[0]
                for i in range(ncont)]
        p += 2 * ncont
        npts = ends[-1] + 1 if ends else 0
        ilen = struct.unpack('>H', d[p:p + 2])[0]
        p += 2 + ilen
        flags = []
        while len(flags) < npts:
            f = d[p]
            p += 1
            flags.append(f)
            if f & 0x08:
                rep = d[p]
                p += 1
                flags.extend([f] * rep)
        xs = []
        x = 0
        for f in flags:
            if f & 0x02:
                dx = d[p]
                p += 1
                if not (f & 0x10):
                    dx = -dx
            elif f & 0x10:
                dx = 0
            else:
                dx = struct.unpack('>h', d[p:p + 2])[0]
                p += 2
            x += dx
            xs.append(x)
        ys = []
        y = 0
        for f in flags:
            if f & 0x04:
                dy = d[p]
                p += 1
                if not (f & 0x20):
                    dy = -dy
            elif f & 0x20:
                dy = 0
            else:
                dy = struct.unpack('>h', d[p:p + 2])[0]
                p += 2
            y += dy
            ys.append(y)
        contours = []
        start = 0
        for end in ends:
            contours.append([(xs[i], ys[i], bool(flags[i] & 0x01))
                             for i in range(start, end + 1)])
            start = end + 1
        res = (contours, xmn, ymn, xmx, ymx)
        self._glyphs[gid] = res
        return res

    def _composite(self, a, xmn, ymn, xmx, ymx):
        d = self.raw
        p = a + 10
        contours = []
        while True:
            flags, cgid = struct.unpack('>HH', d[p:p + 4])
            p += 4
            if flags & 0x0001:
                a1, a2 = struct.unpack('>hh', d[p:p + 4])
                p += 4
            else:
                a1, a2 = struct.unpack('>bb', d[p:p + 2])
                p += 2
            dx, dy = (a1, a2) if (flags & 0x0002) else (0, 0)
            sx = sy = 1.0
            m01 = m10 = 0.0
            if flags & 0x0008:
                sx = sy = struct.unpack('>h', d[p:p + 2])[0] / 16384.0
                p += 2
            elif flags & 0x0040:
                sx = struct.unpack('>h', d[p:p + 2])[0] / 16384.0
                sy = struct.unpack('>h', d[p + 2:p + 4])[0] / 16384.0
                p += 4
            elif flags & 0x0080:
                sx = struct.unpack('>h', d[p:p + 2])[0] / 16384.0
                m01 = struct.unpack('>h', d[p + 2:p + 4])[0] / 16384.0
                m10 = struct.unpack('>h', d[p + 4:p + 6])[0] / 16384.0
                sy = struct.unpack('>h', d[p + 6:p + 8])[0] / 16384.0
                p += 8
            sub, _, _, _, _ = self.outline(cgid)
            for pts in sub:
                contours.append([(x * sx + y * m01 + dx,
                                  x * m10 + y * sy + dy, on)
                                 for (x, y, on) in pts])
            if not (flags & 0x0020):
                break
        return (contours, xmn, ymn, xmx, ymx)

    def segments(self, gid):
        """Glyph outline flattened to straight segments (font units, y up)."""
        if gid in self._lines:
            return self._lines[gid]
        contours, _, _, _, _ = self.outline(gid)
        segs = []
        for pts in contours:
            if not pts:
                continue
            n = len(pts)
            first_on = None
            for i, pt in enumerate(pts):
                if pt[2]:
                    first_on = i
                    break
            if first_on is None:
                ordered = []
                for i in range(n):
                    x1, y1, _ = pts[i]
                    x2, y2, _ = pts[(i + 1) % n]
                    ordered.append(((x1 + x2) / 2, (y1 + y2) / 2, True))
                    ordered.append(pts[(i + 1) % n])
                pts = ordered
                n = len(pts)
                first_on = 0
            seq = pts[first_on:] + pts[:first_on]
            cur = (seq[0][0], seq[0][1])
            i = 1
            while i < len(seq):
                p1 = seq[i]
                if p1[2]:
                    segs.append((cur, (p1[0], p1[1])))
                    cur = (p1[0], p1[1])
                    i += 1
                else:
                    if i + 1 < len(seq):
                        p2 = seq[i + 1]
                        if p2[2]:
                            end = (p2[0], p2[1])
                            nxt = 2
                        else:
                            end = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
                            nxt = 1
                    else:
                        end = (seq[0][0], seq[0][1])
                        nxt = 1
                    steps = 8
                    px, py = cur
                    for k in range(1, steps + 1):
                        t = k / steps
                        mt = 1 - t
                        qx = (mt * mt * cur[0] + 2 * mt * t * p1[0]
                              + t * t * end[0])
                        qy = (mt * mt * cur[1] + 2 * mt * t * p1[1]
                              + t * t * end[1])
                        segs.append(((px, py), (qx, qy)))
                        px, py = qx, qy
                    cur = end
                    i += nxt
            if cur != (seq[0][0], seq[0][1]):
                segs.append((cur, (seq[0][0], seq[0][1])))
        self._lines[gid] = segs
        return segs

    def raster(self, gid, size):
        """Coverage bitmap of one glyph at `size` px em.
        Returns (cov, w, h, xoff, yoff, adv_px); cov bytes hold 0..16."""
        contours, xmn, ymn, xmx, ymx = self.outline(gid)
        scale = size / self.units
        adv = self.advance_units(gid) * scale
        if not contours or xmx <= xmn or ymx <= ymn:
            return (b'', 0, 0, 0, 0, adv)
        segs = self.segments(gid)
        ss = 4
        fx0 = xmn * scale * ss
        fy0 = -ymx * scale * ss
        fw = max(1, int(math.ceil((xmx - xmn) * scale * ss)))
        fh = max(1, int(math.ceil((ymx - ymn) * scale * ss)))
        edges = []
        for (ax, ay), (bx, by) in segs:
            x0 = ax * scale * ss - fx0
            y0 = -ay * scale * ss - fy0
            x1 = bx * scale * ss - fx0
            y1 = -by * scale * ss - fy0
            if y0 == y1:
                continue
            edges.append((x0, y0, x1, y1))
        sub = bytearray(fw * fh)
        for row in range(fh):
            cy = row + 0.5
            xs = []
            for (x0, y0, x1, y1) in edges:
                if (y0 <= cy < y1) or (y1 <= cy < y0):
                    t = (cy - y0) / (y1 - y0)
                    xs.append((x0 + t * (x1 - x0), 1 if y1 > y0 else -1))
            if not xs:
                continue
            xs.sort()
            wind = 0
            prev = None
            for x, d in xs:
                if prev is not None and wind != 0:
                    a = max(0, int(math.ceil(prev)))
                    b = min(fw, int(math.floor(x)))
                    for xx in range(a, b):
                        sub[row * fw + xx] = 1
                wind += d
                prev = x
        w = max(1, int(math.ceil(fw / ss)))
        h = max(1, int(math.ceil(fh / ss)))
        cov = bytearray(w * h)
        for yy in range(h):
            for xx in range(w):
                s = 0
                for dy in range(ss):
                    sy = yy * ss + dy
                    if sy >= fh:
                        break
                    base = sy * fw + xx * ss
                    for dx in range(ss):
                        if xx * ss + dx < fw:
                            s += sub[base + dx]
                cov[yy * w + xx] = s
        xoff = int(math.floor(xmn * scale))
        yoff = int(math.floor(-ymx * scale))
        return (bytes(cov), w, h, xoff, yoff, adv)

    def string_width(self, s, size):
        scale = size / self.units
        w = 0.0
        prev = None
        for ch in s:
            gid = self.glyph_id(ch)
            w += self.advance_units(gid) * scale
            if prev is not None:
                w += self.kern.get((prev, gid), 0) * scale
            prev = gid
        return w

    def cap_height(self, size):
        return self.cap * size / self.units


# --- text API. (x, y) is the top of the cap-height line; size is the em
# size in pixels. Strings are drawn exactly as stored (upper case, as in
# the newspaper data). ----------------------------------------------------
_HERE = os.path.dirname(os.path.abspath(__file__))
REGULAR = SerifFace(os.path.join(_HERE, 'fonts', 'LiberationSerif-Regular.ttf'))
BOLDFACE = SerifFace(os.path.join(_HERE, 'fonts', 'LiberationSerif-Bold.ttf'))

_glyph_bitmaps = {}


def _bitmap(face, gid, size):
    key = (id(face), gid, size)
    r = _glyph_bitmaps.get(key)
    if r is None:
        r = face.raster(gid, size)
        _glyph_bitmaps[key] = r
    return r


def _paint(x, y, cov, w, h, c):
    for yy in range(h):
        py = y + yy
        if py < 0 or py >= H:
            continue
        base = yy * w
        for xx in range(w):
            a = cov[base + xx]
            if not a:
                continue
            px = x + xx
            if px < 0 or px >= W:
                continue
            o = (py * W + px) * 3
            if a >= 16:
                canvas[o] = c[0]
                canvas[o + 1] = c[1]
                canvas[o + 2] = c[2]
            else:
                canvas[o] = (a * c[0] + (16 - a) * canvas[o]) // 16
                canvas[o + 1] = (a * c[1] + (16 - a) * canvas[o + 1]) // 16
                canvas[o + 2] = (a * c[2] + (16 - a) * canvas[o + 2]) // 16


def draw_text(x, y, s, size, c=INK, bold=False):
    """Draw string; y is the top of the cap-height line. Returns x end."""
    face = BOLDFACE if bold else REGULAR
    base = y + face.cap_height(size)
    pen = float(x)
    prev = None
    for ch in str(s):
        gid = face.glyph_id(ch)
        cov, w, h, xoff, yoff, adv = _bitmap(face, gid, size)
        if prev is not None:
            pen += face.kern.get((prev, gid), 0) * size / face.units
        if w and h:
            _paint(int(round(pen)) + xoff, int(round(base)) + yoff,
                   cov, w, h, c)
        pen += adv
        prev = gid
    return int(round(pen))


def text_width(s, size, bold=False):
    face = BOLDFACE if bold else REGULAR
    return face.string_width(str(s), size)


def draw_center(cx, y, s, size, c=INK, bold=False):
    return draw_text(cx - text_width(s, size, bold) / 2, y, s, size, c, bold)


def wrap_text(s, size, maxw, bold=False):
    words = str(s).split(' ')
    lines, cur = [], ''
    for wd in words:
        trial = wd if not cur else cur + ' ' + wd
        if text_width(trial, size, bold) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def draw_para(x, y, s, size, maxw, c=INK, bold=False, maxlines=None,
              leading=None):
    lines = wrap_text(s, size, maxw, bold)
    if maxlines is not None:
        lines = lines[:maxlines]
    lh = leading if leading is not None else size + 2
    for ln in lines:
        draw_text(x, y, ln, size, c, bold)
        y += lh
    return y


def label_chip(x, y, s, c):
    w = int(text_width(s, 10, True)) + 12
    fill_rect(x, y, w, 13, c)
    draw_text(x + 6, y + 2, s, 10, (255, 255, 255), True)
    return w


# --- small chart helpers used inside scenes ------------------------------
def bars(x, y, w, h, vals, cols, labels=None, lsize=8):
    """Vertical bars; vals are 0..1 fractions. Labels under each bar."""
    n = len(vals)
    bw = w // n
    for i, v in enumerate(vals):
        bh = int(v * (h - (12 if labels else 2)))
        bx = x + i * bw + 2
        fill_rect(bx, y + h - bh - (12 if labels else 2), bw - 4, bh,
                  cols[i % len(cols)])
        if labels:
            draw_center(bx + (bw - 4) // 2, y + h - 11, labels[i], lsize,
                        INK, False)


def line_chart(x, y, w, h, vals, c=RED, dotc=GOLD):
    """Polyline through vals (0..1), with dots at each point."""
    n = len(vals)
    pts = []
    for i, v in enumerate(vals):
        px = x + 4 + i * (w - 8) // max(1, n - 1)
        py = y + h - 4 - int(v * (h - 8))
        pts.append((px, py))
    for i in range(len(pts) - 1):
        draw_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c)
    for px, py in pts:
        fill_disc(px, py, 2, dotc)


def gauge(x, y, w, h, frac, c=RED, bg=(220, 218, 210)):
    fill_rect(x, y, w, h, bg)
    fill_rect(x, y, int(w * frac), h, c)


# --- scenes. Each fills its box (x, y, w, h) with a rich picture. --------
def _sky_sea(x, y, w, h, sky=SKY):
    fill_rect(x, y, w, h, sky)
    fill_rect(x, y + h * 3 // 4, w, h // 4, (150, 190, 210))
    for k in range(3):
        h_rule(x + 3, y + h * 3 // 4 + 3 + k * 4, w - 6, (240, 244, 248), 1)


def _puff(x, y, n=3):
    for i in range(n):
        fill_disc(x + i * 9, y - i * 4, 5, (150, 148, 142))


def scene_tariffs(x, y, w, h):
    fill_rect(x, y, w, h, (245, 244, 238))
    draw_text(x + 6, y + 4, 'TARIFF RATE PROPOSED', 9, SOFT, True)
    bars(x + 6, y + 16, w - 12, h - 16,
         [0.57, 0.71, 1.0, 0.43, 0.43, 0.43],
         [BLUE, RED, RED, GOLD, GOLD, GOLD],
         ['CN 20', 'IN 25', 'VN 35', 'EU 15', 'JP 15', 'KR 15'], 8)


def scene_missile(x, y, w, h):
    fill_rect(x, y, w, h, (40, 46, 66))
    for i in range(14):
        set_px(x + (i * 41) % w, y + (i * 29) % (h // 2), (255, 255, 255))
    # skyline
    for i, bh in enumerate((0.5, 0.35, 0.62, 0.42, 0.55)):
        bw = w // 5
        fill_rect(x + i * bw + 2, y + h - int(bh * h * 0.55) - 8,
                  bw - 4, int(bh * h * 0.55), (74, 80, 98))
    draw_line(x + 8, y + h - 10, x + w - 34, y + 16, (200, 200, 198))
    draw_line(x + 10, y + h - 8, x + w - 32, y + 18, (200, 200, 198))
    fill_tri(x + w - 10, y + 8, x + w - 34, y + 16, x + w - 28, y + 34, INK)
    fill_disc(x + w - 12, y + 10, 7, ORANGE)
    fill_disc(x + w - 12, y + 10, 4, GOLD)
    fill_disc(x + w // 2, y + h - 14, 9, ORANGE)
    fill_disc(x + w // 2, y + h - 14, 5, RED)
    _puff(x + w // 2 - 14, y + h - 26, 3)


def scene_fire(x, y, w, h):
    fill_rect(x, y, w, h, (250, 235, 215))
    # tunnel mouth
    fill_rect(x + w // 6, y + h // 3, w * 2 // 3, h * 2 // 3, (90, 88, 84))
    fill_rect(x + w // 6 + 4, y + h // 3 + 4, w * 2 // 3 - 8, h // 3,
              (40, 38, 36))
    fill_tri(x + w // 2, y + 4, x + w // 4, y + h - 6, x + w * 3 // 4,
             y + h - 6, ORANGE)
    fill_tri(x + w // 2, y + h // 4, x + w // 3, y + h - 6,
             x + w * 2 // 3, y + h - 6, RED)
    fill_tri(x + w // 2, y + h // 2, x + w // 5 * 2, y + h - 6,
             x + w // 5 * 3, y + h - 6, GOLD)
    _puff(x + w // 2 - 12, y + 6, 3)
    # vehicles
    for i in range(3):
        fill_rect(x + 6 + i * (w // 3), y + h - 10, w // 4, 6, INK)


def scene_gaza(x, y, w, h):
    fill_rect(x, y, w, h, (238, 232, 220))
    for i, bh in enumerate((0.55, 0.4, 0.7, 0.45)):
        bw = w // 4
        fill_rect(x + i * bw + 2, y + h - int(bh * h * 0.7) - 6,
                  bw - 4, int(bh * h * 0.7), (120, 112, 96))
        fill_tri(x + i * bw + 2, y + h - int(bh * h * 0.7) - 16,
                 x + i * bw + 2, y + h - int(bh * h * 0.7) - 6,
                 x + i * bw + bw - 2, y + h - int(bh * h * 0.7) - 6,
                 (120, 112, 96))
    fill_disc(x + w * 3 // 4, y + h // 4, 7, ORANGE)
    fill_disc(x + w * 3 // 4, y + h // 4, 4, GOLD)
    _puff(x + w // 4, y + h // 3, 2)


def scene_ebola(x, y, w, h):
    fill_rect(x, y, w, h, (240, 228, 228))
    bars(x + 6, y + 6, w - 12, h - 10, [1.0, 0.49], [RED, (150, 60, 64)],
         ['CASES', 'DEAD'], 8)
    fill_disc(x + w - 16, y + 10, 5, RED)


def scene_refinery(x, y, w, h):
    fill_rect(x, y, w, h, SKY)
    _puff(x + w // 3, y + h // 4, 3)
    fill_rect(x + w // 6, y + h // 3, w // 8, h * 2 // 3, (110, 108, 102))
    fill_rect(x + w // 3, y + h // 4, w // 10, h * 3 // 4, (90, 88, 84))
    fill_rect(x + w // 2, y + h // 2, w // 4, h // 2, (130, 126, 118))
    fill_disc(x + w * 3 // 4, y + h // 3, 5, ORANGE)
    fill_tri(x + w * 3 // 4, y + h // 3 - 8, x + w * 3 // 4 - 7,
             y + h // 3 + 4, x + w * 3 // 4 + 7, y + h // 3 + 4, RED)
    fill_rect(x, y + h - 6, w, 6, (90, 88, 84))


def scene_balloons(x, y, w, h):
    fill_rect(x, y, w, h, SKY)
    for i, cc in enumerate((RED, BLUE, GOLD)):
        cx = x + w // 4 + i * w // 4
        fill_disc(cx, y + h // 3, w // 8, cc)
        draw_line(cx - 3, y + h // 3 + w // 8, cx - 5, y + h * 3 // 4, INK)
        draw_line(cx + 3, y + h // 3 + w // 8, cx + 5, y + h * 3 // 4, INK)
    for i in range(6):
        fill_disc(x + 6 + i * (w // 6), y + h - 8, 2, (255, 255, 255))


def scene_migration(x, y, w, h):
    fill_rect(x, y, w, h, (245, 244, 238))
    bars(x + 6, y + 6, w - 12, h - 10, [1.0, 0.22, 0.08],
         [RED, ORANGE, GREEN], ['944K', '204K', '77K'], 8)


def scene_bitcoin(x, y, w, h):
    fill_rect(x, y, w, h, (245, 240, 225))
    line_chart(x + 6, y + 6, w - 12, h - 10,
               [0.15, 0.1, 0.35, 0.3, 0.6, 0.85, 0.95], RED, GOLD)
    fill_disc(x + w // 2, y + h // 2, 10, GOLD)
    draw_ring(x + w // 2, y + h // 2, 10, (150, 110, 20))
    draw_text(x + w // 2 - 4, y + h // 2 - 5, 'B', 10, (120, 85, 10), True)


def scene_atom(x, y, w, h):
    fill_rect(x, y, w, h, (20, 24, 40))
    cx, cy = x + w // 2, y + h // 2
    fill_disc(cx, cy, 4, GOLD)
    for k in range(3):
        a0 = k * math.pi / 3
        prev = None
        for a in range(0, 361, 12):
            t = a * math.pi / 180
            px = cx + int(20 * math.cos(t) * math.cos(a0)
                          - 10 * math.sin(t) * math.sin(a0))
            py = cy + int(20 * math.cos(t) * math.sin(a0)
                          + 10 * math.sin(t) * math.cos(a0))
            if prev is not None:
                draw_line(prev[0], prev[1], px, py, (220, 220, 210))
            prev = (px, py)


def scene_selloff(x, y, w, h):
    fill_rect(x, y, w, h, (245, 244, 238))
    bars(x + 6, y + 6, w - 12, h - 10,
         [0.9, 0.7, 0.5, 0.35, 0.2, 0.12],
         [GREEN, GREEN, RED, RED, RED, RED],
         ['MON', 'TUE', 'WED', 'THU', 'FRI', ''], 8)


def scene_sub(x, y, w, h):
    fill_rect(x, y, w, h, (190, 215, 225))
    cx, cy = x + w // 2, y + h // 2
    rx, ry = w // 3, h // 6
    for yy in range(cy - ry, cy + ry + 1):
        dx = int(rx * (1 - ((yy - cy) / ry) ** 2) ** 0.5)
        fill_rect(cx - dx, yy, dx * 2 + 1, 1, INK)
    fill_rect(cx - 6, cy - ry - 8, 14, 10, INK)
    v_rule(cx + 6, cy - ry - 14, 7, INK, 2)
    for k in range(3):
        fill_disc(x + 4 + k * 6, y + h - 6, 2, (255, 255, 255))
    draw_text(x + 6, y + 4, 'GBP 8BN DEAL', 9, INK, True)


def scene_court(x, y, w, h):
    fill_rect(x, y, w, h, (238, 236, 228))
    fill_tri(x + w // 2, y + 4, x + 4, y + h // 3, x + w - 4, y + h // 3, INK)
    for i in range(3):
        fill_rect(x + 6 + i * (w // 3), y + h // 3 + 3, 5, h // 2, INK)
    fill_rect(x + 3, y + h - 10, w - 6, 6, INK)
    draw_text(x + 6, y + h - 22, 'RENT FREEZE', 9, INK, True)


def scene_ship(x, y, w, h):
    _sky_sea(x, y, w, h)
    fill_rect(x + w // 6, y + h // 2, w * 2 // 3, h // 5, (120, 40, 30))
    for i, cc in enumerate((RED, BLUE, GOLD, GREEN)):
        fill_rect(x + w // 6 + 3 + i * (w // 6), y + h // 4, w // 7, h // 4, cc)
    _puff(x + w // 2, y + h // 4, 2)


SCENES = {
    'tariffs': scene_tariffs, 'missile': scene_missile,
    'fire': scene_fire, 'gaza': scene_gaza, 'ebola': scene_ebola,
    'refinery': scene_refinery, 'balloons': scene_balloons,
    'migration': scene_migration, 'bitcoin': scene_bitcoin,
    'atom': scene_atom, 'selloff': scene_selloff, 'sub': scene_sub,
    'court': scene_court, 'ship': scene_ship,
}


# --- the day's stories. Only 26 Nov 2026, verified against the sources
# named. SURE: REPORTED / CLAIM / CONFIRMED / OFFICIAL. -------------------
HEROES = [
    dict(n=1, region='N. AMERICA', scene='tariffs',
         head='TRUMP HITS 14 PARTNERS WITH NEW TARIFFS',
         body=('WASHINGTON PROPOSES LEVIES UP TO 20% ON CHINA, 25% ON '
               'INDIA WITHOUT A DEAL AND 35% ON VIETNAM, UNDER SECTION '
               '301. A HEARING IS SET FOR 25 JAN 2027.'),
         why=('THE LEVIES COVER THE BIGGEST EXPORTERS AT ONCE. '
              'RETALIATION DECIDES IF A TRADE WAR OPENS IN JANUARY.'),
         src='REUTERS', sure='OFFICIAL'),
    dict(n=2, region='RUSSIA-UKRAINE', scene='missile',
         head='MISSILES HIT KYIV AS GRAIN SHIPS BURN',
         body=('RUSSIA STRUCK THE CAPITAL WITH BALLISTIC MISSILES '
               'OVERNIGHT, WOUNDING SEVEN, AND HIT TWO GRAIN SHIPS NEAR '
               'ODESA, UKRAINE SAID.'),
         why=('CAPITAL AND GRAIN CORRIDOR HIT THE SAME NIGHT. FOOD '
              'EXPORTS AND THE CITY ARE BOTH TARGETS NOW.'),
         src='REUTERS', sure='REPORTED'),
    dict(n=3, region='AFRICA', scene='fire',
         head='31 KILLED IN CAIRO TUNNEL FIRE',
         body=('A FUEL TANKER CAUGHT FIRE ABOVE TUNNEL 10 IN WARRAQ, '
               'GIZA, KILLING 31 AND INJURING 21. 27 VEHICLES BURNED; '
               'THE DRIVER WAS ARRESTED.'),
         why=('EGYPT\'S DEADLIEST ROAD FIRE IN YEARS, ON THE CITY\'S RING '
              'ROAD AT NIGHT, WHEN RESCUE IS SLOWEST.'),
         src='REUTERS / CNN', sure='REPORTED'),
]

MEDIUM = [
    dict(n=4, region='MIDDLE EAST', scene='gaza',
         head='NINE KILLED IN GAZA OVERNIGHT',
         body=('NINE KILLED, INCLUDING HAMAS DEPUTY MINISTER KHALED ABU '
               'NADA AND HIS WIFE. SIX IN GAZA CITY, ONE IN BUREIJ.'),
         src='REUTERS', sure='REPORTED'),
    dict(n=5, region='SUB-SAHARAN', scene='ebola',
         head='EBOLA PASSES 12,000 IN CONGO',
         body=('CASES HIT 12,021 WITH 5,904 DEAD, THE FASTEST OUTBREAK '
               'ON RECORD. NO APPROVED VACCINE OR DRUG.'),
         src='REUTERS', sure='REPORTED'),
    dict(n=6, region='E. ASIA', scene='refinery',
         head='BANGKOK REFINERY BLAST HURTS SEVEN',
         body=('BLAST AT THE BANGCHAK REFINERY HURT AT LEAST SEVEN, '
               'FOUR CRITICALLY. ALL UNITS HALTED; 120,000 BBL/DAY.'),
         src='BBC', sure='REPORTED'),
    dict(n=7, region='N. AMERICA', scene='balloons',
         head="MACY'S 100TH PARADE PUT OFF BY STORM",
         body=('THE 100TH PARADE MOVES TO SATURDAY 08:30 ET, ITS FIRST '
               'WEATHER POSTPONEMENT EVER. 100 BALLOONS WAIT.'),
         src='CNN', sure='CONFIRMED'),
    dict(n=8, region='EUROPE', scene='migration',
         head='UK MIGRATION LOWEST SINCE 1997',
         body=('NET MIGRATION FELL TO 77,000 IN THE YEAR TO JUNE 2026: '
               '738,000 IN, 661,000 OUT.'),
         src='ONS / REUTERS', sure='OFFICIAL'),
    dict(n=9, region='OCEANIA/WORLD', scene='bitcoin',
         head='BITCOIN RECLAIMS $60,000',
         body=('BITCOIN CLOSED AT $60,458 AND HELD NEAR $60,500 AFTER A '
               'PLUNGE TO $57,300 ON HOT US INFLATION.'),
         src='MORNINGSTAR', sure='REPORTED'),
    dict(n=10, region='E. ASIA', scene='atom',
         head='KIM VOWS MORE NUCLEAR WEAPONS',
         body=('KIM JONG UN, INSPECTING NUCLEAR SITES, CALLED BUILDING '
               'MORE WEAPONS AN URGENT TASK, STATE MEDIA SAID.'),
         src='NPR', sure='OFFICIAL'),
    dict(n=11, region='RUSSIA-UKRAINE', scene='refinery',
         head='DRONE FIRE HITS RUSSIAN REFINERY',
         body=('FIRE BROKE OUT AT THE SLAVYANSK ECO REFINERY IN '
               'KRASNODAR AFTER A DRONE ATTACK, THE OPERATOR SAID.'),
         src='REUTERS', sure='REPORTED'),
    dict(n=12, region='RUSSIA-UKRAINE', scene='ship',
         head='UKRAINE HITS TWO SAMARA REFINERIES',
         body=('KYIV SAID ITS DRONES HIT TWO OIL REFINERIES IN RUSSIA\'S '
               'SAMARA REGION.'),
         src='IQMIA', sure='REPORTED'),
    dict(n=13, region='N. AMERICA', scene='selloff',
         head='AI SELL-OFF: NASDAQ NEARS BEAR MARKET',
         body=('WEDNESDAY\'S ROUT LEFT THE NASDAQ CLOSE TO BEAR-MARKET '
               'TERRITORY. WALL STREET WAS SHUT FOR THANKSGIVING.'),
         src='GLOBAL INTEL', sure='REPORTED'),
    dict(n=14, region='EUROPE', scene='sub',
         head='UK SIGNS GBP 8BN SUBMARINE DEAL',
         body=('LONDON SIGNED AN GBP 8BN DEAL TO KEEP ITS SUBMARINE '
               'FLEET WARFIGHTING READY, THE DEFENCE MINISTRY SAID.'),
         src='BBC', sure='OFFICIAL'),
    dict(n=15, region='N. AMERICA', scene='court',
         head='COURT UPHOLDS MAMDANI RENT FREEZE',
         body=('A NEW YORK COURT UPHELD MAYOR MAMDANI\'S RENT FREEZE, '
               'REJECTING THE LANDLORDS\' CHALLENGE.'),
         src='REUTERS', sure='CONFIRMED'),
]

COMPACT = [
    (16, 'HOUTHIS STRIKE JIZAN PORT, SAUDI ARABIA', 'IN', 'REPORTED'),
    (17, 'HOUTHIS CLAIM RAS TANURA REFINERY HIT', 'IQ', 'CLAIM'),
    (18, 'IRAN: TWO SHIPS HIT MINES IN HORMUZ', 'IQ', 'REPORTED'),
    (19, 'US TELLS CITIZENS TO LEAVE IRAN', 'AP', 'OFFICIAL'),
    (20, "RSF DRONES KILL 19 IN SUDAN'S BLUE NILE", 'BO', 'REPORTED'),
    (21, 'LIBYA THREATENS REVENGE FOR DRONE HITS', 'BO', 'REPORTED'),
    (22, 'BANGLADESH WAGE PROTESTS FLARE', 'RE', 'REPORTED'),
    (23, 'INDIA ASKS NETFLIX TO DROP PAKISTANI SHOW', 'RE', 'REPORTED'),
    (24, 'CONGRESS SUES META IN INDIA', 'RE', 'REPORTED'),
    (25, 'PAKISTANI ASTRONAUT REACHES TIANGONG', 'GI', 'REPORTED'),
    (26, 'NORSE ATLANTIC HALTS ALL FLIGHTS', 'BBC', 'CONFIRMED'),
    (27, 'BARDELLA FACES NEW ANTISEMITISM CLAIMS', 'RE', 'REPORTED'),
    (28, 'BRAZIL INFLATION EASES BELOW FORECAST', 'RE', 'OFFICIAL'),
    (29, 'GRUPO FICTOR IN FRAUD PROBE', 'RE', 'REPORTED'),
    (30, 'FCC CLEARS SPACEX STARMIND NETWORK', 'MB', 'OFFICIAL'),
    (31, 'NZ ALPINE FAULT STUDY WARNS OF QUAKE', 'ER', 'REPORTED'),
    (32, 'AUSTRALIA JOBLESS RATE RISES', 'ER', 'REPORTED'),
    (33, 'NZ DOLLAR NEARS 20-YEAR LOW', 'EIN', 'REPORTED'),
    (34, 'DE COS CHOSEN AS NEXT ECB PRESIDENT', 'DS', 'REPORTED'),
    (35, 'LUXON 65 OF 130, ONE SHORT OF MAJORITY', 'BBC', 'OFFICIAL'),
    (36, 'JAZAN REFINERY HIT, ONE WORKER KILLED', 'DS', 'REPORTED'),
    (37, 'NATO AWACS TO WATCH POLISH AIRSPACE', 'DS', 'OFFICIAL'),
    (38, 'GUINEA-BISSAU POLLS DELAYED TO 2028', 'DS', 'REPORTED'),
    (39, 'KUWAIT: TWO KILLED BY DRONE SHRAPNEL', 'DS', 'REPORTED'),
    (40, 'GOLD $3,565 - OIL BRENT $96.5, WTI $84.9', 'MT', 'REPORTED'),
    (41, 'STORM CUTS POWER TO NEARLY 1M HOMES', 'BBC', 'REPORTED'),
    (42, 'UCL: LILLE 2-1 BAYERN - LIVERPOOL 3-0 - BARCA 4-1', 'SR', 'REPORTED'),
    (43, 'ARGENTINA BANS CENTRAL BANK MONEY PRINTING', 'AJ', 'OFFICIAL'),
    (44, 'EU BUDGET SUMMIT ENDS EARLY, NO DEAL', 'DW', 'REPORTED'),
]

CHIPS = [('EUROPE', 8), ('MIDDLE EAST', 7), ('N. AMERICA', 6),
         ('OCEANIA/WORLD', 6), ('RUSSIA-UKRAINE', 4), ('E. ASIA', 3),
         ('S. ASIA', 3), ('S. AMERICA', 3), ('AFRICA', 2),
         ('SUB-SAHARAN', 2)]

NUMBERS = [
    ('14', 'TRADE PARTNERS', 'HIT BY NEW TARIFFS'),
    ('31', 'KILLED IN EGYPT', 'TUNNEL FIRE'),
    ('12,021', 'EBOLA CASES', '5,904 DEAD IN CONGO'),
    ('77,000', 'UK NET MIGRATION', 'LOWEST SINCE 1997'),
    ('$60,458', 'BITCOIN RECLAIMS', '$60,000'),
    ('100', 'YEARS: MACY PARADE', 'FIRST POSTPONEMENT'),
]

PINS = {
    1: (-77, 39), 2: (30, 50), 3: (31, 30), 4: (34, 31), 5: (30, 1),
    6: (100, 14), 7: (-74, 41), 8: (-1, 52), 9: (-2, 53), 10: (126, 39),
    11: (38, 45), 12: (50, 53), 13: (-73, 40), 14: (-1, 49), 15: (-77, 42),
    16: (42, 17), 17: (50, 26), 18: (56, 26), 19: (51, 35), 20: (34, 11),
    21: (13, 33), 22: (90, 24), 23: (77, 29), 24: (79, 27), 25: (116, 40),
    26: (11, 60), 27: (1, 47), 28: (-48, -16), 29: (-47, -24),
    30: (-81, 28), 31: (172, -42), 32: (149, -35), 33: (175, -41),
    34: (4, 52), 35: (172, -40), 36: (44, 16), 37: (20, 54),
    38: (-16, 12), 39: (48, 29), 40: (5, 54), 41: (-80, 36),
    42: (2, 52), 43: (-58, -34), 44: (7, 49),
}

CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 70),
     (-75, 62), (-60, 55), (-55, 47), (-70, 42), (-75, 35), (-80, 26),
     (-90, 21), (-97, 16), (-105, 20), (-117, 33), (-125, 40), (-125, 49),
     (-140, 60), (-165, 60)],
    [(-80, 10), (-77, 4), (-80, -5), (-81, -6), (-70, -18), (-70, -30),
     (-65, -41), (-70, -52), (-66, -55), (-68, -50), (-62, -40), (-57, -30),
     (-48, -28), (-40, -20), (-35, -8), (-44, -3), (-50, 0), (-60, 8), (-70, 11)],
    [(-10, 36), (-9, 43), (-2, 48), (-4, 50), (0, 51), (5, 53), (8, 57),
     (10, 59), (18, 56), (21, 55), (24, 58), (28, 60), (30, 62), (32, 70),
     (40, 68), (44, 68), (40, 60), (35, 55), (30, 50), (28, 45), (23, 40),
     (19, 42), (12, 44), (8, 44), (3, 42), (0, 39), (-2, 37), (-6, 36)],
    [(-6, 35), (10, 37), (20, 32), (30, 31), (32, 31), (35, 28), (37, 22),
     (40, 15), (43, 12), (48, 11), (51, 10), (44, 0), (40, -10), (36, -18),
     (32, -26), (28, -33), (20, -35), (17, -29), (14, -17), (12, -6), (9, 4),
     (4, 6), (-8, 5), (-13, 8), (-17, 15), (-16, 20), (-14, 28), (-10, 31)],
    [(30, 62), (40, 68), (50, 69), (60, 69), (70, 72), (80, 73), (100, 77),
     (110, 76), (130, 72), (150, 70), (160, 66), (170, 66), (178, 65),
     (170, 60), (162, 56), (158, 52), (142, 50), (140, 45), (135, 43),
     (130, 38), (127, 35), (122, 38), (120, 32), (115, 23), (109, 18),
     (105, 10), (100, 8), (98, 12), (92, 16), (88, 22), (80, 15), (77, 8),
     (75, 12), (72, 20), (66, 25), (62, 25), (57, 26), (54, 26), (52, 28),
     (50, 30), (48, 30), (44, 29), (40, 31), (36, 36), (33, 36), (30, 36),
     (27, 37), (26, 40), (23, 40), (26, 45), (28, 45), (30, 46)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (124, -33), (129, -32),
     (132, -32), (135, -35), (137, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -22), (146, -19), (142, -15), (142, -11),
     (137, -12), (135, -15), (132, -12), (130, -13), (126, -14), (122, -17),
     (118, -20)],
    [(167, -45), (170, -43), (173, -41), (175, -38), (177, -38), (178, -37),
     (174, -42), (170, -46), (167, -46)],
]


def draw_why(x, y, why, w):
    """WHY IT MATTERS block: red bold label, then regular text, 2 lines."""
    label = 'WHY IT MATTERS: '
    lines = wrap_text(label + why, 10, w)
    lines = lines[:3]
    if not lines:
        return y
    first = lines[0]
    draw_text(x, y, 'WHY IT MATTERS:', 10, RED, True)
    rest = first[len(label):]
    if rest:
        draw_text(x + text_width(label, 10, True), y, rest, 10, INK)
    if len(lines) > 1:
        draw_text(x, y + 11, lines[1], 10, INK)
    if len(lines) > 2:
        draw_text(x, y + 22, lines[2], 10, INK)
    return y + 33


def build():
    MX = 24
    PW = W - 2 * MX
    fill_rect(0, 0, W, 5, INK)
    draw_center(W // 2, 8, 'THE WORLD', 46, INK, True)
    draw_center(W // 2, 50, 'THURSDAY 26 NOVEMBER 2026', 12, INK, True)
    draw_center(W // 2, 64,
                "THE DAY'S WORLD NEWS IN ONE PAGE  -  44 STORIES  -  "
                "10 REGIONS", 10, SOFT)
    h_rule(MX, 78, PW, INK, 1)

    # statistics strip on top
    draw_text(MX, 84, 'THE DAY IN NUMBERS', 11, RED, True)
    draw_text(MX + PW - text_width('ALL FIGURES VERIFIED 26 NOV 2026', 9),
              86, 'ALL FIGURES VERIFIED 26 NOV 2026', 9, SOFT)
    bw = (PW - 5 * 6) // 6
    for i, (big, l1, l2) in enumerate(NUMBERS):
        bx = MX + i * (bw + 6)
        outline(bx, 97, bw, 38, RULE, 1)
        draw_center(bx + bw // 2, 99, big, 22, RED, True)
        draw_center(bx + bw // 2, 121, l1, 9, INK, True)
        draw_center(bx + bw // 2, 129, l2, 8, SOFT)

    # region chips
    cx = MX
    cy = 140
    for name, cnt in CHIPS:
        label = '%s %d' % (name, cnt)
        w = int(text_width(label, 10, True)) + 12
        fill_rect(cx, cy, w, 15, INK)
        draw_text(cx + 6, cy + 3, label, 10, (255, 255, 255), True)
        cx += w + 5
    draw_text(cx + 4, cy + 3, 'ALL DATED 26 NOV 2026', 10, RED, True)

    # three lead stories
    hy = 160
    hh = 184
    hw = (PW - 2 * 8) // 3
    for i, st in enumerate(HEROES):
        hx = MX + i * (hw + 8)
        outline(hx, hy, hw, hh, INK, 1)
        SCENES[st['scene']](hx + 1, hy + 1, hw - 2, 52)
        label_chip(hx + 8, hy + 56, st['region'], RED)
        draw_text(hx + 8 + int(text_width(st['region'], 10, True)) + 20,
                  hy + 57, str(st['n']), 10, RED, True)
        draw_text(hx + hw - 8 - text_width('SOURCE: ' + st['src'] + ' - '
                                           + st['sure'], 8),
                  hy + 58, 'SOURCE: ' + st['src'] + ' - ' + st['sure'],
                  8, BLUE)
        yy = hy + 72
        for ln in wrap_text(st['head'], 17, hw - 16, True)[:2]:
            draw_text(hx + 8, yy, ln, 17, INK, True)
            yy += 18
        yy += 2
        for ln in wrap_text(st['body'], 11, hw - 16)[:3]:
            draw_text(hx + 8, yy, ln, 11, SOFT)
            yy += 12
        draw_why(hx + 8, yy + 2, st['why'], hw - 16)

    # medium grid: 12 stories, 3 columns x 4 rows
    gy = 352
    draw_text(MX, gy, 'THE WORLD IN BRIEF', 11, RED, True)
    h_rule(MX, gy + 12, PW, INK, 1)
    cw = (PW - 2 * 8) // 3
    ch = 84
    for idx, st in enumerate(MEDIUM):
        r, ccol = divmod(idx, 3)
        x = MX + ccol * (cw + 8)
        y = gy + 17 + r * (ch + 2)
        outline(x, y, cw, ch, RULE, 1)
        SCENES[st['scene']](x + 5, y + 5, 76, ch - 10)
        tx = x + 87
        tw = cw - 95
        label_chip(tx, y + 5, st['region'], INK)
        draw_text(tx + int(text_width(st['region'], 10, True)) + 20,
                  y + 6, str(st['n']), 10, RED, True)
        draw_text(x + cw - 8 - text_width(st['src'] + ' - ' + st['sure'], 8),
                  y + 6, st['src'] + ' - ' + st['sure'], 8, BLUE)
        yy = y + 20
        for ln in wrap_text(st['head'], 11.5, tw, True)[:2]:
            draw_text(tx, yy, ln, 11.5, INK, True)
            yy += 13.5
        for ln in wrap_text(st['body'], 9, tw)[:3]:
            draw_text(tx, yy, ln, 9, SOFT)
            yy += 11

    # compact list: 29 stories, 3 columns
    ay = gy + 17 + 4 * (ch + 2) + 6
    draw_text(MX, ay, 'ALSO TODAY', 11, RED, True)
    h_rule(MX, ay + 12, PW, INK, 1)
    cols = [COMPACT[i * 10:(i + 1) * 10] for i in range(3)]
    for ci, col in enumerate(cols):
        x = MX + ci * (cw + 8)
        yy = ay + 17
        for n, head, src, sure in col:
            mark = 'CLAIM' if sure == 'CLAIM' else src
            draw_text(x, yy, '%d. %s' % (n, head), 9, INK)
            draw_text(x + cw - text_width(mark, 9, True), yy, mark, 9,
                      RED if sure == 'CLAIM' else BLUE, True)
            yy += 9

    # map
    my = ay + 17 + 90 + 6
    draw_text(MX, my,
              'WHERE IT HAPPENED  -  PINNED BY STORY NUMBER', 11, RED, True)
    h_rule(MX, my + 12, PW, INK, 1)
    map_y = my + 17
    map_h = 58
    fill_rect(MX, map_y, PW, map_h, SKY)
    for cont in CONTINENTS:
        pts = []
        for lon, lat in cont:
            px_ = MX + int((lon + 180) / 360 * PW)
            py_ = map_y + int((75 - lat) / 130 * map_h)
            pts.append((px_, py_))
        fill_poly(pts, LAND)
    outline(MX, map_y, PW, map_h, INK, 1)
    for n, (lon, lat) in sorted(PINS.items()):
        px_ = MX + int((lon + 180) / 360 * PW)
        py_ = map_y + int((75 - lat) / 130 * map_h)
        fill_disc(px_, py_, 6, RED)
        draw_ring(px_, py_, 6, (255, 255, 255))
        s = str(n)
        draw_text(px_ - text_width(s, 8, True) / 2, py_ - 4, s, 8,
                  (255, 255, 255), True)

    # UTC strip
    uy = map_y + map_h + 6
    draw_text(MX, uy, 'THE DAY IN UTC', 11, RED, True)
    draw_text(MX, uy + 13,
              'OVERNIGHT: GAZA STRIKES KILL NINE - CHAMPIONS LEAGUE: '
              'LILLE 2-1 BAYERN  -  05:03 UK MIGRATION LOWEST SINCE 1997  -  '
              '08:37 INDIA ASKS NETFLIX TO DROP SHOW', 9, INK)
    draw_text(MX, uy + 24,
              '13:06 BRAZIL INFLATION EASES  -  14:45 BANGKOK REFINERY '
              'BLAST  -  EVENING: TRUMP UNVEILS TARIFFS', 9, INK)

    # footer: date check + how sure + sources
    fy = uy + 38
    h_rule(MX, fy, PW, INK, 2)
    draw_text(MX, fy + 5,
              'DATE CHECK: EVERY STORY ABOVE HAPPENED OR WAS FIRST '
              'REPORTED ON 26 NOV 2026.', 9, INK)
    draw_text(MX, fy + 14,
              'LEFT OUT (OTHER DAYS): FEDEX MIAMI OVERRUN 25 NOV - IOWA '
              'BLAST 25 NOV - SOLOMON PACT SIGNED 25 NOV - CHEN JINING '
              'PROBE 25 NOV', 9, SOFT)
    draw_text(MX, fy + 23,
              'HUANG RETURNS TO NVIDIA 23 NOV - COP31 COLLAPSE 22-23 NOV '
              '- JAVA FACTORY FIRE 22 NOV - SEOUL MINISTER RESIGNS 22 NOV',
              9, SOFT)
    draw_text(MX, fy + 32,
              'HOW SURE: REPORTED = NAMED OUTLET, UNCONFIRMED - CLAIM = '
              'ONE SIDE, UNVERIFIED - CONFIRMED = RECORDS OR COURT - '
              'OFFICIAL = GOVERNMENT', 9, INK)
    draw_text(MX, fy + 41,
              'SOURCES: REUTERS (RE) - BBC - AP - NPR - CNN - ONS - DAILY '
              'SUMMARY (DS) - IQMIA (IQ) - INSHORTS (IN) - GLOBAL INTEL '
              '(GI) - BOTA (BO)', 9, SOFT)
    draw_text(MX, fy + 50,
              'EVENING REPORT (ER) - EIN - MORNING BRIEFING (MB) - '
              'SPORTRADAR (SR) - AL JAZEERA (AJ) - DW - MITRADE (MT)',
              9, SOFT)
    draw_center(W // 2, fy + 59,
                'DRAWN BY HAND IN CODE. NO PHOTOS. THE WORLD, 26 NOV 2026.',
                9, SOFT)
    return fy + 66


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += canvas[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack('>I', len(data)) + tag + data
        out += struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
        return out

    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', comp) + chunk(b'IEND', b''))


def main():
    end_y = build()
    data = png_bytes()
    out = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'entry.png'), 'wb') as f:
        f.write(data)
    import sys
    print('layout ends at y=%d of %d; entry.png %d bytes'
          % (end_y, H, len(data)), file=sys.stderr)


if __name__ == '__main__':
    main()
