#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A flat, bold illustration drawn with nothing but the standard library:
an orange cat sits in perfect, halo-tilted innocence while a trail of
pink frosting pawprints walks straight from a toppled birthday cake
to the one paw it forgot to wash. Rendered at 2x and box-downsampled
to 1024x1024 so every edge stays smooth at thumbnail size.
"""

import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = 1024 * SS
H = 1024 * SS

# Palette: warm room, teal wall, one loud pink for the evidence.
WALL = (127, 199, 188)
WALL_DARK = (104, 178, 168)
FLOOR = (246, 226, 190)
FLOOR_LINE = (232, 203, 158)
CREAM = (255, 248, 235)
INK = (58, 42, 38)
CAT = (244, 150, 62)
CAT_DARK = (214, 112, 38)
CAT_LIGHT = (255, 199, 132)
PINK = (244, 92, 140)
PINK_DARK = (214, 62, 112)
PINK_LIGHT = (255, 168, 196)
CHOC = (110, 66, 46)
GOLD = (252, 205, 84)
RED = (222, 52, 64)
GREEN = (86, 168, 96)
WHITE = (255, 255, 255)
SHADOW = (214, 188, 146)
WALL_SHADOW = (96, 166, 156)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))

    def _span(self, y, x0, x1, rgb):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        row = (y * self.w + x0) * 3
        self.px[row:row + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, rgb):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, int(x * SS), int((x + w) * SS) - 1, rgb)

    def ellipse(self, cx, cy, rx, ry, rgb, rot=0.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        if rot == 0.0:
            for yy in range(int(cy - ry), int(cy + ry) + 1):
                t = (yy - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self._span(yy, int(cx - dx), int(cx + dx), rgb)
            return
        cosr, sinr = math.cos(rot), math.sin(rot)
        reach = math.hypot(rx, ry)
        for yy in range(int(cy - reach), int(cy + reach) + 1):
            lo, hi = None, None
            for xx in range(int(cx - reach), int(cx + reach) + 1):
                dx, dy = xx - cx, yy - cy
                u = (dx * cosr + dy * sinr) / rx
                v = (-dx * sinr + dy * cosr) / ry
                if u * u + v * v <= 1.0:
                    if lo is None:
                        lo = xx
                    hi = xx
            if lo is not None:
                self._span(yy, lo, hi, rgb)

    def circle(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def poly(self, pts, rgb):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), rgb)

    def thick_line(self, pts, width, rgb):
        """A polyline with round joints, stamped from small circles."""
        r = width / 2.0
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
            for s in range(steps + 1):
                t = s / steps
                self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, rgb)

    def arc(self, cx, cy, rx, ry, a0, a1, width, rgb):
        pts = []
        steps = 48
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.thick_line(pts, width, rgb)

    def ring(self, cx, cy, rx, ry, width, rgb, rot=0.0):
        pts = []
        for i in range(73):
            a = 2 * math.pi * i / 72
            x, y = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                        cy + x * math.sin(rot) + y * math.cos(rot)))
        self.thick_line(pts, width, rgb)


def pawprint(cv, cx, cy, size, angle, rgb):
    """One frosting pawprint: a pad and four toes, rotated as a group."""
    cosr, sinr = math.cos(angle), math.sin(angle)

    def place(dx, dy):
        return (cx + dx * cosr - dy * sinr, cy + dx * sinr + dy * cosr)

    px, py = place(0, size * 0.28)
    cv.ellipse(px, py, size * 0.62, size * 0.5, rgb, rot=angle)
    for dx, dy, r in ((-0.72, -0.42, 0.30), (-0.26, -0.72, 0.33),
                      (0.26, -0.72, 0.33), (0.72, -0.42, 0.30)):
        tx, ty = place(dx * size, dy * size)
        cv.ellipse(tx, ty, r * size, r * size * 1.25, rgb, rot=angle)


def draw_room(cv):
    cv.rect(0, 0, 1024, 700, WALL)
    cv.rect(0, 700, 1024, 324, FLOOR)
    cv.rect(0, 688, 1024, 16, CREAM)                    # skirting board
    for i, y in enumerate((770, 845, 925)):             # floorboards
        cv.rect(0, y, 1024, 5, FLOOR_LINE)
    for x in (140, 420, 700, 940):                      # wall panels
        cv.rect(x, 60, 6, 600, WALL_DARK)
    # A framed picture, hanging crooked: somebody has been busy.
    cv.poly([(96, 120), (330, 92), (348, 300), (114, 330)], GOLD)
    cv.poly([(118, 142), (312, 118), (326, 282), (132, 306)], CREAM)
    cv.circle(222, 196, 42, GOLD)                       # painted sun
    cv.poly([(140, 300), (216, 222), (272, 272), (322, 232), (326, 282),
             (132, 306)], GREEN)
    # Bunting left over from the party.
    cv.thick_line([(430, 40), (620, 96), (820, 52), (1010, 96)], 5, INK)
    flags = [(500, 66, PINK), (590, 86, GOLD), (680, 80, RED),
             (770, 66, GREEN), (860, 66, PINK), (945, 84, GOLD)]
    for x, y, rgb in flags:
        cv.poly([(x - 30, y), (x + 30, y), (x, y + 58)], rgb)


def draw_cake_wreck(cv):
    """The crime scene: a birthday cake, face-down, still wearing candles."""
    cv.ellipse(215, 872, 205, 40, SHADOW)
    # Overturned stand, plate upended behind the cake.
    cv.ellipse(120, 790, 96, 26, (198, 214, 220), rot=-0.35)
    cv.thick_line([(150, 812), (196, 852)], 16, (170, 190, 198))
    cv.ellipse(212, 862, 58, 15, (198, 214, 220))
    # Squashed sponge layers, slumped sideways but still cake-tall.
    cv.ellipse(238, 842, 158, 50, CHOC)
    cv.rect(96, 792, 284, 44, (250, 222, 170))
    cv.ellipse(238, 792, 142, 34, (250, 222, 170))
    cv.rect(112, 742, 252, 44, PINK)
    cv.ellipse(238, 742, 126, 32, PINK)
    cv.ellipse(244, 722, 104, 34, PINK_LIGHT)
    # Icing running down the pink layer in fat drips.
    for x, ln in ((150, 22), (206, 34), (268, 20), (322, 28)):
        cv.thick_line([(x, 750), (x, 750 + ln)], 15, PINK_LIGHT)
    # Frosting dripping off the wreck and pooling on the floor.
    for x, y, rx, ry in ((150, 812, 34, 20), (330, 820, 40, 22),
                          (196, 884, 66, 18), (318, 888, 52, 15),
                          (112, 862, 38, 13)):
        cv.ellipse(x, y, rx, ry, PINK)
    cv.ellipse(252, 716, 62, 20, WHITE)
    # Candles knocked flat, one still standing at a drunken angle.
    cv.thick_line([(188, 700), (232, 726)], 15, GOLD)
    cv.thick_line([(296, 692), (328, 730)], 15, GREEN)
    cv.thick_line([(248, 676), (262, 724)], 15, RED)
    cv.ellipse(246, 664, 10, 16, GOLD)                  # its brave flame
    cv.ellipse(246, 668, 5, 9, (255, 240, 180))
    # A slice that broke off and landed frosting-first.
    cv.poly([(372, 868), (452, 838), (458, 894)], (250, 222, 170))
    cv.poly([(372, 868), (452, 838), (455, 862), (386, 886)], PINK)
    # Cherries that rolled away from the scene.
    for x, y in ((392, 902), (428, 864), (96, 916)):
        cv.circle(x, y, 19, RED)
        cv.circle(x - 6, y - 7, 6, (255, 150, 150))
        cv.thick_line([(x, y - 16), (x + 12, y - 34)], 5, CHOC)
    # Sprinkles scattered like confetti at a getaway.
    sprinkles = [(150, 900, GOLD), (286, 912, GREEN), (356, 846, RED),
                 (178, 760, WHITE), (306, 772, GOLD), (232, 828, RED),
                 (120, 828, GREEN), (372, 926, PINK_DARK)]
    for x, y, rgb in sprinkles:
        cv.thick_line([(x - 9, y), (x + 9, y - 6)], 7, rgb)


def draw_cat(cv):
    """The suspect: composed, serene, and one paw short of an alibi."""
    cv.ellipse(716, 902, 238, 44, SHADOW)
    # Tail curled neatly around the front, tip dipped in frosting.
    cv.arc(712, 806, 212, 96, math.radians(18), math.radians(168), 52, CAT)
    cv.arc(712, 806, 212, 96, math.radians(18), math.radians(52), 52,
           CAT_DARK)
    cv.circle(906, 862, 27, PINK)
    # Sitting body: a calm pear.
    cv.ellipse(716, 690, 196, 228, CAT)
    cv.ellipse(716, 742, 118, 158, CAT_LIGHT)           # belly
    # Haunches.
    cv.ellipse(556, 826, 84, 96, CAT)
    cv.ellipse(876, 826, 84, 96, CAT)
    # Stripes on the haunches.
    for x, y in ((528, 786), (516, 830), (904, 786), (916, 830)):
        cv.arc(x, y, 34, 16, math.radians(200), math.radians(340), 13,
               CAT_DARK)
    # Front legs, placed together like a choirboy's hands.
    cv.ellipse(664, 812, 42, 108, CAT)
    cv.ellipse(768, 812, 42, 108, CAT)
    cv.thick_line([(622, 760), (626, 892)], 7, CAT_DARK)
    cv.thick_line([(716, 780), (716, 896)], 7, CAT_DARK)
    cv.thick_line([(810, 760), (806, 892)], 7, CAT_DARK)
    # The clean paw, and beside it the pink one it forgot to wash.
    cv.ellipse(664, 912, 54, 32, CAT_LIGHT)
    cv.ellipse(768, 912, 54, 32, PINK)
    for x in (646, 664, 682):
        cv.thick_line([(x, 900), (x, 926)], 5, CAT_DARK)
    for x in (750, 768, 786):
        cv.thick_line([(x, 900), (x, 926)], 5, PINK_DARK)
    cv.ellipse(792, 900, 16, 10, PINK)                  # frosting blob
    # Ears.
    cv.poly([(574, 392), (596, 238), (700, 330)], CAT)
    cv.poly([(858, 392), (836, 238), (732, 330)], CAT)
    cv.poly([(596, 366), (610, 282), (668, 334)], PINK_LIGHT)
    cv.poly([(836, 366), (822, 282), (764, 334)], PINK_LIGHT)
    # Head: big, round, blameless.
    cv.ellipse(716, 440, 178, 158, CAT)
    cv.ellipse(716, 512, 104, 72, CAT_LIGHT)            # muzzle
    # Forehead stripes.
    for x in (664, 716, 768):
        cv.thick_line([(x, 300), (x, 344)], 14, CAT_DARK)
    # Cheek stripes.
    cv.thick_line([(548, 452), (600, 462)], 12, CAT_DARK)
    cv.thick_line([(884, 452), (832, 462)], 12, CAT_DARK)
    # Closed, saintly eyes: two contented arcs.
    cv.arc(640, 438, 38, 30, math.radians(15), math.radians(165), 13, INK)
    cv.arc(792, 438, 38, 30, math.radians(15), math.radians(165), 13, INK)
    # Nose and a small, satisfied smile.
    cv.poly([(696, 492), (736, 492), (716, 516)], PINK_DARK)
    cv.arc(694, 514, 24, 18, math.radians(10), math.radians(150), 8, INK)
    cv.arc(738, 514, 24, 18, math.radians(30), math.radians(170), 8, INK)
    # Whiskers, one of them carrying a smear of evidence.
    for y, dy in ((492, -14), (514, 2), (536, 18)):
        cv.thick_line([(612, y), (492, y + dy)], 6, INK)
        cv.thick_line([(820, y), (940, y + dy)], 6, INK)
    # Blush of pure innocence.
    cv.ellipse(596, 522, 34, 18, (250, 178, 140))
    cv.ellipse(836, 522, 34, 18, (250, 178, 140))
    # Frosting smeared across one cheek, over the blush: Exhibit B.
    cv.ellipse(842, 534, 34, 15, PINK, rot=0.3)
    cv.circle(646, 548, 9, PINK)                        # and a crumb of it
    # The halo, worn at a slightly guilty tilt.
    cv.ring(716, 236, 104, 30, 17, GOLD, rot=-0.13)
    cv.ring(716, 236, 104, 30, 6, (255, 236, 170), rot=-0.13)


def draw_evidence(cv):
    """The giveaway: frosting pawprints, cake to cat, no detours."""
    # The trail runs across the foreground, in front of everything,
    # so the whole route from cake to cat reads at thumbnail size.
    trail = [(330, 946, 30, -0.28), (428, 976, 33, 0.22),
             (528, 950, 35, -0.20), (624, 978, 37, 0.26)]
    for x, y, size, angle in trail:
        pawprint(cv, x, y, size, angle, PINK)
    # The last print stops directly in front of the unwashed paw.
    pawprint(cv, 728, 972, 36, -0.12, PINK_DARK)


def downsample(cv):
    out = bytearray(1024 * 1024 * 3)
    src, w = cv.px, cv.w
    for y in range(1024):
        r0 = (2 * y) * w * 3
        r1 = (2 * y + 1) * w * 3
        base = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            o = base + 3 * x
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1]
                          + src[i1 + 4]) >> 2
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2]
                          + src[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb, w=1024, h=1024):
    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3]
                   for y in range(h))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    cv = Canvas(W, H, WALL)
    draw_room(cv)
    draw_cake_wreck(cv)
    draw_evidence(cv)
    draw_cat(cv)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample(cv))


if __name__ == "__main__":
    main()
