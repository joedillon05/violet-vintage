"""Paints the four stand-in garments for the new arrivals rail."""
import sys, numpy as np, time
from PIL import Image
from scipy import ndimage as ndi
from painter import *

import os
SRC = os.path.join(os.path.dirname(__file__), '..', 'source', 'violet-master.webp')
W, H = 900, 1200
V = dict(dark=violet_palette(SRC, 0, .3), body=violet_palette(SRC, .12, .8), light=violet_palette(SRC, .8, .96),
         pale=violet_palette(SRC, .95, 1))
G = dict(dark=gold_palette(SRC, 0, .3), body=gold_palette(SRC, .2, .8), light=gold_palette(SRC, .8, 1))
INK = dict(dark=V['dark'] * .34, body=V['dark'] * .5, light=V['body'] * .62, pale=V['light'] * .7)
PAPER = hexrgb('#F4F0FA')


def lerp_pal(p, q, t):
    n = min(len(p), len(q)); return p[:n] * (1 - t) + q[:n] * t


# washed denim: the violet's lighter tones pulled toward blue and greyed a little
def wash(p, t=.35, blue=(88, 104, 176)):
    g = p * (1 - t) + np.array(blue, dtype=np.float32) * t
    return g
D = dict(dark=wash(V['body'] * .95, .4, (84, 100, 170)), body=wash(V['light'] * 1.0, .45, (112, 126, 196)), light=wash(V['pale'] * 1.0, .3, (160, 170, 222)),
         pale=wash(V['pale'] * 1.08, .2, (222, 224, 244)))


def band(u, centre, width):
    return np.exp(-((u - centre) / width) ** 2)


def lateral(mask):
    """-1..1 across the shape on every row (left edge to right edge)."""
    Hh, Ww = mask.shape
    xs = np.arange(Ww)[None, :].repeat(Hh, 0).astype(np.float32)
    any_ = mask.any(1)
    left = np.where(any_, mask.argmax(1), 0).astype(np.float32)
    right = np.where(any_, Ww - 1 - mask[:, ::-1].argmax(1), 1).astype(np.float32)
    left = ndi.gaussian_filter1d(left, 6 * Hh / H); right = ndi.gaussian_filter1d(right, 6 * Hh / H)
    u = (xs - left[:, None]) / np.maximum(right - left, 1)[:, None] * 2 - 1
    return np.clip(u, -1.2, 1.2)


def hanger(P, y=150, half=215, drop=78, hook=True, tone=None):
    tone = INK['body'] if tone is None else tone
    cx = W / 2
    if hook:
        pts = bez((cx + 4, y - 4), (cx + 6, y - 40), (cx + 44, y - 46), (cx + 40, y - 80), 14)
        pts2 = bez((cx + 40, y - 80), (cx + 36, y - 112), (cx - 14, y - 108), (cx - 16, y - 82), 14)
        P.line(np.concatenate([pts, pts2]), 7, tone, dry=.1, tone=.05, taper=(.1, .2))
    P.line(bez((cx, y), (cx - 60, y + 14), (cx - half + 40, y + drop - 18), (cx - half, y + drop), 20), 8, tone, dry=.2, taper=(.08, .25))
    P.line(bez((cx, y), (cx + 60, y + 14), (cx + half - 40, y + drop - 18), (cx + half, y + drop), 20), 8, tone, dry=.2, taper=(.08, .25))


def coat(P, m, d, guides, pal, *, width=40, length=440, u=None, lit=-.35, shade=.62, shine=1.0, cut=True):
    """Underpaint, body, a cut-in edge, then form: a lit band and a shaded band, both broken up by noise."""
    P.fill(m, guides, pal['dark'], width=width * 1.25, length=length, overshoot=3, alpha=1, dry=.1, along=0, stroke_tone=.05)
    P.fill(m, guides, pal['body'], width=width, length=length * .95, overshoot=4, streak=pal['body'], streak_p=.25, dry=.3, curl=.05, along=.16)
    if cut:
        P.edge(d, width * .5, pal['body'], dry=.25, skip=.15)
    if u is None:
        u = lateral(m)
    n1, n2 = P.noise(50, .25), P.noise(40, .2)
    P.fill(m, guides, pal['dark'], width=width * .8, length=length * .7, coverage=.6, dry=.4, alpha=.88, overshoot=2,
           where=np.clip(band(u, shade, .3) * .9 + band(u, -1.0, .2) + band(u, 1.0, .16), 0, 1) * n1)
    P.fill(m, guides, pal['light'], width=width * .7, length=length * .6, coverage=.5 * shine, dry=.55, alpha=.88, overshoot=2,
           streak=pal['body'], streak_p=.3, where=band(u, lit, .28) * n2)
    P.fill(m, guides, pal['pale'], width=width * .4, length=length * .4, coverage=.16 * shine, dry=.8, alpha=.8, overshoot=1,
           where=band(u, lit - .03, .13) * n2)


