import sys
from PIL import Image
import numpy as np

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def cut(src, dst, pad=24, max_side=1600):
    im = Image.open(src).convert('RGB')
    arr = np.asarray(im).astype(np.float32) / 255.0
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    excess = g - np.maximum(r, b)
    alpha = 1.0 - smoothstep(0.06, 0.36, excess)
    # despill green on partially/fully kept edge pixels
    mx = np.maximum(r, b)
    g_clean = np.where(excess > 0, np.minimum(g, mx * 1.02 + 0.015), g)
    arr[..., 1] = g_clean
    ys, xs = np.where(alpha > 0.04)
    if len(xs) == 0:
        raise SystemExit('empty cutout ' + src)
    x0 = max(0, xs.min() - pad); x1 = min(arr.shape[1], xs.max() + pad + 1)
    y0 = max(0, ys.min() - pad); y1 = min(arr.shape[0], ys.max() + pad + 1)
    rgba = np.dstack([arr * 255.0, alpha[..., None] * 255.0]).clip(0, 255).astype(np.uint8)
    out = Image.fromarray(rgba, 'RGBA').crop((x0, y0, x1, y1))
    if max(out.size) > max_side:
        k = max_side / max(out.size)
        out = out.resize((round(out.width * k), round(out.height * k)), Image.LANCZOS)
    out.save(dst, 'WEBP', quality=95, method=6)
    # dark background preview for self-check
    bg = Image.new('RGB', out.size, (20, 21, 26))
    bg.paste(out, (0, 0), out)
    prev = dst.rsplit('.', 1)[0] + '-on-dark.jpg'
    bg.save(prev, quality=90)
    print(dst, out.size, 'coverage', round(float((alpha > 0.5).mean()), 3))

if __name__ == '__main__':
    cut(sys.argv[1], sys.argv[2])
