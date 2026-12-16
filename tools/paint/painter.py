"""A small bristle-brush painter.

Shapes are filled with strokes that follow guide curves. Every stroke is a bundle of
bristles, each with its own tone and its own dry gaps, and every bristle also writes
into a height buffer so the finished piece can be lit like thick paint.
"""
import math
import numpy as np
import skia
from scipy import ndimage as ndi


def violet_palette(path, lo=0.0, hi=1.0, n=4000, seed=7):
    """Paint tones lifted from the logo's violet, sorted dark to light. Gold pixels are left out."""
    from PIL import Image
    a = np.array(Image.open(path).convert('RGBA')).astype(np.float32)
    px = a[a[..., 3] > 240][:, :3]
    px = px[(px[:, 2] > px[:, 0] + 20) & (px[:, 2] > px[:, 1] * 1.45)]   # keep saturated violets, drop the gold centre and grey fringe
    lum = px @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    px = px[np.argsort(lum)]
    px = px[int(len(px) * lo):max(int(len(px) * hi), int(len(px) * lo) + 1)]
    rng = np.random.default_rng(seed)
    return px[rng.integers(0, len(px), n)]


def gold_palette(path, lo=0.0, hi=1.0, n=3000, seed=9):
    """Tones from the violet's gold centre, dark to light."""
    from PIL import Image
    a = np.array(Image.open(path).convert('RGBA')).astype(np.float32)
    px = a[a[..., 3] > 240][:, :3]
    px = px[(px[:, 0] > px[:, 2] * 1.7) & (px[:, 1] > px[:, 2] * 1.3) & (px[:, 0] > 120)]
    lum = px @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    px = px[np.argsort(lum)]
    px = px[int(len(px) * lo):max(int(len(px) * hi), int(len(px) * lo) + 1)]
    rng = np.random.default_rng(seed)
    return px[rng.integers(0, len(px), n)]


def hexrgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def bez(p0, p1, p2, p3, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3))
    return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * (t ** 2) * p2 + (t ** 3) * p3


def path_points(d, n=20):
    """Tiny SVG path reader: M L C Q Z, absolute coordinates only."""
    import re
    toks = re.findall(r'[MLCQZ]|-?\d*\.?\d+', d)
    pts, i, cur, start = [], 0, None, None
    subs = []
    while i < len(toks):
        c = toks[i]; i += 1
        if c == 'M':
            if pts: subs.append(np.array(pts)); pts = []
            cur = (float(toks[i]), float(toks[i + 1])); i += 2; start = cur; pts.append(cur)
        elif c == 'L':
            while i < len(toks) and toks[i] not in 'MLCQZ':
                cur = (float(toks[i]), float(toks[i + 1])); i += 2; pts.append(cur)
        elif c == 'C':
            while i < len(toks) and toks[i] not in 'MLCQZ':
                v = [float(x) for x in toks[i:i + 6]]; i += 6
                seg = bez(cur, v[0:2], v[2:4], v[4:6], n)
                pts.extend(map(tuple, seg[1:])); cur = (v[4], v[5])
        elif c == 'Q':
            while i < len(toks) and toks[i] not in 'MLCQZ':
                v = [float(x) for x in toks[i:i + 4]]; i += 4
                c1 = (cur[0] + 2 / 3 * (v[0] - cur[0]), cur[1] + 2 / 3 * (v[1] - cur[1]))
                c2 = (v[2] + 2 / 3 * (v[0] - v[2]), v[3] + 2 / 3 * (v[1] - v[3]))
                seg = bez(cur, c1, c2, v[2:4], n)
                pts.extend(map(tuple, seg[1:])); cur = (v[2], v[3])
        elif c == 'Z':
            pts.append(start); cur = start
    if pts: subs.append(np.array(pts))
    return subs


def resample(pts, step):
    pts = np.asarray(pts, dtype=np.float32)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    if s[-1] < 1e-3:
        return pts[:1]
    n = max(2, int(s[-1] / step) + 1)
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])], 1)