HY = 140   # every hanger sits at the same height so the pieces read as one rail


def slip(S=1):
    P = Painting(W, H, seed=11, scale=S)
    hanger(P, y=HY, half=190, drop=70)
    P.line(bez((322, 200), (324, 244), (332, 296), (346, 336), 16), 8, V['body'], dry=.1, taper=(.05, .1))
    P.line(bez((578, 200), (576, 244), (568, 296), (554, 336), 16), 8, V['body'], dry=.1, taper=(.05, .1))
    d = ('M 340 330 C 366 368 418 420 450 432 C 482 420 534 368 560 330 C 584 356 606 394 612 430 '
         'C 604 476 590 524 590 570 C 612 740 668 932 700 1078 C 620 1112 520 1124 450 1126 C 380 1124 280 1112 200 1078 '
         'C 232 932 288 740 310 570 C 310 524 296 476 288 430 C 294 394 316 356 340 330 Z')
    m = P.mask(d)
    guides = [[(292, 420), (312, 570), (268, 800), (206, 1080)], [(372, 400), (380, 570), (356, 820), (322, 1110)],
              [(450, 434), (450, 700), (450, 1120)], [(528, 400), (520, 570), (544, 820), (578, 1110)],
              [(608, 420), (588, 570), (632, 800), (694, 1080)]]
    u = lateral(m)
    coat(P, m, d, guides, V, width=36, length=520, u=u, lit=-.34, shade=.58, shine=.9)
    # bias-cut folds from the hip to the hem: a dark pull with a run of light beside it
    folds = [[(352, 600), (330, 850), (296, 1096)], [(414, 590), (404, 850), (388, 1112)], [(486, 596), (504, 850), (524, 1112)],
             [(548, 606), (582, 850), (620, 1098)]]
    for f in folds:
        P.pulls(f, 15, V['dark'], n=3, spread=5, dry=.45, alpha=.9)
        lite = [(x - 24, y) for x, y in f]
        P.pulls(lite, 11, V['pale'], n=2, spread=5, span=(.1, .95), dry=.75, alpha=.82)
    # the bust: two soft lights, and shade below them
    P.pulls([(356, 420), (362, 470), (372, 520)], 16, V['light'], n=3, spread=9, dry=.6, alpha=.8)
    P.pulls([(520, 430), (524, 476), (522, 520)], 14, V['light'], n=2, spread=8, dry=.7, alpha=.7)
    P.pulls([(336, 560), (450, 574), (564, 560)], 10, V['dark'], n=1, spread=3, dry=.7, alpha=.45)
    # lace edge at the neckline and hem
    P.line(bez((342, 334), (372, 372), (422, 420), (450, 432), 14), 6, V['pale'], dry=.45, alpha=.9, taper=(.05, .1))
    P.line(bez((558, 334), (528, 372), (478, 420), (450, 432), 14), 6, V['pale'], dry=.45, alpha=.9, taper=(.05, .1))
    hem = np.concatenate([bez((204, 1078), (282, 1110), (380, 1122), (450, 1124), 24), bez((450, 1124), (520, 1122), (618, 1110), (696, 1078), 24)])
    P.line(hem, 9, V['dark'], dry=.3, alpha=.9, taper=(.04, .06))
    P.line(hem + [0, 7], 5, V['pale'], dry=.6, alpha=.85, taper=(.04, .06))
    return P


