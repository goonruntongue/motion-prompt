#!/usr/bin/env python3
"""Draws the two small display fonts used by assets/cyber.css (original outlines, MIT).

    python tools/make-cyber-font.py   -> assets/cyber/mp-tech.woff2, mp-seg.woff2   (needs fonttools, brotli)

MP Tech: wide capitals with cut corners (A-Z, digits, a little punctuation; a-z show as capitals).
MP Seg:  slanted seven-segment digits.
"""
from math import hypot
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

OUT = Path(__file__).resolve().parent.parent / 'assets' / 'cyber'
L, R, B, T, M, K, W = 66, 574, 66, 634, 350, 120, 132  # centre lines, corner cut, stroke width


def offset(pts, closed, d):
    """Points shifted d to the left of the path, with mitred joins."""
    n, out = len(pts), []
    for i, (x, y) in enumerate(pts):
        prev = pts[i - 1] if i or closed else None
        nxt = pts[(i + 1) % n] if i < n - 1 or closed else None
        ns = []
        for a, b in ((prev, (x, y)), ((x, y), nxt)):
            if a is not None and b is not None:
                l = hypot(b[0] - a[0], b[1] - a[1])
                ns.append((-(b[1] - a[1]) / l, (b[0] - a[0]) / l))
        if len(ns) == 1:
            nx, ny = ns[0]
        else:
            k = 1 + ns[0][0] * ns[1][0] + ns[0][1] * ns[1][1]
            nx, ny = (ns[0][0] + ns[1][0]) / k, (ns[0][1] + ns[1][1]) / k
        out.append((x + nx * d, y + ny * d))
    return out


def outline(pts, closed, w):
    a, b = offset(pts, closed, w / 2), offset(pts, closed, -w / 2)
    loops = [a, b[::-1]] if closed else [a + b[::-1]]
    if not closed:  # every stroke must wind the same way so overlaps stay solid
        s = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(loops[0], loops[0][1:] + loops[0][:1]))
        if s > 0:
            loops = [loops[0][::-1]]
    else:
        area = lambda c: sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(c, c[1:] + c[:1]))
        big, small = sorted([a, b], key=lambda c: -abs(area(c)))
        loops = [big if area(big) < 0 else big[::-1], small if area(small) > 0 else small[::-1]]
    return loops


o = lambda *p: (list(p), False)
c = lambda *p: (list(p), True)
E_ = R + 60  # open ends run to the full width
ring = c((L, B + K), (L + K, B), (R - K, B), (R, B + K), (R, T - K), (R - K, T), (L + K, T), (L, T - K))
TECH = {
    'A': [o((L, 0), (L, T - K), (L + K, T), (R, T), (R, 0)), o((L, 270), (R, 270))],
    'B': [c((L, B), (R - 80, B), (R, B + 80), (R, 280), (R - 70, M), (R - 70, 420), (R - 70, T - 70), (R - 140, T), (L, T)), o((L, M), (R - 70, M))],
    'C': [o((E_, T), (L + K, T), (L, T - K), (L, B + K), (L + K, B), (E_, B))],
    'D': [c((L, B), (R - K, B), (R, B + K), (R, T - K), (R - K, T), (L, T))],
    'E': [o((E_, T), (L, T), (L, B), (E_, B)), o((L, M), (R, M))],
    'F': [o((E_, T), (L, T), (L, 0)), o((L, 330), (R, 330))],
    'G': [o((E_, T), (L + K, T), (L, T - K), (L, B + K), (L + K, B), (R, B), (R, 330), (330, 330))],
    'H': [o((L, 0), (L, 700)), o((R, 0), (R, 700)), o((L, M), (R, M))],
    'I': [o((L, 0), (L, 700))],
    'J': [o((R, 700), (R, B + K), (R - K, B), (L + K, B), (L, B + K), (L, 260))],
    'K': [o((L, 0), (L, 700)), o((L, M), (290, M), (R, 700)), o((290, M), (R, 0))],
    'L': [o((L, 700), (L, B), (E_, B))],
    'M': [o((L, 0), (L, T), (200, T), (390, 330), (580, T), (714, T), (714, 0))],
    'N': [o((L, 0), (L, T), (180, T), (R - 110, B), (R, B), (R, 700))],
    'O': [ring],
    'P': [o((L, 0), (L, T), (R - K, T), (R, T - K), (R, 260), (L, 260))],
    'Q': [ring, o((350, 250), (R + 40, -10))],
    'R': [o((L, 0), (L, T), (R - K, T), (R, T - K), (R, 280), (L, 280)), o((300, 280), (R, 0))],
    'S': [o((E_, T), (L + K, T), (L, T - K), (L, M), (R, M), (R, B + K), (R - K, B), (0, B))],
    'T': [o((0, T), (640, T)), o((320, T), (320, 0))],
    'U': [o((L, 700), (L, B + K), (L + K, B), (R, B), (R, 700))],
    'V': [o((L, 700), (L, 300), (290, B), (350, B), (R, 300), (R, 700))],
    'W': [o((L, 700), (L, B), (200, B), (390, 370), (580, B), (714, B), (714, 700))],
    'X': [o((L, 700), (L + 20, 560), (R - 20, 140), (R, 0)), o((R, 700), (R - 20, 560), (L + 20, 140), (L, 0))],
    'Y': [o((L, 700), (L, 300), (R, 300)), o((R, 700), (R, B), (60, B))],
    'Z': [o((0, T), (R, T), (R, 520), (L, 180), (L, B), (640, B))],
    '0': [ring, o((230, 250), (410, 450))],
    '1': [o((0, T), (160, T), (160, 0))],
    '2': [o((0, T), (R - K, T), (R, T - K), (R, M), (L, M), (L, B), (640, B))],
    '3': [o((0, T), (R, T), (R, B), (0, B)), o((120, M), (R, M))],
    '4': [o((L, 700), (L, 270), (640, 270)), o((440, 700), (440, 0))],
    '5': [o((640, T), (L, T), (L, M), (R, M), (R, B + K), (R - K, B), (0, B))],
    '6': [o((600, T), (L + K, T), (L, T - K), (L, B), (R, B), (R, M), (L, M))],
    '7': [o((0, T), (R, T), (R, 460), (300, 0))],
    '8': [c((L, B), (R, B), (R, T), (L, T)), o((L, M), (R, M))],
    '9': [o((40, B), (R - K, B), (R, B + K), (R, T), (L, T), (L, M), (R, M))],
    '/': [o((40, -60), (330, 760))],
    '-': [o((40, M), (330, M))],
    '+': [o((40, M), (480, M)), o((260, 130), (260, 570))],
    '.': [o((L, 0), (L, W))],
    ':': [o((L, 90), (L, 90 + W)), o((L, 450), (L, 450 + W))],
}
ADV = {'I': 2 * L, 'M': 780, 'W': 780, '1': 226, '/': 370, '-': 370, '+': 520, '.': 2 * L, ':': 2 * L}


