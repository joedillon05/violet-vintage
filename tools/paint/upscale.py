"""Upscales the logo's painted violet 4x with EDSR, then settles it at the requested width.

Needs opencv-contrib-python-headless (4.x) and EDSR_x4.pb from https://github.com/Saafke/EDSR_Tensorflow
in tools/paint/models/. Usage: python upscale.py ../../assets/brand/violet.png ../source/violet-master.png 1600
"""
import os, sys, numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
src, out, outw = sys.argv[1], sys.argv[2], int(sys.argv[3])
scale = 4
im = np.array(Image.open(src).convert('RGBA')).astype(np.float32)
rgb, a = im[..., :3], im[..., 3] / 255.0
# bleed colour outward so fully transparent pixels carry their neighbour's paint, not black
has = a > 0.04
idx = ndi.distance_transform_edt(~has, return_distances=False, return_indices=True)
rgb = np.where(has[..., None], rgb, rgb[idx[0], idx[1]]).astype(np.uint8)
soft = cv2.bilateralFilter(rgb, 5, 10, 3)            # calm the palette dither before the network sees it
sr = cv2.dnn_superres.DnnSuperResImpl_create()
sr.readModel(os.path.join(os.path.dirname(__file__), 'models', f'EDSR_x{scale}.pb')); sr.setModel('edsr', scale)
up = cv2.cvtColor(sr.upsample(cv2.cvtColor(soft, cv2.COLOR_RGB2BGR)), cv2.COLOR_BGR2RGB).astype(np.float32)
h, w = up.shape[:2]
lz = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
mix = 0.62 * up + 0.38 * lz                           # network for edges, plain resize for the paint's tooth
au = cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC)
au = cv2.GaussianBlur(au, (0, 0), 1.2)
au = np.clip((au - 0.5) * 1.35 + 0.5, 0, 1)
oh = round(outw * h / w)
mix = cv2.resize(mix, (outw, oh), interpolation=cv2.INTER_AREA)
au = cv2.resize(au, (outw, oh), interpolation=cv2.INTER_AREA)
blur = cv2.GaussianBlur(mix, (0, 0), 1.1)
mix = np.clip(mix + 0.35 * (mix - blur), 0, 255)       # light unsharp
res = np.dstack([mix, au * 255]).round().astype(np.uint8)
Image.fromarray(res, 'RGBA').save(out)
print(res.shape)