def blazer(S=1):
    P = Painting(W, H, seed=23, scale=S)
    hanger(P, y=HY, half=205, drop=74)
    sl_l = 'M 204 262 C 176 320 152 440 138 566 C 126 690 118 800 114 884 C 142 902 180 906 208 898 C 216 800 228 690 242 586 C 252 524 262 474 268 436 Z'
    sl_r = 'M 696 262 C 724 320 748 440 762 566 C 774 690 782 800 786 884 C 758 902 720 906 692 898 C 684 800 672 690 658 586 C 648 524 638 474 632 436 Z'
    body = ('M 340 214 C 300 226 246 244 204 262 C 196 276 198 292 206 310 C 234 388 256 524 258 704 '
            'C 258 824 254 934 250 1014 C 340 1032 560 1032 650 1014 C 646 934 642 824 642 704 '
            'C 644 524 666 388 694 310 C 702 292 704 276 696 262 C 654 244 600 226 560 214 C 530 240 370 240 340 214 Z')
    for dpath, g in ((sl_l, [[(216, 276), (160, 566), (160, 890)], [(262, 436), (216, 700), (206, 898)]]),
                     (sl_r, [[(684, 276), (740, 566), (740, 890)], [(638, 436), (684, 700), (694, 898)]])):
        m = P.mask(dpath)
        coat(P, m, dpath, g, INK, width=30, length=420, lit=-.3, shade=.6, shine=.45)
    mb = P.mask(body)
    gb = [[(204, 262), (340, 214)], [(696, 262), (560, 214)],
          [(232, 320), (262, 704), (254, 1012)], [(340, 250), (350, 700), (350, 1022)], [(450, 250), (450, 1026)],
          [(560, 250), (550, 700), (550, 1022)], [(668, 320), (638, 704), (646, 1012)]]
    coat(P, mb, body, gb, INK, width=40, length=460, lit=-.44, shade=.5, shine=.5)
    # armhole seams, so the sleeves sit behind the body
    P.line(bez((210, 300), (238, 380), (256, 440), (262, 520), 16), 6, INK['dark'], dry=.2, alpha=.95)
    P.line(bez((690, 300), (662, 380), (644, 440), (638, 520), 16), 6, INK['dark'], dry=.2, alpha=.95)
    # lining shows in the open V
    lin = 'M 384 232 C 404 304 432 480 450 644 C 468 480 496 304 516 232 C 490 246 410 246 384 232 Z'
    ml = P.mask(lin)
    gl = [[(400, 236), (450, 640)], [(500, 236), (450, 640)]]
    P.fill(ml, gl, V['pale'], width=22, length=300, overshoot=2, dry=.3, alpha=1, stroke_tone=.03, along=0)
    P.fill(ml, gl, V['light'], width=14, length=240, coverage=.4, dry=.6, alpha=.8, overshoot=1)
    lap_l = 'M 352 212 C 330 256 300 304 274 346 L 318 376 L 300 402 C 350 484 410 584 448 664 C 440 524 420 364 388 232 C 376 226 362 218 352 212 Z'
    lap_r = 'M 548 212 C 570 256 600 304 626 346 L 582 376 L 600 402 C 550 484 490 584 452 664 C 460 524 480 364 512 232 C 524 226 538 218 548 212 Z'
    LP = dict(dark=INK['body'], body=INK['light'], light=INK['pale'], pale=V['light'] * .85)
    for dpath, g in ((lap_l, [[(350, 216), (298, 384), (448, 664)], [(388, 232), (430, 484), (448, 664)]]),
                     (lap_r, [[(550, 216), (602, 384), (452, 664)], [(512, 232), (470, 484), (452, 664)]])):
        m = P.mask(dpath)
        P.fill(m, g, LP['dark'], width=26, length=360, overshoot=2, alpha=1, dry=.1, along=0)
        P.fill(m, g, LP['body'], width=22, length=330, overshoot=2, dry=.3, streak=LP['light'], streak_p=.2)
        P.fill(m, g, LP['light'], width=14, length=260, coverage=.3, dry=.6, alpha=.85, overshoot=1)
    P.line(bez((300, 402), (350, 484), (410, 584), (448, 664), 20), 5, INK['dark'], dry=.2)
    P.line(bez((600, 402), (550, 484), (490, 584), (452, 664), 20), 5, INK['dark'], dry=.2)
    P.line([(274, 346), (318, 376), (300, 402)], 4, INK['dark'], dry=.2, taper=(.05, .05))
    P.line([(626, 346), (582, 376), (600, 402)], 4, INK['dark'], dry=.2, taper=(.05, .05))
    P.line([(452, 668), (454, 820), (456, 1018)], 6, INK['dark'], dry=.2)
    for x0, x1 in ((286, 394), (512, 620)):
        P.line([(x0, 812), ((x0 + x1) / 2, 808), (x1, 812)], 8, INK['pale'], dry=.5, alpha=.85)
    P.line([(520, 476), (566, 468), (606, 474)], 6, INK['pale'], dry=.5, alpha=.8)
    for by in (706, 806):
        P.dab(434, by, 15, G['body'], streak=G['light'], streak_p=.4, body=1.4)
    for bx in (150, 172):
        P.dab(bx, 874, 8, G['body'], streak=G['light'], streak_p=.4, body=1.4)
    return P