class Painting:
    def __init__(self, w, h, seed=1, scale=1):
        """w, h are design units. scale renders the same drawing at a higher pixel density."""
        self.s = scale
        self.W, self.H = w, h
        w, h = int(w * scale), int(h * scale)
        self.w, self.h = w, h
        self.Y, self.X = np.mgrid[0:h, 0:w].astype(np.float32) / scale
        self.rng = np.random.default_rng(seed)
        self.col = skia.Surface(w, h)
        self.col.getCanvas().clear(skia.ColorTRANSPARENT)
        self.hgt = skia.Surface(w, h)
        self.hgt.getCanvas().clear(skia.ColorTRANSPARENT)

    # ---- geometry helpers -------------------------------------------------
    def mask(self, d):
        """Rasterise an SVG path string to a boolean mask."""
        s = skia.Surface(self.w, self.h)
        c = s.getCanvas(); c.clear(skia.ColorTRANSPARENT)
        p = skia.Path()
        for sub in path_points(d):
            sub = sub * self.s
            p.moveTo(*map(float, sub[0]))
            for q in sub[1:]:
                p.lineTo(float(q[0]), float(q[1]))
            p.close()
        c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))
        return s.makeImageSnapshot().toarray()[..., 3] > 127

    @staticmethod
    def flow_from_guides(guides, w, h, cell=8):
        """Direction field: at each cell, the tangent of the nearest guide curve, smoothed."""
        gw, gh = w // cell + 1, h // cell + 1
        P, T = [], []
        for g in guides:
            g = resample(g, cell * 1.25)
            t = np.gradient(g, axis=0)
            t /= (np.linalg.norm(t, axis=1, keepdims=True) + 1e-6)
            P.append(g); T.append(t)
        P = np.concatenate(P); T = np.concatenate(T)
        ys, xs = np.mgrid[0:gh, 0:gw]
        q = np.stack([xs.ravel() * cell, ys.ravel() * cell], 1).astype(np.float32)
        d2 = ((q[:, None, :] - P[None, :, :]) ** 2).sum(-1)
        wgt = 1.0 / (d2 + (cell * 1.0) ** 2) ** 2
        v = (wgt[:, :, None] * T[None, :, :]).sum(1)
        v /= (np.linalg.norm(v, axis=1, keepdims=True) + 1e-6)
        return v.reshape(gh, gw, 2), cell

    # ---- one stroke ---------------------------------------------------------
    def stroke(self, pts, width, color, **kw):
        """One brush stroke, in design units."""
        self._stroke(np.asarray(pts, dtype=np.float32) * self.s, width * self.s, color, **kw)

    def _stroke(self, pts, width, color, *, tone=0.09, dry=0.25, alpha=0.95, streak=None,
               streak_p=0.12, body=1.0, taper=(0.12, 0.3), stroke_tone=0.06):
        """Lay one brush stroke along pts. color and streak are RGB triples."""
        rng = self.rng
        pts = resample(pts, min(5, max(1.5, width / 4)))
        n = len(pts)
        if n < 3:
            return
        tan = np.gradient(pts, axis=0)
        tan /= (np.linalg.norm(tan, axis=1, keepdims=True) + 1e-6)
        nor = np.stack([-tan[:, 1], tan[:, 0]], 1)
        t = np.linspace(0, 1, n)
        # pressure: quick attack, long hold, lifting tail
        a0, a1 = taper
        prof = np.clip(t / a0, 0, 1) ** 0.6 * np.clip((1 - t) / a1, 0, 1) ** 0.5
        prof = 0.35 + 0.65 * prof
        nb = max(4, int(width / 1.5))
        bw = width / nb * 1.7
        cc, hc = self.col.getCanvas(), self.hgt.getCanvas()
        color = np.asarray(color, dtype=np.float32)
        if color.ndim == 2:
            color = color[rng.integers(0, len(color))]
        base = color * (1 + rng.normal(0, stroke_tone))
        wob = rng.normal(0, 0.5, n).cumsum() * 0.12
        for i in range(nb):
            u = (i + 0.5) / nb * 2 - 1 + rng.normal(0, 0.05)
            edge = abs(u)
            k = 1 + rng.normal(0, tone) - 0.05 * edge
            c = base * k
            if streak is not None and rng.random() < streak_p:
                st = np.asarray(streak, dtype=np.float32)
                if st.ndim == 2:
                    st = st[rng.integers(0, len(st))]
                c = st * (1 + rng.normal(0, tone * 0.6))
            c = np.clip(c, 0, 255)
            al = alpha * (0.72 + 0.28 * rng.random()) * (1 - 0.25 * edge ** 3)
            off = (u * width / 2) * prof + wob * (0.5 + edge)
            line = pts + nor * off[:, None]
            # where this bristle carries paint: late start, early lift, dry skips
            s0 = int(n * rng.random() ** 1.5 * (0.16 + 0.14 * edge))
            s1 = n - int(n * rng.random() ** 1.5 * (0.22 + (0.18 + dry) * edge ** 1.5 + dry * 0.3))
            runs = [(s0, s1)]
            if rng.random() < dry * (0.5 + edge):
                g0 = int(rng.uniform(0.45, 0.9) * n); g1 = g0 + int(rng.uniform(0.03, 0.12) * n)
                runs = [(s0, min(g0, s1)), (min(g1, s1), s1)]
            hv = int(np.clip(110 + 110 * rng.random() * body, 0, 255))
            for (r0, r1) in runs:
                if r1 - r0 < 3:
                    continue
                p = skia.Path()
                seg = line[r0:r1]
                p.moveTo(float(seg[0, 0]), float(seg[0, 1]))
                for q in seg[1:]:
                    p.lineTo(float(q[0]), float(q[1]))
                pa = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=float(bw * (0.7 + 0.9 * rng.random() ** 2)),
                                StrokeCap=skia.Paint.kButt_Cap, StrokeJoin=skia.Paint.kRound_Join,
                                Color=skia.Color(int(c[0]), int(c[1]), int(c[2]), int(255 * al)))
                cc.drawPath(p, pa)
                ph = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=float(bw * 0.6),
                                StrokeCap=skia.Paint.kButt_Cap, Color=skia.Color(hv, hv, hv, int(255 * min(1, al + 0.1))))
                hc.drawPath(p, ph)

    # ---- fill a shape with strokes ------------------------------------------
    def fill(self, mask, guides, color, *, width=34, length=220, spacing=0.55, overshoot=5, coverage=1.0,
             jitter=0.5, where=None, curl=0.0, along=0.3, **kw):
        """Cover mask with strokes that follow the guides.

        where: optional float map 0..1; a seed is kept with that probability.
        """
        rng = self.rng
        sc = self.s
        width, length, overshoot = width * sc, length * sc, overshoot * sc
        guides = [np.asarray(g, dtype=np.float32) * sc for g in guides]
        flow, cell = self.flow_from_guides(guides, self.w, self.h, cell=int(8 * sc))
        sdf = ndi.distance_transform_edt(mask) - ndi.distance_transform_edt(~mask)
        H, W = mask.shape

        def dir_at(p):
            gx = min(max(int(p[0] / cell), 0), flow.shape[1] - 1)
            gy = min(max(int(p[1] / cell), 0), flow.shape[0] - 1)
            return flow[gy, gx]

        def inside(p, margin):
            x, y = int(round(p[0])), int(round(p[1]))
            if x < 0 or y < 0 or x >= W or y >= H:
                return False
            return sdf[y, x] > -margin

        step = width * spacing
        ys = np.arange(0, H, step); xs = np.arange(0, W, step)
        seeds = [(x + rng.normal(0, step * jitter), y + rng.normal(0, step * jitter)) for y in ys for x in xs]
        rng.shuffle(seeds)
        # strokes are long, so seeds only need to be dense across the flow, not along it
        keep = 1.0 if not along else min(1.0, step / (length * along))
        count = 0
        for s in seeds:
            if not inside(s, 0):
                continue
            if rng.random() > coverage * keep:
                continue
            if where is not None:
                x, y = int(np.clip(s[0], 0, W - 1)), int(np.clip(s[1], 0, H - 1))
                if rng.random() > where[y, x]:
                    continue
            L = length * rng.uniform(0.55, 1.25)
            o = overshoot * rng.uniform(0.2, 1.6)
            ang = rng.normal(0, curl)
            ca, sa = math.cos(ang), math.sin(ang)
            fwd, bwd = [np.array(s, dtype=np.float32)], []
            for sign, acc in ((1, fwd), (-1, bwd)):
                p = np.array(s, dtype=np.float32); d = 0
                while d < L / 2:
                    v = dir_at(p) * sign
                    v = np.array([v[0] * ca - v[1] * sa, v[0] * sa + v[1] * ca])
                    p = p + v * 6 * sc; d += 6 * sc
                    if not inside(p, o):
                        break
                    acc.append(p.copy())
            pts = np.array(bwd[::-1] + fwd)
            if len(pts) < 4:
                continue
            x, y = int(np.clip(s[0], 0, W - 1)), int(np.clip(s[1], 0, H - 1))
            wloc = min(width, max(width * 0.35, sdf[y, x] * 1.5 + overshoot * 2))
            self._stroke(pts, wloc * rng.uniform(0.75, 1.15), color, **kw)
            count += 1
        return count

    def edge(self, d, width, color, *, inset=None, seg=(160, 320), skip=0.0, **kw):
        """Run strokes along a shape's contour, just inside it, the way a painter cuts in an edge."""
        rng = self.rng
        inset = width * 0.42 if inset is None else inset
        kw.setdefault('dry', 0.2)
        for sub in path_points(d):
            c = resample(sub, 6)
            tan = np.gradient(c, axis=0); tan /= (np.linalg.norm(tan, axis=1, keepdims=True) + 1e-6)
            nor = np.stack([-tan[:, 1], tan[:, 0]], 1)
            # which side is inside: signed area
            area = 0.5 * np.sum(c[:-1, 0] * c[1:, 1] - c[1:, 0] * c[:-1, 1])
            c = c + nor * (inset if area > 0 else -inset)
            i, n = 0, len(c)
            while i < n - 4:
                L = int(rng.uniform(*seg) / 6)
                j = min(n, i + L)
                if rng.random() >= skip:
                    self.stroke(c[max(0, i - 3):j], width * rng.uniform(0.8, 1.15), color, **kw)
                i = j - 2

    def pulls(self, curve, width, color, *, n=4, spread=10, span=(0.0, 1.0), **kw):
        """A few overlapping strokes along one curve: a fold, a crease, a run of light."""
        rng = self.rng
        c = resample(np.asarray(curve, dtype=np.float32), 6)
        tan = np.gradient(c, axis=0); tan /= (np.linalg.norm(tan, axis=1, keepdims=True) + 1e-6)
        nor = np.stack([-tan[:, 1], tan[:, 0]], 1)
        m = len(c)
        for _ in range(n):
            a = rng.uniform(span[0], span[0] + 0.25 * (span[1] - span[0]))
            b = rng.uniform(span[1] - 0.35 * (span[1] - span[0]), span[1])
            seg = c[int(a * m):max(int(b * m), int(a * m) + 4)] + nor[int(a * m):max(int(b * m), int(a * m) + 4)] * rng.normal(0, spread)
            self.stroke(seg, width * rng.uniform(0.7, 1.2), color, **kw)

    def noise(self, scale=60, lo=0.3):
        f = ndi.gaussian_filter(self.rng.random((self.h, self.w)).astype(np.float32), scale * self.s)
        f = (f - f.min()) / (f.max() - f.min() + 1e-6)
        return lo + (1 - lo) * f

    def line(self, pts, width, color, **kw):
        """A single deliberate stroke along a given curve (seams, hems, hangers)."""
        kw.setdefault('dry', 0.15)
        self.stroke(np.asarray(pts, dtype=np.float32), width, color, **kw)

    def dab(self, x, y, r, color, **kw):
        """A short thick touch of paint, like a button."""
        rng = self.rng
        a = rng.uniform(0, math.pi)
        d = np.array([math.cos(a), math.sin(a)]) * r * 0.55
        pts = np.linspace(np.array([x, y]) - d, np.array([x, y]) + d, 8)
        self.stroke(pts, r * 2, color, dry=0.05, tone=0.06, taper=(0.3, 0.3), **kw)

    # ---- finish ---------------------------------------------------------------
    def render(self, relief=0.3, spec=0.12, light=(-0.6, -0.8)):
        col = self.col.makeImageSnapshot().toarray().astype(np.float32)[..., [2, 1, 0, 3]]   # BGRA premul -> RGBA
        a = col[..., 3:4] / 255.0
        rgb = np.where(a > 0, col[..., :3] / np.maximum(a, 1e-4), 0)
        h = self.hgt.makeImageSnapshot().toarray().astype(np.float32)
        ha = h[..., 3] / 255.0
        hv = np.where(ha > 0, h[..., 0] / np.maximum(ha, 1e-4), 0) / 255.0 * ha
        hv = ndi.gaussian_filter(hv, 0.7) + 0.25 * ndi.gaussian_filter(hv, 2.0)
        gy, gx = np.gradient(hv)
        lx, ly = light
        d = -(gx * lx + gy * ly) * 7.0
        shade = np.clip(1 + relief * d, 0.55, 1.5)[..., None]
        rgb = rgb * shade
        sp = np.clip(d - 0.55, 0, 1)[..., None] * spec * 255
        rgb = np.clip(rgb + sp, 0, 255)
        out = np.concatenate([rgb, a * 255], -1).round().astype(np.uint8)
        return out
