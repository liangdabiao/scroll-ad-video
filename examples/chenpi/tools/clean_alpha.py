"""清理生图透明底 PNG 的微弱背景残影（alpha 7~10 的雾底），裁边并导出 WebP。

用法：python tools/clean_alpha.py input.png output.webp
"""
import sys
import numpy as np
from PIL import Image


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def main(src, dst, max_side=1400):
    im = Image.open(src).convert("RGBA")
    arr = np.asarray(im).astype(np.float32)
    a = arr[..., 3] / 255.0
    # 低于 6% 的底雾直接归零，6%~22% 平滑过渡保留真实羽化边缘
    clean_a = smoothstep(0.06, 0.22, a) * a
    arr[..., 3] = np.clip(clean_a * 255.0, 0, 255)
    out = Image.fromarray(arr.astype(np.uint8), "RGBA")
    bbox = out.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    pad = 20
    l, t, r, b = bbox
    out = out.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad)))
    if max(out.size) > max_side:
        k = max_side / max(out.size)
        out = out.resize((round(out.width * k), round(out.height * k)), Image.LANCZOS)
    out.save(dst, "WEBP", quality=94, method=6)
    print(dst, out.size)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