def denim(S=1):
    P = Painting(W, H, seed=37, scale=S)
    hanger(P, y=HY, half=205, drop=74)
    sl_l = 'M 204 262 C 172 330 144 470 128 610 C 118 720 112 820 110 884 C 140 898 182 900 208 892 C 216 800 230 690 246 590 C 256 530 264 480 270 440 Z'
    sl_r = 'M 696 262 C 728 330 756 470 772 610 C 782 720 788 820 790 884 C 760 898 718 900 692 892 C 684 800 670 690 654 590 C 644 530 636 480 630 440 Z'
    body = ('M 346 216 C 300 228 244 246 204 262 C 196 280 200 300 210 322 C 240 410 258 520 262 660 '
            'C 264 760 262 850 260 930 C 350 946 550 946 640 930 C 638 850 636 760 638 660 '
            'C 642 520 660 410 690 322 C 700 300 704 280 696 262 C 656 246 600 228 554 216 C 520 250 380 250 346 216 Z')
    for dpath, g, cuff in ((sl_l, [[(218, 280), (152, 600), (158, 886)], [(262, 440), (216, 700), (206, 892)]], [(112, 846), (160, 858), (210, 850)]),
                           (sl_r, [[(682, 280), (748, 600), (742, 886)], [(638, 440), (684, 700), (694, 892)]], [(788, 846), (740, 858), (690, 850)])):
        m = P.mask(dpath)
        coat(P, m, dpath, g, D, width=30, length=420, lit=-.3, shade=.62, shine=.7)
        P.line(cuff, 5, D['dark'] * .8, dry=.3, taper=(.05, .08))
        P.line([(x, y + 7) for x, y in cuff], 3.5, G['body'], dry=.5, alpha=.95, taper=(.05, .08))
    mb = P.mask(body)
    gb = [[(204, 262), (346, 216)], [(696, 262), (554, 216)],
          [(236, 330), (262, 660), (262, 930)], [(350, 260), (354, 930)], [(450, 262), (450, 940)], [(550, 260), (546, 930)],
          [(664, 330), (638, 660), (638, 930)]]
    coat(P, mb, body, gb, D, width=38, length=420, lit=-.4, shade=.55, shine=.8)
    P.line(bez((212, 318), (240, 396), (258, 450), (264, 540), 16), 5, D['dark'] * .78, dry=.25, alpha=.95)
    P.line(bez((688, 318), (660, 396), (642, 450), (636, 540), 16), 5, D['dark'] * .78, dry=.25, alpha=.95)
    # inside of the collar stand
    ins = 'M 372 226 C 410 246 490 246 528 226 L 462 270 L 438 270 Z'
    P.fill(P.mask(ins), [[(372, 232), (450, 250), (528, 232)]], D['dark'] * .62, width=18, length=200, overshoot=1, dry=.15, along=0)
    # waistband, brushed across
    wb = 'M 258 884 C 350 900 550 900 642 884 L 640 932 C 550 948 350 948 260 932 Z'
    mw = P.mask(wb)
    gw = [[(258, 908), (450, 924), (642, 908)]]
    P.fill(mw, gw, D['dark'], width=24, length=300, overshoot=2, dry=.2, along=0)
    P.fill(mw, gw, D['body'], width=18, length=260, coverage=.6, dry=.45, overshoot=2)
    # collar leaves
    col_l = 'M 352 210 C 322 226 300 250 286 278 L 340 338 L 440 268 C 420 240 390 220 352 210 Z'
    col_r = 'M 548 210 C 578 226 600 250 614 278 L 560 338 L 460 268 C 480 240 510 220 548 210 Z'
    for dpath, g in ((col_l, [[(352, 214), (300, 270), (340, 334)], [(436, 268), (340, 330)]]), (col_r, [[(548, 214), (600, 270), (560, 334)], [(464, 268), (560, 330)]])):
        m = P.mask(dpath)
        P.fill(m, g, D['body'], width=22, length=200, overshoot=2, dry=.15, alpha=1, along=0)
        P.fill(m, g, D['light'], width=17, length=180, coverage=.75, dry=.4, overshoot=2, streak=D['pale'], streak_p=.3)
        P.edge(dpath, 5, D['dark'] * .8, inset=2, dry=.25, seg=(120, 200))
        P.edge(dpath, 3, G['body'], inset=9, dry=.5, seg=(120, 200), skip=.1)
    # topstitching in the violet's gold: yoke, placket, pocket flaps, side panels, waistband
    gold = dict(dry=.4, alpha=1, tone=.08, taper=(.04, .08))
    P.line([(216, 440), (330, 462), (436, 466)], 4.5, G['body'], **gold)
    P.line([(684, 440), (570, 462), (464, 466)], 4.5, G['body'], **gold)
    for x in (436, 464):
        P.line([(x, 300), (x, 600), (x, 886)], 4.5, G['body'], **gold)
    for x0, x1 in ((290, 402), (498, 610)):
        P.line([(x0, 480), (x0 + 2, 536), ((x0 + x1) / 2, 566), (x1 - 2, 536), (x1, 480)], 4.5, G['body'], **gold)
        P.line([(x0, 484), (x1, 484)], 3.5, D['dark'] * .8, dry=.3, taper=(.05, .05))
        P.line([(x0 + 10, 572), (x0 + 24, 884)], 4, G['body'], **gold)
        P.line([(x1 - 10, 572), (x1 - 24, 884)], 4, G['body'], **gold)
        P.dab((x0 + x1) / 2, 530, 8, G['light'], streak=G['body'], streak_p=.4, body=1.5)
    P.line([(262, 888), (450, 904), (638, 888)], 4.5, G['body'], **gold)
    for by in (340, 430, 520, 610, 700, 790, 912):
        P.dab(450, by, 9, G['light'], streak=G['body'], streak_p=.4, body=1.5)
    for bx in (150, 750):
        P.dab(bx, 872, 7, G['light'], body=1.5)
    return P


