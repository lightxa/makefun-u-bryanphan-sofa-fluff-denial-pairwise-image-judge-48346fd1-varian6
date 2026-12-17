#!/usr/bin/env python3
"""Sofa Fluff Denial, variant 6: a golden retriever brooding in a neat
nest of exploded cushion fluff like a hen on eggs, one feather balanced
on its nose, side-eyeing the viewer. Pure stdlib, deterministic."""
import math
import os
import struct
import zlib

S = 2            # supersample factor
W = H = 1024 * S


def C(hexstr):
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0)); x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(col) * n

    def rect(self, x, y, w, h, col):
        for yy in range(int(y), int(y + h)):
            self._span(yy, x, x + w - 1, col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        if rot == 0.0:
            for yy in range(int(cy - ry), int(cy + ry) + 1):
                t = (yy - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self._span(yy, cx - dx, cx + dx, col)
        else:
            ca, sa = math.cos(rot), math.sin(rot)
            ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
            exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
            for yy in range(int(cy - exty), int(cy + exty) + 1):
                # solve quadratic for x extent on this row
                dy = yy - cy
                # point (dx,dy); u=dx*ca+dy*sa, v=-dx*sa+dy*ca; (u/rx)^2+(v/ry)^2<=1
                A = (ca / rx) ** 2 + (sa / ry) ** 2
                B = 2 * dy * (ca * sa / rx ** 2 - sa * ca / ry ** 2)
                Cc = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1
                disc = B * B - 4 * A * Cc
                if disc < 0:
                    continue
                sq = math.sqrt(disc)
                self._span(yy, cx + (-B - sq) / (2 * A), cx + (-B + sq) / (2 * A), col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def poly(self, pts, col):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, xs[i], xs[i + 1], col)

    def rrect(self, x, y, w, h, r, col):
        self.rect(x * S, (y + r) * S, w * S, (h - 2 * r) * S, col)
        self.rect((x + r) * S, y * S, (w - 2 * r) * S, h * S, col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, col)

    def line(self, x1, y1, x2, y2, width, col):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist / max(2.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / max(2.0, width * 0.35)))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a), width / 2, col)


def outlined(cv, draw, grow=7):
    """draw(col, grow) draws shape expanded by grow; dark outline first."""
    draw(C('#4A2E1B'), grow)
    draw(None, 0)


# palette
INK = C('#4A2E1B')
GOLD = C('#E9A83C'); GOLD_D = C('#C97F22'); GOLD_L = C('#F6C667')
CREAM = C('#FFF3DC'); FLUFF = C('#FFFFFF'); FLUFF_S = C('#E8DFD2')
TEAL = C('#2E7D7B'); TEAL_D = C('#1F5C5A'); TEAL_L = C('#3E9B97')


def puff(cv, cx, cy, r, col=FLUFF):
    cv.circle(cx, cy, r, FLUFF_S)
    cv.circle(cx - r * 0.12, cy - r * 0.18, r * 0.88, col)


def feather(cv, cx, cy, length, angle):
    """A white feather: rotated slim ellipse + spine + barbs."""
    cv.ellipse(cx, cy, length / 2, length * 0.16, FLUFF_S, rot=angle)
    cv.ellipse(cx, cy - 3, length / 2 - 4, length * 0.13, FLUFF, rot=angle)
    dx, dy = math.cos(angle), math.sin(angle)
    cv.line(cx - dx * length * 0.55, cy - dy * length * 0.55,
            cx + dx * length * 0.5, cy + dy * length * 0.5, 5, C('#C9B99B'))


