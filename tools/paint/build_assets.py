"""Builds every painted asset the site uses, from the violet master and the painter.

    python tools/paint/build_assets.py            # everything
    python tools/paint/build_assets.py strokes    # one group: violet, pieces, journal, strokes, icons

Needs: pillow, numpy, scipy, skia-python.
"""
import os, sys, numpy as np
from PIL import Image
from painter import Painting, violet_palette, bez
import garments as G

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
OUT = os.path.join(ROOT, 'assets')
MASTER = os.path.join(HERE, '..', 'source', 'violet-master.webp')


def save(im, rel, q=86):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if rel.endswith('.webp'):
        im.save(path, quality=q, method=6, alpha_quality=92)
    else:
        im.save(path, optimize=True)
    print(f'{rel:38s} {im.size[0]}x{im.size[1]}  {os.path.getsize(path) / 1024:.0f} KB')


def fit(im, w):
    return im.resize((w, round(w * im.size[1] / im.size[0])), Image.LANCZOS)


def violet():
    m = Image.open(MASTER).convert('RGBA')
    for w in (1600, 1000, 560):
        save(fit(m, w) if w != m.size[0] else m, f'violet-{w}.webp', 88)
    save(fit(m, 160), 'violet-160.webp', 90)


_cache = {}
def piece(name):
    if name not in _cache:
        P = G.ALL[name](2)
        _cache[name] = Image.fromarray(P.render(), 'RGBA')
    return _cache[name]


def pieces():
    for n in G.ALL:
        im = piece(n)
        save(fit(im, 900), f'pieces/{n}-900.webp')
        save(fit(im, 520), f'pieces/{n}-520.webp')


def journal():
    m = Image.open(MASTER).convert('RGBA')
    crops = [('slip', (430, 130, 1370, 1070)), ('blazer', (500, 880, 1320, 1700)), (None, (400, 336, 1120, 1056)),
             ('denim', (540, 740, 1320, 1520)), ('skirt', (480, 360, 1300, 1180)), (None, (0, 920, 780, 1700))]
    for i, (n, box) in enumerate(crops, 1):
        src = piece(n) if n else m
        save(src.crop(box).resize((720, 720), Image.LANCZOS), f'journal/{i:02d}.webp', 84)


def strokes():
    body = violet_palette(MASTER, .1, .75); light = violet_palette(MASTER, .8, .97); dark = violet_palette(MASTER, 0, .3)
    # the long pull that runs under the four process steps
    P = Painting(1600, 96, seed=5, scale=2)
    y = lambda x: 48 + 7 * np.sin(x / 260.0) + 3 * np.sin(x / 71.0)
    xs = np.linspace(26, 1574, 80)
    line = np.stack([xs, y(xs)], 1)
    P.stroke(line, 30, dark, dry=.25, alpha=.95, taper=(.012, .12), stroke_tone=.03)
    P.stroke(line + [0, -1], 26, body, dry=.5, streak=light, streak_p=.18, taper=(.015, .16), stroke_tone=.03)
    P.stroke(line[4:60] + [0, -5], 9, light, dry=.85, alpha=.8, taper=(.03, .3))
    save(Image.fromarray(P.render(relief=.35), 'RGBA'), 'paint/stroke-long.webp', 84)
    # a quick underline for one word of the headline
    P = Painting(720, 80, seed=8, scale=2)
    line = bez((16, 46), (200, 30), (470, 52), (704, 34), 60)
    P.stroke(line, 24, dark, dry=.3, alpha=.95, taper=(.02, .2), stroke_tone=.03)
    P.stroke(line + [0, -1], 20, body, dry=.6, streak=light, streak_p=.2, taper=(.025, .26), stroke_tone=.03)
    save(Image.fromarray(P.render(relief=.35), 'RGBA'), 'paint/stroke-underline.webp', 84)


def icons():
    m = Image.open(MASTER).convert('RGBA')
    sq = Image.new('RGBA', (1760, 1760), (0, 0, 0, 0)); sq.alpha_composite(m, (80, 15))
    for s in (32, 192, 512):
        im = sq.resize((s, s), Image.LANCZOS)
        if s >= 512:  # a 128 colour palette keeps the big one under 100 KB
            im = im.convert('RGBA').quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
        save(im, f'icons/icon-{s}.png')
    pad = Image.new('RGBA', (2200, 2200), (255, 255, 255, 255)); pad.alpha_composite(m, (300, 235))
    save(pad.resize((180, 180), Image.LANCZOS).convert('RGB'), 'icons/apple-touch-icon.png')


GROUPS = dict(violet=violet, pieces=pieces, journal=journal, strokes=strokes, icons=icons)
if __name__ == '__main__':
    for g in (sys.argv[1:] or GROUPS):
        GROUPS[g]()
