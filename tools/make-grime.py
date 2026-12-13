#!/usr/bin/env python3
"""Draws the worn-metal textures used by assets/cyber.css (MIT, no source images).

    python tools/make-grime.py        -> assets/cyber/*.webp     (needs numpy, scipy, pillow)

Panels: rust, oil drips, scratches and chipped paint that gather on the edges and corners and stay
clear behind the text. Paint: chips and scuffs for the yellow labels, buttons and hazard stripes.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt

OUT = Path(__file__).resolve().parent.parent / 'assets' / 'cyber'


def noise(rng, w, h, sx, sy, octaves=5):
    """Fractal value noise, 0..1, with feature size sx by sy pixels."""
    out, amp, total = np.zeros((h, w)), 1.0, 0.0
    for _ in range(octaves):
        gw, gh = int(w / sx) + 4, int(h / sy) + 4
        grid = rng.random((gh, gw))
        y, x = np.mgrid[0:h, 0:w]
        out += amp * map_coordinates(grid, [y / sy + 1, x / sx + 1], order=3, mode='reflect')
        total += amp
        amp *= .55
        sx, sy = max(sx / 2, 1), max(sy / 2, 1)
    out /= total
    lo, hi = np.percentile(out, [1, 99])
    return np.clip((out - lo) / (hi - lo), 0, 1)


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def over(dst, rgb, a):
    """Composite a flat or per-pixel colour with alpha a over the straight-alpha float image dst."""
    rgb = np.asarray(rgb, float)
    if rgb.ndim == 1:
        rgb = np.broadcast_to(rgb, dst.shape[:2] + (3,))
    a = np.clip(a, 0, 1)[..., None]
    da = dst[..., 3:]
    oa = a + da * (1 - a)
    dst[..., :3] = np.where(oa > 1e-6, (rgb * a + dst[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6), 0)
    dst[..., 3:] = oa


def save(img, name, q=80):
    OUT.mkdir(parents=True, exist_ok=True)
    arr = (np.clip(img, 0, 1) * 255).round().astype('uint8')
    Image.fromarray(arr, 'RGBA').save(OUT / name, 'WEBP', quality=q, alpha_quality=82, method=6)
    print(f'{name:18} {arr.shape[1]}x{arr.shape[0]} {(OUT / name).stat().st_size // 1024} KB')


def strokes(rng, w, h, n, box, length, angle, width=1):
    """Thin scratches, drawn 3x and reduced so they taper."""
    s = 3
    im = Image.new('L', (w * s, h * s), 0)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = rng.uniform(box[0], box[2]) * w, rng.uniform(box[1], box[3]) * h
        ang = np.radians(rng.normal(*angle))
        ln, bend = rng.uniform(*length), rng.normal(0, .04)
        pts = []
        for t in np.linspace(0, 1, 12):
            a = ang + bend * t
            pts.append(((x + np.cos(a) * ln * t) * s, (y + np.sin(a) * ln * t) * s))
        lum = int(rng.uniform(70, 255))
        for i in range(11):
            fade = np.sin(np.pi * (i + .5) / 11) ** .6
            d.line(pts[i:i + 2], fill=int(lum * fade), width=max(1, int(width * s * rng.uniform(.4, 1.1))))
    return np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255


def panel(name, seed, w=720, h=560, corners=(1, 1, 1, 1), drips=5):
    """corners: how dirty the top-left, top-right, bottom-right and bottom-left are."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    edge = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y])
    img = np.zeros((h, w, 4))
    reach = min(w, h)
    corner = np.zeros((h, w))
    for (cx, cy), k in zip([(0, 0), (w, 0), (w, h), (0, h)], corners):
        corner = np.maximum(corner, k * np.clip(1 - np.hypot((x - cx) / 1.25, y - cy) / (reach * .5), 0, 1))
    rim = np.clip(1 - edge / (reach * .13), 0, 1)

    # grey dust and soot: wide, soft, very low contrast
    soot = noise(rng, w, h, 150, 110)
    over(img, (.015, .02, .025), step(soot * .5 + corner * .75 + rim * .3, .5, 1.05) * .75)
    dust = noise(rng, w, h, 46, 36)
    over(img, (.46, .45, .40), step(dust * .62 + corner * .42 + rim * .2, .66, 1.0) * .2)

    # oil: dark glossy patches with a thin sheen on their rim
    o = noise(rng, w, h, 90, 80, 3) * .50 + corner * .50
    oil = step(o, .74, .80)
    over(img, (.02, .018, .016), oil * .8)
    sheen = np.exp(-((o - .755) / .012) ** 2) * noise(rng, w, h, 60, 60, 2)
    over(img, (.42, .36, .26), sheen * .35)

    # rust: blooms from the corners and the rim, with a dark eaten core and a bright crust
    r = noise(rng, w, h, 70, 52) * .50 + corner ** 1.6 * .62 + rim * .12
    fine = noise(rng, w, h, 7, 7, 3)
    grain = r + (fine - .5) * .34 + (noise(rng, w, h, 3, 3, 2) - .5) * .12
    tone = np.stack([.23 + .16 * fine, .13 + .09 * fine, .085 + .05 * fine], -1)
    over(img, tone, step(grain, .80, 1.06) * .62)
    over(img, (.10, .045, .025), step(grain, 1.0, 1.1) * .5)
    over(img, (.66, .34, .15), step(grain, .90, .95) * (1 - step(grain, .96, 1.02)) * step(fine, .62, .92) * .2)

    # runs: rust water and oil that dripped down from the top edge
    for i in range(drips):
        cx = rng.choice([rng.uniform(.03, .22), rng.uniform(.74, .97)]) * w if i < drips - 1 else rng.uniform(.1, .9) * w
        ln, wd = rng.uniform(.22, .72) * h, rng.uniform(2, 7)
        wob = gaussian_filter(rng.normal(0, 1, h), 24) * 14
        t = np.clip(y / ln, 0, 1)
        prof = np.exp(-((x - cx - wob[:, None]) / (wd * (1 - .45 * t))) ** 2)
        a = prof * (1 - t) ** .7 * (y < ln) * (.55 + .45 * noise(rng, w, h, 5, 40, 2))
        col = (.36, .17, .07) if rng.random() < .65 else (.03, .025, .02)
        over(img, col, a * rng.uniform(.28, .5))
        # bead at the end of the run
        bead = np.exp(-(((x - cx - wob[int(min(ln, h - 1))]) / (wd * .8)) ** 2 + ((y - ln * .93) / (wd * 1.7)) ** 2))
        over(img, col, bead * .4)

    # chipped paint along the rim: bare metal, lit from above and shadowed below
    c = noise(rng, w, h, 34, 20, 4) * .72 + rim ** 2 * .42 * noise(rng, w, h, 120, 120, 2) * 1.5 + corner ** 2 * .06
    chip = step(c + (fine - .5) * .1, 1.0, 1.025)
    shade = np.roll(chip, 2, 0) - chip
    metal = .20 + .20 * noise(rng, w, h, 50, 2, 3)
    over(img, (.0, .0, .0), np.clip(shade, 0, 1) * .8)
    over(img, np.stack([metal * .93, metal, metal * 1.02], -1), chip * .85)
    over(img, (.80, .88, .88), np.clip(np.roll(chip, -1, 0) * -1 + chip, 0, 1) * .35)

    # scratches: a few families near the corners, plus long hairlines
    for box, ang in [((.0, .55, .25, .95), -58), ((.72, .05, 1, .45), -52), ((.6, .7, .95, 1), 18)]:
        s = strokes(rng, w, h, int(rng.integers(9, 17)), box, (24, 120), (ang, 6), 1.1)
        over(img, (0, 0, 0), np.roll(s, 1, 0) * .55)
        over(img, (.78, .86, .86), s * .62)
    over(img, (.8, .9, .9), strokes(rng, w, h, 5, (0, 0, .8, 1), (130, 340), (-24, 22), .7) * .13)

    # keep the reading area clear
    safe = step(edge / reach, .05, .24)
    img[..., 3] *= 1 - safe * .72
    save(img, name)


