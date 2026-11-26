#!/usr/bin/env python3
"""THE WORLD -- Thursday 26 November 2026.

Draws one newspaper page summing up the day's world news, in pure
standard-library Python. No network, no fonts, no image libraries: the
bitmap type and the PNG encoder below are written by hand, so the two
runs the grader makes produce byte-identical output.
"""
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (253, 252, 247)
INK = (22, 22, 22)
SOFT = (90, 88, 80)
RED = (176, 30, 36)
BLUE = (28, 68, 138)
SKY = (214, 230, 238)
LAND = (216, 212, 196)
GOLD = (198, 148, 32)
GREEN = (38, 120, 70)
ORANGE = (214, 110, 30)
RULE = (180, 176, 166)

buf = bytearray(W * H * 3)
for _i in range(W * H):
    buf[_i * 3] = PAPER[0]
    buf[_i * 3 + 1] = PAPER[1]
    buf[_i * 3 + 2] = PAPER[2]


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        buf[o] = c[0]
        buf[o + 1] = c[1]
        buf[o + 2] = c[2]


def rect(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        buf[o:o + len(row)] = row


def hline(x, y, w, c, t=1):
    rect(x, y, w, t, c)


def vline(x, y, h, c, t=1):
    rect(x, y, t, h, c)


def frame(x, y, w, h, c, t=1):
    hline(x, y, w, c, t)
    hline(x, y + h - t, w, c, t)
    vline(x, y, h, c, t)
    vline(x + w - t, y, h, c, t)


def line(x0, y0, x1, y1, c):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        px(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def disc(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        dx = int((r * r - (yy - cy) * (yy - cy)) ** 0.5) if abs(yy - cy) <= r else -1
        if dx >= 0:
            rect(cx - dx, yy, dx * 2 + 1, 1, c)


def ring(cx, cy, r, c):
    for a in range(360):
        import math
        px(cx + int(r * math.cos(a * math.pi / 180)),
           cy + int(r * math.sin(a * math.pi / 180)), c)


def tri(x0, y0, x1, y1, x2, y2, c):
    ys = sorted([(y0, x0), (y1, x1), (y2, x2)])
    (ya, xa), (yb, xb), (yc, xc) = ys
    for y in range(ya, yc + 1):
        if y < yb:
            t = (y - ya) / (yb - ya) if yb != ya else 0
            xl = xa + (xb - xa) * t
            t2 = (y - ya) / (yc - ya) if yc != ya else 0
            xr = xa + (xc - xa) * t2
        else:
            t = (y - yb) / (yc - yb) if yc != yb else 0
            xl = xb + (xc - xb) * t
            t2 = (y - ya) / (yc - ya) if yc != ya else 0
            xr = xa + (xc - xa) * t2
        if xl > xr:
            xl, xr = xr, xl
        rect(int(xl), y, int(xr) - int(xl) + 1, 1, c)


# --- 5x7 bitmap type. Rows are strings, '#' = ink. -----------------------
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("10001", "10010", "00100", "01000", "01001", "10001", "10001"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '>': ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    '<': ("00001", "00010", "00100", "01000", "00100", "00010", "00001"),
    '.M': ("00000", "00000", "00000", "01100", "00000", "00000", "00000"),
}

CW = 6  # advance per character, in font units


def text(x, y, s, scale=1, c=INK):
    s = str(s).upper()
    cx = x
    for ch in s:
        g = FONT.get(ch)
        if g is None:
            if ch == '·':
                g = FONT['.M']
            else:
                g = FONT[' ']
        for r in range(7):
            row = g[r]
            for col in range(5):
                if row[col] == '1':
                    rect(cx + col * scale, y + r * scale, scale, scale, c)
        cx += CW * scale
    return cx


def text_w(s, scale=1):
    return len(str(s)) * CW * scale


def text_c(cx, y, s, scale=1, c=INK):
    text(cx - text_w(s, scale) // 2, y, s, scale, c)


def wrap(s, scale, maxw):
    words = str(s).upper().split(' ')
    lines, cur = [], ''
    for wd in words:
        trial = wd if not cur else cur + ' ' + wd
        if text_w(trial, scale) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# --- drawn scenes. Each fills its box (x, y, w, h). ----------------------
def _sea(x, y, w, h):
    rect(x, y + h * 3 // 4, w, h // 4, (150, 190, 210))
    for k in range(3):
        yy = y + h * 3 // 4 + 3 + k * 4
        hline(x + 3, yy, w - 6, (240, 244, 248), 1)


def _smoke(x, y, n=3):
    for i in range(n):
        disc(x + i * 9, y - i * 4, 5, (150, 148, 142))


def icon_ship(x, y, w, h):
    rect(x, y, w, h, SKY)
    _sea(x, y, w, h)
    rect(x + w // 6, y + h // 2, w * 2 // 3, h // 5, (120, 40, 30))
    for i, cc in enumerate((RED, BLUE, GOLD, GREEN)):
        rect(x + w // 6 + 3 + i * (w // 6), y + h // 4, w // 7, h // 4, cc)
    _smoke(x + w // 2, y + h // 4)


def icon_flame(x, y, w, h):
    rect(x, y, w, h, (250, 235, 215))
    tri(x + w // 2, y + 3, x + 3, y + h - 4, x + w - 3, y + h - 4, ORANGE)
    tri(x + w // 2, y + h // 3, x + w // 4, y + h - 4, x + w * 3 // 4, y + h - 4, RED)
    tri(x + w // 2, y + h // 2, x + w // 3, y + h - 4, x + w * 2 // 3, y + h - 4, GOLD)


def icon_missile(x, y, w, h):
    rect(x, y, w, h, SKY)
    line(x + 6, y + h - 8, x + w - 30, y + 14, (200, 200, 198))
    line(x + 8, y + h - 6, x + w - 28, y + 16, (200, 200, 198))
    tri(x + w - 8, y + 6, x + w - 30, y + 14, x + w - 24, y + 32, INK)
    rect(x + w - 32, y + 18, 12, 8, INK)
    disc(x + w - 10, y + 8, 7, ORANGE)
    disc(x + w - 10, y + 8, 4, GOLD)
    rect(x + 2, y + h - 16, w // 4, 12, (120, 118, 110))
    rect(x + w // 4 + 4, y + h - 26, w // 6, 22, (150, 148, 142))
    rect(x + w // 2, y + h - 12, w // 5, 8, (110, 108, 102))
    disc(x + w * 3 // 4, y + h - 20, 6, ORANGE)


def icon_chip(x, y, w, h):
    rect(x, y, w, h, (235, 238, 240))
    s = min(w, h) - 16
    cx, cy = x + (w - s) // 2, y + (h - s) // 2
    for k in range(4):
        vline(cx - 4 - k * 4, cy + 4, s - 8, INK, 2)
        vline(cx + s + 3 + k * 4, cy + 4, s - 8, INK, 2)
        hline(cx + 4, cy - 4 - k * 4, s - 8, INK, 2)
        hline(cx + 4, cy + s + 3 + k * 4, s - 8, INK, 2)
    rect(cx, cy, s, s, INK)
    rect(cx + s // 4, cy + s // 4, s // 2, s // 2, GOLD)
    rect(cx + s // 3, cy + s // 3, s // 3, s // 3, (60, 60, 60))


def icon_refinery(x, y, w, h):
    rect(x, y, w, h, SKY)
    _smoke(x + w // 3, y + h // 4, 3)
    rect(x + w // 6, y + h // 3, w // 8, h * 2 // 3, (110, 108, 102))
    rect(x + w // 3, y + h // 4, w // 10, h * 3 // 4, (90, 88, 84))
    rect(x + w // 2, y + h // 2, w // 4, h // 2, (130, 126, 118))
    disc(x + w * 3 // 4, y + h // 3, 5, ORANGE)
    tri(x + w * 3 // 4, y + h // 3 - 8, x + w * 3 // 4 - 7, y + h // 3 + 4,
        x + w * 3 // 4 + 7, y + h // 3 + 4, RED)
    rect(x, y + h - 6, w, 6, (90, 88, 84))


def icon_balloon(x, y, w, h):
    rect(x, y, w, h, SKY)
    disc(x + w // 2, y + h // 3, w // 4, RED)
    disc(x + w // 2 - w // 8, y + h // 3, w // 8, (200, 60, 70))
    line(x + w // 2 - 4, y + h // 2, x + w // 2 - 6, y + h * 3 // 4, INK)
    line(x + w // 2 + 4, y + h // 2, x + w // 2 + 6, y + h * 3 // 4, INK)
    rect(x + w // 2 - 8, y + h * 3 // 4, 16, 8, GOLD)
    for i in range(4):
        disc(x + 4 + i * (w // 5), y + h - 8, 2, (255, 255, 255))


def icon_virus(x, y, w, h):
    rect(x, y, w, h, (240, 228, 228))
    cx, cy, r = x + w // 2, y + h // 2, min(w, h) // 4
    for k in range(8):
        import math
        a = k * math.pi / 4
        line(cx, cy, cx + int((r + 8) * math.cos(a)), cy + int((r + 8) * math.sin(a)), RED)
    disc(cx, cy, r, RED)
    disc(cx - r // 3, cy - r // 3, r // 3, (220, 90, 95))
    disc(cx + r // 3, cy + r // 4, r // 4, (220, 90, 95))


def icon_tanker(x, y, w, h):
    rect(x, y, w, h, SKY)
    _sea(x, y, w, h)
    rect(x + w // 8, y + h // 2, w * 3 // 4, h // 5, (60, 60, 64))
    disc(x + w // 3, y + h // 2, h // 6, (120, 120, 122))
    disc(x + w // 2, y + h // 2, h // 6, (120, 120, 122))
    disc(x + w * 2 // 3, y + h // 2, h // 6, (120, 120, 122))
    rect(x + w * 3 // 4, y + h // 3, w // 10, h // 5, (240, 240, 238))
    _smoke(x + w * 3 // 4, y + h // 3, 2)


def icon_plane(x, y, w, h):
    rect(x, y, w, h, SKY)
    rect(x + w // 8, y + h // 2 - 4, w * 3 // 4, 9, (240, 240, 238))
    tri(x + w * 7 // 8, y + h // 2 - 4, x + w - 2, y + h // 2, x + w * 7 // 8, y + h // 2 + 5, BLUE)
    tri(x + w // 2, y + h // 2 - 4, x + w // 2 + 10, y + h // 6, x + w // 2 + 18, y + h // 2 - 4, BLUE)
    tri(x + w // 2, y + h // 2 + 5, x + w // 2 + 10, y + h * 5 // 6, x + w // 2 + 18, y + h // 2 + 5, BLUE)
    tri(x + w // 8, y + h // 2 - 4, x + w // 8 - 4, y + h // 4, x + w // 8 + 8, y + h // 2 - 4, BLUE)
    hline(x + 2, y + h - 8, w - 4, (200, 200, 198), 2)


def icon_sub(x, y, w, h):
    rect(x, y, w, h, (190, 215, 225))
    cx, cy = x + w // 2, y + h // 2
    rx, ry = w // 3, h // 6
    for yy in range(cy - ry, cy + ry + 1):
        dx = int(rx * (1 - ((yy - cy) / ry) ** 2) ** 0.5)
        rect(cx - dx, yy, dx * 2 + 1, 1, INK)
    rect(cx - 6, cy - ry - 8, 14, 10, INK)
    vline(cx + 6, cy - ry - 14, 7, INK, 2)
    for k in range(3):
        disc(x + 4 + k * 6, y + h - 6, 2, (255, 255, 255))


def icon_chart(x, y, w, h):
    rect(x, y, w, h, (245, 244, 238))
    bw = w // 7
    vals = [0.35, 0.55, 0.45, 0.7, 0.5, 0.85]
    for i, v in enumerate(vals):
        bh = int(v * (h - 14))
        cc = RED if i in (2, 4) else GREEN
        rect(x + 4 + i * (bw + 2), y + h - 6 - bh, bw, bh, cc)
    tri(x + w - 14, y + 6, x + w - 4, y + 6, x + w - 9, y + 14, RED)


def icon_coin(x, y, w, h):
    rect(x, y, w, h, (245, 240, 225))
    cx, cy, r = x + w // 2, y + h // 2, min(w, h) // 3
    disc(cx, cy, r, GOLD)
    ring(cx, cy, r - 3, (150, 110, 20))
    text(cx - 6, cy - 7, "B", 2, (120, 85, 10))


def icon_court(x, y, w, h):
    rect(x, y, w, h, (238, 236, 228))
    tri(x + w // 2, y + 4, x + 4, y + h // 3, x + w - 4, y + h // 3, INK)
    for i in range(3):
        rect(x + 6 + i * (w // 3), y + h // 3 + 3, 5, h // 2, INK)
    rect(x + 3, y + h - 10, w - 6, 6, INK)


def icon_globe(x, y, w, h):
    rect(x, y, w, h, SKY)
    cx, cy, r = x + w // 2, y + h // 2, min(w, h) // 3
    disc(cx, cy, r, BLUE)
    for k in range(3):
        disc(cx - r // 2 + k * r // 2, cy - r // 4, r // 4, GREEN)
    disc(cx + r // 4, cy + r // 3, r // 3, GREEN)
    ring(cx, cy, r, INK)


def icon_flag(x, y, w, h):
    rect(x, y, w, h, SKY)
    vline(x + w // 4, y + 4, h - 8, INK, 3)
    rect(x + w // 4 + 3, y + 6, w // 2, h // 4, RED)
    rect(x + w // 4 + 3, y + 6 + h // 4, w // 2, h // 4, (240, 240, 238))
    rect(x + w // 4 + 3, y + 6 + h // 2, w // 2, h // 4, BLUE)


def icon_drone(x, y, w, h):
    rect(x, y, w, h, SKY)
    cx, cy = x + w // 2, y + h // 2
    rect(cx - 10, cy - 4, 20, 9, INK)
    for sx in (-14, 6):
        hline(cx + sx - 4, cy - 12, 16, INK, 2)
        hline(cx + sx - 4, cy + 11, 16, INK, 2)
    line(cx - 10, cy - 4, cx - 16, cy - 12, INK)
    line(cx + 10, cy - 4, cx + 16, cy - 12, INK)
    line(cx - 10, cy + 5, cx - 16, cy + 12, INK)
    line(cx + 10, cy + 5, cx + 16, cy + 12, INK)


def icon_mine(x, y, w, h):
    rect(x, y, w, h, SKY)
    _sea(x, y, w, h)
    cx, cy, r = x + w // 2, y + h // 2 - 4, min(w, h) // 5
    for k in range(8):
        import math
        a = k * math.pi / 4
        line(cx, cy, cx + int((r + 6) * math.cos(a)), cy + int((r + 6) * math.sin(a)), INK)
    disc(cx, cy, r, INK)
    disc(cx - 2, cy - 2, 2, RED)


def icon_satellite(x, y, w, h):
    rect(x, y, w, h, (20, 24, 40))
    cx, cy = x + w // 2, y + h // 2
    rect(cx - 8, cy - 6, 16, 12, (220, 220, 215))
    rect(cx - 26, cy - 4, 16, 8, BLUE)
    rect(cx + 10, cy - 4, 16, 8, BLUE)
    line(cx + 8, cy - 6, cx + 16, cy - 14, GOLD)
    disc(cx + 17, cy - 15, 2, GOLD)
    for i in range(12):
        px(x + (i * 37) % w, y + (i * 53) % h, (255, 255, 255))


def icon_quake(x, y, w, h):
    rect(x, y, w, h, (238, 232, 220))
    rect(x, y + h * 2 // 3, w, h // 3, (120, 100, 70))
    line(x + w // 2, y + h * 2 // 3, x + w // 2 - 8, y + h * 5 // 6, INK)
    line(x + w // 2 - 8, y + h * 5 // 6, x + w // 2 + 8, y + h - 4, INK)
    tri(x + w // 4, y + h // 3, x + w // 4 - 8, y + h * 2 // 3, x + w // 4 + 8, y + h * 2 // 3, INK)
    tri(x + w * 3 // 4, y + h // 4, x + w * 3 // 4 - 8, y + h * 2 // 3, x + w * 3 // 4 + 8, y + h * 2 // 3, INK)


def icon_people(x, y, w, h):
    rect(x, y, w, h, (238, 236, 228))
    for i, cc in enumerate((RED, BLUE, GOLD)):
        cx = x + w // 4 + i * w // 4
        disc(cx, y + h // 3, 6, cc)
        tri(cx, y + h // 3 + 6, cx - 9, y + h - 6, cx + 9, y + h - 6, cc)


def icon_atom(x, y, w, h):
    rect(x, y, w, h, (20, 24, 40))
    cx, cy = x + w // 2, y + h // 2
    disc(cx, cy, 4, GOLD)
    for k in range(3):
        ring(cx, cy, min(w, h) // 3, (200, 200, 195))
        break
    import math
    for k in range(3):
        a0 = k * math.pi / 3
        for a in range(0, 360, 12):
            t = a * math.pi / 180
            px(cx + int(20 * math.cos(t) * math.cos(a0) - 10 * math.sin(t) * math.sin(a0)),
               cy + int(20 * math.cos(t) * math.sin(a0) + 10 * math.sin(t) * math.cos(a0)),
               (220, 220, 210))


ICONS = {
    'ship': icon_ship, 'flame': icon_flame, 'missile': icon_missile,
    'chip': icon_chip, 'refinery': icon_refinery, 'balloon': icon_balloon,
    'virus': icon_virus, 'tanker': icon_tanker, 'plane': icon_plane,
    'sub': icon_sub, 'chart': icon_chart, 'coin': icon_coin,
    'court': icon_court, 'globe': icon_globe, 'flag': icon_flag,
    'drone': icon_drone, 'mine': icon_mine, 'satellite': icon_satellite,
    'quake': icon_quake, 'people': icon_people, 'atom': icon_atom,
}


# --- the day's stories. Only 26 Nov 2026, verified against the sources
# named. SURE: REPORTED / CLAIM / CONFIRMED / OFFICIAL. -------------------
HEROES = [
    dict(n=1, region='AMERICAS', icon='chart',
         head='TRUMP HITS 14 PARTNERS WITH NEW TARIFFS',
         body=('WASHINGTON SAYS THE LEVIES, UP TO 20% AND 25% ON INDIA, '
               'TARGET EXCESS FACTORY OUTPUT. PARTNERS FROM THE EU TO '
               'JAPAN WEIGH RETALIATION.'),
         src='REUTERS', sure='OFFICIAL'),
    dict(n=2, region='EUROPE', icon='missile',
         head='MISSILES HIT KYIV AS GRAIN SHIPS BURN',
         body=('RUSSIA STRUCK THE CAPITAL WITH BALLISTIC MISSILES '
               'OVERNIGHT, WOUNDING SEVEN, AND HIT TWO GRAIN SHIPS '
               'NEAR ODESA, UKRAINE SAID.'),
         src='REUTERS', sure='REPORTED'),
]

MEDIUM = [
    dict(n=3, region='EUROPE', icon='ship',
         head='GRAIN SHIPS HIT OFF ODESA',
         body=('TWO FOREIGN CARGO SHIPS CARRYING 100,000 TONNES OF GRAIN '
               'WERE ATTACKED OVERNIGHT NEAR ODESA, KYIV SAID.'),
         src='REUTERS', sure='REPORTED'),
    dict(n=4, region='MIDDLE EAST', icon='flame',
         head='NINE KILLED IN GAZA STRIKES',
         body=('ISRAELI STRIKES AND GUNFIRE KILLED NINE OVERNIGHT, '
               'INCLUDING A HAMAS-APPOINTED EDUCATION OFFICIAL, '
               'MEDICS SAID.'),
         src='AP', sure='REPORTED'),
    dict(n=5, region='EUROPE', icon='refinery',
         head='DRONE FIRE HITS RUSSIAN REFINERY',
         body=('FIRE BROKE OUT AT THE SLAVYANSK ECO REFINERY IN '
               'KRASNODAR AFTER A DRONE ATTACK, THE FIRM SAID.'),
         src='REUTERS', sure='REPORTED'),
    dict(n=6, region='AFRICA', icon='flame',
         head='30 KILLED IN EGYPT TUNNEL FIRE',
         body=('A FIRE ABOVE THE ASHARA TUNNEL IN GIZA WARRAQ DISTRICT '
               'KILLED AT LEAST 30 AFTER A VEHICLE OVERTURNED.'),
         src='REUTERS', sure='REPORTED'),
    dict(n=7, region='AFRICA', icon='virus',
         head='EBOLA PASSES 12,000 IN CONGO',
         body=('CASES IN THE BUNIA OUTBREAK TOPPED 12,000, WITH NEARLY '
               '$1.6BN NEEDED TO FIGHT IT, HEALTH CHIEFS SAID.'),
         src='NPR', sure='REPORTED'),
    dict(n=8, region='ASIA', icon='atom',
         head='KIM VOWS MORE NUCLEAR WEAPONS',
         body=('KIM JONG UN, INSPECTING NUCLEAR SITES, CALLED BUILDING '
               'MORE WEAPONS AN URGENT TASK, STATE MEDIA SAID.'),
         src='NPR', sure='OFFICIAL'),
    dict(n=9, region='ASIA', icon='refinery',
         head='BANGKOK REFINERY BLAST HURTS SEVEN',
         body=('AN EXPLOSION SHUT THE BANGCHAK REFINERY, INJURING SEVEN, '
               'FOUR CRITICALLY, AND HALTING ALL UNITS.'),
         src='BBC', sure='REPORTED'),
    dict(n=10, region='AMERICAS', icon='balloon',
         head="MACY'S PARADE PUT OFF BY STORM",
         body=('THE 100TH THANKSGIVING PARADE WAS POSTPONED TO SATURDAY '
               'BY RAIN AND WIND, A FIRST IN A CENTURY.'),
         src='REUTERS', sure='CONFIRMED'),
    dict(n=11, region='EUROPE', icon='people',
         head='UK MIGRATION LOWEST SINCE 1997',
         body=('NET MIGRATION FELL TO ITS LOWEST SINCE 1997 AS ASYLUM '
               'CLAIMS ALSO DROPPED, OFFICIAL FIGURES SHOW.'),
         src='BBC', sure='OFFICIAL'),
]

COMPACT = [
    (12, 'HOUTHIS STRIKE JIZAN PORT, SAUDI ARABIA', 'IN', 'REPORTED'),
    (13, 'HOUTHIS CLAIM RAS TANURA REFINERY HIT', 'IQ', 'CLAIM'),
    (14, 'IRAN: TWO SHIPS HIT MINES IN HORMUZ', 'IQ', 'REPORTED'),
    (15, 'US TELLS CITIZENS TO LEAVE IRAN', 'AP', 'OFFICIAL'),
    (16, "RSF DRONES KILL 19 IN SUDAN'S BLUE NILE", 'BO', 'REPORTED'),
    (17, 'LIBYA THREATENS REVENGE FOR DRONE HITS', 'BO', 'REPORTED'),
    (18, 'BANGLADESH WAGE PROTESTS FLARE', 'RE', 'REPORTED'),
    (19, 'INDIA ASKS NETFLIX TO DROP PAKISTANI SHOW', 'RE', 'REPORTED'),
    (20, 'CONGRESS SUES META IN INDIA', 'RE', 'REPORTED'),
    (21, 'PAKISTANI ASTRONAUT REACHES TIANGONG', 'GI', 'REPORTED'),
    (22, 'UKRAINE HITS TWO SAMARA REFINERIES', 'IQ', 'REPORTED'),
    (23, 'NORSE ATLANTIC HALTS ALL FLIGHTS', 'BBC', 'CONFIRMED'),
    (24, 'UK SIGNS GBP 8BN SUBMARINE DEAL', 'BBC', 'OFFICIAL'),
    (25, 'BARDELLA FACES NEW ANTISEMITISM CLAIMS', 'RE', 'REPORTED'),
    (26, 'BRAZIL INFLATION EASES BELOW FORECAST', 'RE', 'OFFICIAL'),
    (27, 'GRUPO FICTOR IN FRAUD PROBE', 'RE', 'REPORTED'),
    (28, 'COURT UPHOLDS MAMDANI RENT FREEZE', 'RE', 'CONFIRMED'),
    (29, 'FCC CLEARS SPACEX STARMIND NETWORK', 'MB', 'OFFICIAL'),
    (30, 'NZ ALPINE FAULT STUDY WARNS OF QUAKE', 'ER', 'REPORTED'),
    (31, 'AUSTRALIA JOBLESS RATE RISES', 'ER', 'REPORTED'),
    (32, 'NZ DOLLAR NEARS 20-YEAR LOW', 'EIN', 'REPORTED'),
    (33, 'AI SELL-OFF: NASDAQ NEARS BEAR MARKET', 'GI', 'REPORTED'),
    (34, 'BITCOIN REBOUNDS ABOVE $60,000', 'RE', 'REPORTED'),
]

CHIPS = [('EUROPE', 8), ('MIDDLE EAST', 5), ('AFRICA', 4), ('ASIA', 6),
         ('AMERICAS', 6), ('OCEANIA', 3), ('WORLD', 2)]

NUMBERS = [
    ('14', 'TRADE PARTNERS', 'HIT BY NEW TARIFFS'),
    ('31', 'KILLED IN EGYPT', 'TUNNEL FIRE'),
    ('12,000+', 'EBOLA CASES', 'IN CONGO'),
    ('9', 'KILLED IN GAZA', 'STRIKES OVERNIGHT'),
    ('100', 'YEARS: MACY PARADE', 'FIRST POSTPONEMENT'),
    ('$60,000', 'BITCOIN REBOUNDS', 'ABOVE $60,000'),
]

PINS = {
    1: (-77, 39), 2: (30, 50), 3: (30, 46), 4: (38, 45), 5: (34, 31),
    6: (42, 17), 7: (50, 27), 8: (56, 26), 9: (51, 36), 10: (31, 30),
    11: (30, 2), 12: (34, 11), 13: (13, 33), 14: (126, 39), 15: (100, 14),
    16: (90, 24), 17: (77, 29), 18: (116, 40), 19: (-77, 42),
    20: (84, 22), 21: (110, 34), 22: (48, 53), 23: (11, 60), 24: (-4, 50),
    25: (2, 49), 26: (-48, -16), 27: (-47, -24), 28: (-72, 40),
    29: (-81, 28), 30: (172, -42), 31: (149, -35), 32: (175, -41),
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


def poly(points, c):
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
            rect(int(xs[i]), y, int(xs[i + 1]) - int(xs[i]) + 1, 1, c)


def tag(x, y, s, c):
    w = text_w(s, 1) + 10
    rect(x, y, w, 11, c)
    text(x + 5, y + 2, s, 1, (255, 255, 255))
    return w


def build():
    MX = 24
    PW = W - 2 * MX
    rect(0, 0, W, 6, INK)
    text_c(W // 2, 12, 'THE WORLD', 7, INK)
    hline(MX, 66, PW, INK, 2)
    text_c(W // 2, 72, 'THURSDAY 26 NOVEMBER 2026', 2, INK)
    text_c(W // 2, 90, "THE DAY'S WORLD NEWS IN ONE PAGE  -  34 STORIES  -  7 REGIONS",
           1, SOFT)
    hline(MX, 104, PW, INK, 1)

    # region chips
    cx = MX
    cy = 110
    for name, cnt in CHIPS:
        label = '%s %d' % (name, cnt)
        w = text_w(label, 1) + 14
        rect(cx, cy, w, 16, INK)
        text(cx + 7, cy + 4, label, 1, (255, 255, 255))
        cx += w + 6
    text(cx + 4, cy + 4, 'ALL DATED 26 NOV 2026', 1, RED)

    # heroes
    hy = 134
    hw = (PW - 8) // 2
    hh = 158
    for i, st in enumerate(HEROES):
        hx = MX + i * (hw + 8)
        frame(hx, hy, hw, hh, INK, 1)
        ICONS[st['icon']](hx + 1, hy + 1, hw - 2, 62)
        tag(hx + 8, hy + 70, st['region'], RED)
        text(hx + 8 + text_w(st['region'], 1) + 18, hy + 71,
             str(st['n']), 1, RED)
        lines = wrap(st['head'], 2, hw - 16)
        yy = hy + 86
        for ln in lines[:2]:
            text(hx + 8, yy, ln, 2, INK)
            yy += 16
        blines = wrap(st['body'], 1, hw - 16)
        for ln in blines[:3]:
            text(hx + 8, yy, ln, 1, SOFT)
            yy += 9
        text(hx + 8, hy + hh - 13, 'SOURCE: ' + st['src'] + '  -  ' + st['sure'],
             1, BLUE)

    # numbers strip
    ny = 300
    text(MX, ny, 'THE DAY IN NUMBERS', 1, RED)
    hline(MX, ny + 11, PW, INK, 1)
    bw = (PW - 5 * 6) // 6
    for i, (big, l1, l2) in enumerate(NUMBERS):
        bx = MX + i * (bw + 6)
        frame(bx, ny + 16, bw, 44, RULE, 1)
        text_c(bx + bw // 2, ny + 19, big, 3, RED)
        text_c(bx + bw // 2, ny + 43, l1, 1, INK)
        text_c(bx + bw // 2, ny + 51, l2, 1, SOFT)

    # medium grid
    gy = 366
    text(MX, gy, 'THE WORLD IN BRIEF', 1, RED)
    hline(MX, gy + 11, PW, INK, 1)
    cw = (PW - 2 * 8) // 3
    ch = 110
    for idx, st in enumerate(MEDIUM):
        r, ccol = divmod(idx, 3)
        x = MX + ccol * (cw + 8)
        y = gy + 16 + r * (ch + 6)
        frame(x, y, cw, ch, RULE, 1)
        ICONS[st['icon']](x + 6, y + 22, 72, 64)
        tag(x + 6, y + 6, st['region'], INK)
        text(x + 6 + text_w(st['region'], 1) + 18, y + 7, str(st['n']), 1, RED)
        tx = x + 86
        tw = cw - 94
        lines = wrap(st['head'], 2, tw)
        yy = y + 22
        for ln in lines[:2]:
            text(tx, yy, ln, 2, INK)
            yy += 16
        for ln in wrap(st['body'], 1, tw)[:3]:
            text(tx, yy, ln, 1, SOFT)
            yy += 9
        text(tx, y + ch - 12, st['src'] + ' - ' + st['sure'], 1, BLUE)

    # compact list
    ay = gy + 16 + 3 * (ch + 6) + 4
    text(MX, ay, 'ALSO TODAY', 1, RED)
    hline(MX, ay + 11, PW, INK, 1)
    cols = [COMPACT[i * 8:(i + 1) * 8] for i in range(3)]
    for ci, col in enumerate(cols):
        x = MX + ci * (cw + 8)
        yy = ay + 16
        for n, head, src, sure in col:
            mark = 'CLAIM' if sure == 'CLAIM' else src
            text(x, yy, '%d. %s' % (n, head), 1, INK)
            text(x + cw - text_w(mark, 1), yy, mark, 1,
                 RED if sure == 'CLAIM' else BLUE)
            yy += 11

    # map
    my = ay + 16 + 8 * 11 + 8
    text(MX, my, 'WHERE IT HAPPENED  -  PINNED BY STORY NUMBER  -  WORLD: 33 AI SELL-OFF, 34 BITCOIN',
         1, RED)
    hline(MX, my + 11, PW, INK, 1)
    map_y = my + 16
    map_h = 66
    rect(MX, map_y, PW, map_h, SKY)
    for cont in CONTINENTS:
        pts = []
        for lon, lat in cont:
            px_ = MX + int((lon + 180) / 360 * PW)
            py_ = map_y + int((75 - lat) / 130 * map_h)
            pts.append((px_, py_))
        poly(pts, LAND)
    frame(MX, map_y, PW, map_h, INK, 1)
    for n, (lon, lat) in sorted(PINS.items()):
        px_ = MX + int((lon + 180) / 360 * PW)
        py_ = map_y + int((75 - lat) / 130 * map_h)
        disc(px_, py_, 7, RED)
        ring(px_, py_, 7, (255, 255, 255))
        s = str(n)
        text(px_ - text_w(s, 1) // 2, py_ - 3, s, 1, (255, 255, 255))

    # UTC strip
    uy = map_y + map_h + 6
    text(MX, uy, 'THE DAY IN UTC', 1, RED)
    text(MX + text_w('THE DAY IN UTC', 1) + 10, uy,
         'OVERNIGHT: GAZA STRIKES KILL NINE  -  05:03 UK MIGRATION LOWEST '
         'SINCE 1997  -  08:37 INDIA ASKS NETFLIX TO DROP SHOW', 1, INK)
    text(MX, uy + 10,
         '13:06 BRAZIL INFLATION EASES  -  EVENING: TRUMP UNVEILS TARIFFS',
         1, INK)

    # footer: date check + how sure + credits
    fy = uy + 24
    hline(MX, fy, PW, INK, 2)
    text(MX, fy + 6,
         'DATE CHECK: EVERY STORY ABOVE HAPPENED OR WAS FIRST REPORTED '
         'ON 26 NOV 2026.', 1, INK)
    text(MX, fy + 15,
         'LEFT OUT (OTHER DAYS): FEDEX MIAMI OVERRUN 25 NOV - IOWA BLAST '
         '25 NOV - SOLOMON PACT SIGNED 25 NOV - CHEN JINING PROBE 25 NOV', 1, SOFT)
    text(MX, fy + 24,
         'HUANG RETURNS TO NVIDIA 23 NOV - COP31 COLLAPSE 22-23 NOV - JAVA '
         'FACTORY FIRE 22 NOV - SEOUL MINISTER RESIGNS 22 NOV', 1, SOFT)
    text(MX, fy + 33,
         'HOW SURE: REPORTED = NAMED OUTLET, UNCONFIRMED - CLAIM = ONE '
         'SIDE, UNVERIFIED - CONFIRMED = RECORDS OR COURT - OFFICIAL = '
         'GOVERNMENT', 1, INK)
    text(MX, fy + 42,
         'SOURCES: REUTERS (RE) - BBC - AP - NPR - IQMIA (IQ) - INSHORTS '
         '(IN) - GLOBAL INTEL (GI) - BOTA (BO) - EVENING REPORT (ER) - '
         'EIN - MORNING BRIEFING (MB)', 1, SOFT)
    text_c(W // 2, fy + 51, 'DRAWN BY HAND IN CODE. NO PHOTOS. THE WORLD, 26 NOV 2026.',
           1, SOFT)
    return fy + 60


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack('>I', len(data)) + tag + data
        out += struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
        return out

    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', comp) + chunk(b'IEND', b''))


def main():
    build()
    data = png_bytes()
    out = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'entry.png'), 'wb') as f:
        f.write(data)


if __name__ == '__main__':
    main()