def skirt(S=1):
    P = Painting(W, H, seed=41, scale=S)
    hanger(P, y=HY, half=0, drop=0)
    P.line([(292, 158), (450, 152), (608, 158)], 8, INK['body'], dry=.15, taper=(.05, .08))
    d = ('M 308 262 C 380 254 520 254 592 262 L 600 318 C 646 520 712 820 754 1040 '
         'C 640 1086 260 1086 146 1040 C 188 820 254 520 300 318 Z')
    m = P.mask(d)
    fan = [[(306 + i * 48, 300), (306 + i * 48 + (i - 3) * 27, 600), (306 + i * 48 + (i - 3) * 63, 1070)] for i in range(7)]
    u = lateral(m)
    P.fill(m, fan, G['dark'], width=44, length=560, overshoot=3, alpha=1, dry=.1, along=0, stroke_tone=.05)
    P.fill(m, fan, G['body'], width=36, length=520, overshoot=4, dry=.3, streak=G['body'], streak_p=.25, along=.16)
    P.edge(d, 16, G['body'], dry=.3, skip=.2)
    # pleats: every fold has a lit face and a shadowed return
    ph = (u * 7.0) % 1.0
    low = np.clip((P.Y - 330) / 160, 0, 1)
    nz = P.noise(40, .45)
    P.fill(m, fan, G['dark'] * .72, width=13, length=600, coverage=.9, dry=.3, alpha=.92, overshoot=2, where=low * band(ph, .92, .1))
    P.fill(m, fan, G['light'], width=15, length=520, coverage=.7, dry=.5, alpha=.9, overshoot=2, where=low * band(ph, .3, .16) * (u < .5) * nz)
    P.fill(m, fan, G['dark'] * .82, width=30, length=500, coverage=.5, dry=.4, alpha=.6, overshoot=2, where=band(u, .85, .25))
    # waistband in violet, brushed across, with one gold button
    wb = 'M 304 252 C 380 244 520 244 596 252 L 602 322 C 520 332 380 332 298 322 Z'
    mw = P.mask(wb)
    gw = [[(300, 288), (450, 282), (600, 288)]]
    P.fill(mw, gw, V['dark'], width=30, length=320, overshoot=2, alpha=1, dry=.1, along=0)
    P.fill(mw, gw, V['body'], width=24, length=300, overshoot=2, dry=.35, streak=V['light'], streak_p=.2)
    P.dab(450, 288, 11, G['light'], streak=G['body'], streak_p=.3, body=1.5)
    # the clips bite the waistband
    for x in (330, 570):
        P.line([(x, 152), (x, 268)], 12, INK['body'], dry=.1, taper=(.1, .12))
    P.line(bez((150, 1040), (270, 1086), (630, 1086), (750, 1040), 30), 8, G['dark'] * .8, dry=.35, alpha=.9, taper=(.04, .06))
    return P


ALL = dict(slip=slip, blazer=blazer, denim=denim, skirt=skirt)