def paint(name, seed, w, h, amount=.5, heavy='right', clear=False):
    """Wear for painted parts. Transparent = intact paint."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    ey = np.minimum(y, h - 1 - y)
    ex = np.minimum(x, w - 1 - x)
    rim = np.maximum(np.clip(1 - ey / (h * .2), 0, 1), np.clip(1 - ex / (h * .3), 0, 1))
    ramp = {'right': x / w, 'both': np.abs(x / w - .5) * 2, 'even': np.full_like(x, .5)}[heavy]
    img = np.zeros((h, w, 4))
    fine = noise(rng, w, h, 6, 6, 3)

    # grime rubbed into the paint
    g = noise(rng, w, h, h * 1.1, h * .5)
    over(img, (.16, .12, .02), step(g * .6 + ramp * .28 + rim * .25, .62, 1.1) * .3)
    over(img, (.30, .13, .02), step(noise(rng, w, h, 30, 26) * .6 + rim * .34 + ramp * .12, .78, 1.05) * .3)

    # chips down to dark metal, with a primer-coloured lip
    n = noise(rng, w, h, h * .30, h * .22, 5)
    c = n * .62 + rim * .24 * noise(rng, w, h, h * .5, h * .5, 2) * 1.5 + (ramp - .5) * .26 + (amount - .5) * .4
    c = c + (fine - .5) * .06
    lip, core = step(c, .585, .60), step(c, .615, .63)
    over(img, (.50, .44, .16), lip * .9)
    metal = .05 + .07 * noise(rng, w, h, 40, 2, 3)
    over(img, np.stack([metal, metal * 1.05, metal * 1.15], -1), core)
    over(img, (.45, .20, .08), core * step(noise(rng, w, h, 16, 14), .62, .9) * .55)
    glint = np.clip(lip - np.roll(lip, -2, 0), 0, 1)
    glint[-3:] = 0  # np.roll wraps around
    over(img, (1, .98, .7), glint * .45)

    # scuffs
    s = strokes(rng, w, h, int(w / 26), (0, 0, 1, 1), (h * .25, h * 1.5), (-16, 12), 1.1)
    over(img, (.07, .07, .05), s * (.35 + .55 * ramp))
    over(img, (1, 1, .82), strokes(rng, w, h, int(w / 50), (0, 0, 1, 1), (h * .2, h * .9), (-20, 10), .8) * .4)
    if clear:  # buttons: the label sits in the middle, so wear stays on the rim
        img[..., 3] *= 1 - step(np.minimum(ey / h, ex / h * .8), .10, .24) * .88
    save(img, name)


if __name__ == '__main__':
    # one or two worn corners each; the rest of the plate is nearly clean
    panel('panel-1.webp', 11, corners=(0, .95, .2, .45), drips=2)
    panel('panel-2.webp', 24, corners=(.3, 0, .95, 0), drips=1)
    panel('panel-3.webp', 37, corners=(0, .4, .2, .95), drips=2)
    panel('panel-4.webp', 52, corners=(.9, .1, .4, 0), drips=1)
    panel('panel-5.webp', 68, corners=(.1, .5, 0, .9), drips=2)
    panel('panel-hero.webp', 83, 900, 1000, corners=(.2, .95, .3, .75), drips=3)
    paint('paint-band.webp', 5, 1400, 110, .34, 'right')
    paint('paint-tag.webp', 19, 420, 110, .34, 'both', clear=True)
    paint('paint-stripe.webp', 31, 1400, 28, .38, 'even')