def build(family, glyphs, cmap, advance, name):
    order = ['.notdef', 'space'] + list(glyphs)
    drawn = {'.notdef': TTGlyphPen(None).glyph(), 'space': TTGlyphPen(None).glyph()}
    for g, loops in glyphs.items():
        pen = TTGlyphPen(None)
        for loop in loops:
            pts = [(round(x), round(y)) for x, y in loop]
            pen.moveTo(pts[0])
            for p in pts[1:]:
                pen.lineTo(p)
            pen.closePath()
        drawn[g] = pen.glyph()
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({32: 'space', **cmap})
    fb.setupGlyf(drawn)
    fb.setupHorizontalMetrics({g: (advance(g), drawn[g].xMin if hasattr(drawn[g], 'xMin') else 0) for g in order})
    fb.setupHorizontalHeader(ascent=850, descent=-150)
    fb.setupNameTable({'familyName': family, 'styleName': 'Regular', 'licenseDescription': 'MIT'})
    fb.setupOS2(sTypoAscender=850, sTypoDescender=-150, usWinAscent=850, usWinDescent=150, sCapHeight=700)
    fb.setupPost()
    fb.font.flavor = 'woff2'
    fb.save(OUT / name)
    print(name, (OUT / name).stat().st_size, 'bytes')


gname = lambda ch: f'uni{ord(ch):04X}'
tech = {gname(ch): [l for pts, closed in s for l in outline(pts, closed, W)] for ch, s in TECH.items()}
tadv = {gname(ch): ADV.get(ch, 640) + 70 for ch in TECH}
tmap = {ord(ch): gname(ch) for ch in TECH}
tmap.update({ord(ch.lower()): gname(ch) for ch in TECH if ch.isalpha()})


def segments(on):
    """a top, b/c right, d bottom, e/f left, g middle. Pointed bars with a gap between them."""
    t, g, x0, x1, y0, y1 = 56, 9, 70, 530, 56, 644
    mid = (y0 + y1) / 2
    ends = {'a': ((x0, y1), (x1, y1)), 'b': ((x1, mid), (x1, y1)), 'c': ((x1, y0), (x1, mid)), 'd': ((x0, y0), (x1, y0)),
            'e': ((x0, y0), (x0, mid)), 'f': ((x0, mid), (x0, y1)), 'g': ((x0, mid), (x1, mid))}
    out = []
    for k in on:
        (ax, ay), (bx, by) = ends[k]
        if ay == by:
            ax, bx = ax + g, bx - g
            p = [(ax, ay), (ax + t, ay + t), (bx - t, ay + t), (bx, ay), (bx - t, ay - t), (ax + t, ay - t)]
        else:
            ay, by = ay + g, by - g
            p = [(ax, ay), (ax - t, ay + t), (ax - t, by - t), (ax, by), (ax + t, by - t), (ax + t, ay + t)]
        out.append([(x + y * .14, y) for x, y in p])
    return out


DIGITS = dict(zip('0123456789', ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg']))
seg = {gname(d): segments(on) for d, on in DIGITS.items()}
seg[gname('.')] = [[(20, 0), (20, 110), (130, 110), (130, 0)]]

if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    build('MP Tech', tech, tmap, lambda g: tadv.get(g, 300), 'mp-tech.woff2')
    build('MP Seg', seg, {ord(d): gname(d) for d in [*DIGITS, '.']}, lambda g: {'uni002E': 190, 'space': 400}.get(g, 720), 'mp-seg.woff2')