def scene(cv):
    # ---- background: warm wall gradient + floor
    top, bot = C('#FBEED3'), C('#F3D9A8')
    for i in range(64):
        t = i / 63
        col = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
        cv.rect(0, int(800 * S * i / 64), W, int(800 * S / 64) + 2, col)
    cv.rect(0, 800 * S, W, 224 * S, C('#B97E4B'))
    cv.rect(0, 800 * S, W, 10 * S, C('#9C6536'))
    for fx in range(0, 1024, 170):
        cv.line(fx, 812, fx - 40, 1024, 5, C('#A66E3E'))
    # sun disc halo behind dog for editorial pop
    cv.circle(512, 430, 360, C('#FBE3B0'))

    # ---- sofa behind: back, arms, two cushions (right one torn open)
    cv.rrect(92, 330, 840, 430, 70, TEAL_D)          # outline-ish back
    cv.rrect(104, 342, 816, 406, 62, TEAL)
    cv.rrect(128, 368, 368, 300, 46, TEAL_L)          # left back cushion
    cv.rrect(528, 368, 368, 300, 46, TEAL_L)          # right back cushion
    cv.rrect(128, 368, 368, 60, 30, C('#55AEA9'))     # cushion sheen
    cv.rrect(528, 368, 368, 60, 30, C('#55AEA9'))
    # torn hole in right cushion: jagged dark gash with fluff bursting out
    hole = [(725, 455), (780, 420), (820, 465), (872, 440), (890, 510),
            (838, 535), (858, 595), (790, 590), (760, 630), (730, 562),
            (688, 575), (705, 508)]
    cv.poly(hole, C('#123B3A'))
    inner = [(x * 0.25 + 790 * 0.75, y * 0.25 + 525 * 0.75) for x, y in hole]
    cv.poly(inner, C('#0B2A29'))
    for cx, cy, r in [(745, 465, 42), (812, 448, 46), (862, 498, 40),
                      (772, 580, 44), (840, 575, 38), (722, 540, 34)]:
        puff(cv, cx, cy, r)
    # sofa arms + seat front
    cv.rrect(64, 560, 150, 260, 60, TEAL_D)
    cv.rrect(810, 560, 150, 260, 60, TEAL_D)
    cv.rrect(78, 574, 122, 232, 52, TEAL)
    cv.rrect(824, 574, 122, 232, 52, TEAL)
    cv.rrect(180, 690, 664, 110, 40, TEAL_D)
    cv.rrect(192, 700, 640, 88, 34, TEAL)

    # ---- fluff nest (the dog broods in it like a hen)
    cv.ellipse(512, 868, 400, 118, C('#8A5A30'))      # nest shadow on floor
    cv.ellipse(512, 845, 395, 125, FLUFF_S)
    cv.ellipse(512, 828, 380, 118, FLUFF)
    nest_puffs = [(150, 830, 62), (225, 872, 72), (320, 900, 78), (440, 918, 82),
                  (575, 918, 82), (695, 900, 78), (795, 872, 72), (872, 828, 60),
                  (180, 778, 52), (845, 775, 52), (255, 800, 58), (770, 798, 58)]
    for cx, cy, r in nest_puffs:
        puff(cv, cx, cy, r)
    # a few "eggs" of fluff tucked at the nest rim
    for cx, cy in [(300, 852), (725, 850), (512, 905)]:
        cv.ellipse(cx, cy, 42, 34, FLUFF_S)
        cv.ellipse(cx - 5, cy - 7, 36, 28, FLUFF)

    # ---- dog body sitting upright in the nest
    # tail curling out right side, wagging innocent
    cv.arc(700, 800, 95, 62, -0.4, 2.4, 52, GOLD_D)
    cv.arc(700, 800, 95, 62, -0.4, 2.4, 38, GOLD)
    puff(cv, 792, 748, 34)
    # haunches
    cv.ellipse(368, 760, 105, 118, INK)
    cv.ellipse(656, 760, 105, 118, INK)
    cv.ellipse(368, 754, 96, 110, GOLD_D)
    cv.ellipse(656, 754, 96, 110, GOLD_D)
    # torso
    cv.poly([(392, 520), (632, 520), (672, 830), (352, 830)], INK)
    cv.ellipse(512, 660, 168, 205, INK)
    cv.ellipse(512, 652, 158, 196, GOLD)
    cv.ellipse(512, 700, 104, 150, GOLD_L)           # chest
    cv.ellipse(512, 716, 78, 122, CREAM)
    # front legs straight down into fluff, paws on nest rim
    for lx in (448, 576):
        cv.rrect(lx - 34, 660, 68, 205, 32, INK)
        cv.rrect(lx - 26, 660, 52, 198, 26, GOLD)
        cv.ellipse(lx, 868, 46, 30, INK)
        cv.ellipse(lx, 862, 40, 25, GOLD_L)
        cv.line(lx - 14, 850, lx - 14, 872, 6, GOLD_D)
        cv.line(lx + 14, 850, lx + 14, 872, 6, GOLD_D)

    # ---- head: chin up, proud, side-eye
    # ears first (long floppy, darker)
    cv.ellipse(352, 400, 66, 150, INK, rot=0.18)
    cv.ellipse(672, 400, 66, 150, INK, rot=-0.18)
    cv.ellipse(356, 398, 56, 140, GOLD_D, rot=0.18)
    cv.ellipse(668, 398, 56, 140, GOLD_D, rot=-0.18)
    cv.ellipse(360, 430, 34, 100, C('#B96F18'), rot=0.18)
    cv.ellipse(664, 430, 34, 100, C('#B96F18'), rot=-0.18)
    # skull
    cv.ellipse(512, 368, 172, 158, INK)
    cv.ellipse(512, 360, 162, 150, GOLD)
    cv.ellipse(512, 300, 120, 82, GOLD_L)            # forehead light
    # cheeks / muzzle
    cv.ellipse(512, 452, 108, 82, INK)
    cv.ellipse(512, 446, 100, 75, CREAM)
    cv.ellipse(512, 420, 62, 44, C('#FFF9EC'))
    # nose
    cv.ellipse(512, 408, 40, 29, C('#2B1B12'))
    cv.ellipse(498, 398, 14, 8, C('#7A5A44'))
    # mouth: tiny innocent flat line, one corner up (smug)
    cv.line(512, 437, 512, 462, 7, INK)
    cv.arc(486, 458, 27, 18, 0.15 * math.pi, 0.85 * math.pi, 7, INK)
    cv.arc(540, 456, 27, 18, 0.1 * math.pi, 0.8 * math.pi, 7, INK)
    # eyes: big, pupils slid hard to the left (side-eye at viewer)
    for ex in (432, 592):
        cv.ellipse(ex, 348, 40, 46, INK)
        cv.ellipse(ex, 346, 35, 41, C('#FFFFFF'))
        cv.circle(ex - 17, 350, 19, C('#2B1B12'))     # pupil far left
        cv.circle(ex - 23, 341, 6, C('#FFFFFF'))
        cv.arc(ex, 322, 40, 30, 1.15 * math.pi, 1.85 * math.pi, 10, INK)  # lid
    # raised innocent brows
    cv.arc(432, 282, 44, 26, 1.2 * math.pi, 1.8 * math.pi, 11, GOLD_D)
    cv.arc(592, 282, 44, 26, 1.2 * math.pi, 1.8 * math.pi, 11, GOLD_D)
    # blush of pride
    cv.ellipse(392, 430, 30, 17, C('#F2A65A'))
    cv.ellipse(632, 430, 30, 17, C('#F2A65A'))
    # one puff of fluff stuck on top of head like a tiny hat
    puff(cv, 512, 205, 46)
    puff(cv, 468, 222, 32)
    puff(cv, 556, 222, 32)

    # ---- THE feather balanced on the nose
    feather(cv, 528, 380, 138, -0.62)

    # ---- floating feathers + stray puffs (explosion aftermath)
    feather(cv, 205, 250, 120, 0.7)
    feather(cv, 835, 215, 130, -0.9)
    feather(cv, 150, 520, 95, 1.9)
    feather(cv, 888, 470, 100, 2.6)
    for cx, cy, r in [(255, 140, 30), (760, 120, 34), (905, 640, 36),
                      (118, 660, 34), (330, 95, 24), (690, 80, 22)]:
        puff(cv, cx, cy, r)
    # front nest puffs overlap paws slightly (dog sunk into nest)
    for cx, cy, r in [(390, 905, 56), (640, 905, 56), (512, 932, 62)]:
        puff(cv, cx, cy, r)


def downsample(cv):
    """Box-downsample the supersampled canvas to 1024x1024 RGB rows."""
    rows = []
    w = cv.w
    for y in range(1024):
        row = bytearray(1024 * 3)
        base0 = (2 * y) * w * 3
        base1 = (2 * y + 1) * w * 3
        px = cv.px
        for x in range(1024):
            i0 = base0 + 6 * x
            i1 = base1 + 6 * x
            o = 3 * x
            row[o] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            row[o + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            row[o + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    raw = b''.join(b'\x00' + r for r in rows)

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    cv = Canvas(W, H)
    scene(cv)
    rows = downsample(cv)
    out = '/output/entry.png'
    try:
        os.makedirs('/output', exist_ok=True)
        size = write_png(out, rows)
    except OSError:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'entry.png')
        size = write_png(out, rows)
    print(out, size)


if __name__ == '__main__':
    main()
