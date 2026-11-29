"""Effect textures with the game's block compression baked in, smoothed: Import/<slice>/fx/textures_smooth/.

    python Tools/fx_deblock.py Import/<slice> [--threshold 1.4]      (make_showcase.py runs it too)

The game's effect masks are 128 - 256 px and block-compressed (DXT: each 4 x 4 block one straight gradient between two
values).  The PNGs decoded from its bundles carry those blocks, and on a particle that fills the picture - a splash at the
lens in g08's ultimate - a texel is 4 - 8 px and a block a square 20 - 30 px wide, the edge of every splash a staircase.
A texture whose steps sit on the 4 px grid gets a smoothed copy at twice the size: the mean step across the block borders
over the mean step inside them is ~1.0 for a picture without blocks and ~2 for the noise masks (g08: 18 of 46 above 1.4).
The copy is the original enlarged (bicubic) and blurred by a little more than one of its texels - the masks are soft noise,
nothing in them is that fine - with the texture's own wrap (a tiled mask stays seamless).  mishi_fx imports a copy, when
there is one, in place of the original (and every effect texture as BC7, not DXT: no new blocks over the smoothed ones).
System Python with numpy and Pillow.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

THRESHOLD = 1.4
SCALE = 2
SIGMA = 1.2          # texels of the original


def block_ratio(channel):
    """The mean step across the 4 px block borders over the mean step inside the blocks (both directions)."""
    dx = np.abs(np.diff(channel, axis=1))
    dy = np.abs(np.diff(channel, axis=0))
    across = dx[:, 3::4].mean() + dy[3::4, :].mean()
    inside = np.delete(dx, np.s_[3::4], axis=1).mean() + np.delete(dy, np.s_[3::4], axis=0).mean()
    return across / inside if inside > 0.15 else 1.0       # (a flat channel has no blocks to speak of)


def blockiness(img):
    a = np.asarray(img.convert("RGBA"), np.float32)
    return max(block_ratio(a[..., :3].mean(axis=2)), block_ratio(a[..., 3]))


def blur(a, sigma):
    """A Gaussian blur of a float picture (separable; the edges as they are - the caller pads)."""
    r = max(1, int(3 * sigma + 0.5))
    x = np.arange(-r, r + 1, dtype=np.float32)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= k.sum()
    a = np.pad(a, ((r, r), (r, r)), mode="edge")
    a = sum(k[i] * a[:, i:i + a.shape[1] - 2 * r] for i in range(2 * r + 1))
    return sum(k[i] * a[i:i + a.shape[0] - 2 * r, :] for i in range(2 * r + 1))


def smoothed(img, wrap_u=True, wrap_v=True):
    """The picture twice the size, its block borders blurred away; edges continued as the texture wraps."""
    a = np.asarray(img.convert("RGBA"), np.float32)
    h, w = a.shape[:2]
    pad = 8
    a = np.pad(a, ((pad, pad), (0, 0), (0, 0)), mode="wrap" if wrap_v else "edge")
    a = np.pad(a, ((0, 0), (pad, pad), (0, 0)), mode="wrap" if wrap_u else "edge")
    out = []
    for k in range(4):
        ch = Image.fromarray(np.ascontiguousarray(a[..., k]), mode="F").resize(((w + 2 * pad) * SCALE, (h + 2 * pad) * SCALE), Image.BICUBIC)
        ch = blur(np.asarray(ch, np.float32), SIGMA * SCALE)
        out.append(ch[pad * SCALE:(pad + h) * SCALE, pad * SCALE:(pad + w) * SCALE])
    return Image.fromarray(np.clip(np.stack(out, axis=2) + 0.5, 0, 255).astype(np.uint8), "RGBA")


def run(slice_dir, threshold=THRESHOLD, quiet=False):
    fx = os.path.join(slice_dir, "fx")
    src = os.path.join(fx, "textures")
    if not os.path.isdir(src):
        return []
    info = {}
    if os.path.isfile(os.path.join(fx, "fx_textures.json")):
        with open(os.path.join(fx, "fx_textures.json"), encoding="utf-8") as f:
            info = json.load(f)
    dst = os.path.join(fx, "textures_smooth")
    done = []
    for name in sorted(os.listdir(src)):
        if not name.lower().endswith(".png"):
            continue
        path = os.path.join(src, name)
        out = os.path.join(dst, name)
        img = Image.open(path)
        r = blockiness(img)
        if r < threshold:
            if os.path.isfile(out):
                os.remove(out)              # (no longer counted as blocky: the original again)
            continue
        if not os.path.isfile(out) or os.path.getmtime(out) < os.path.getmtime(path):
            os.makedirs(dst, exist_ok=True)
            meta = info.get(name) or {}
            smoothed(img, meta.get("wrap_u", "Repeat") != "Clamp", meta.get("wrap_v", "Repeat") != "Clamp").save(out)
        done.append((name, r))
    if not quiet:
        print("effect textures with the game's blocks smoothed: %d (%s)" % (len(done), ", ".join("%s %.1f" % (n[:-4], r) for n, r in done[:6])
                                                                         + (" ..." if len(done) > 6 else "")))
    return done


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    threshold = float(sys.argv[sys.argv.index("--threshold") + 1]) if "--threshold" in sys.argv else THRESHOLD
    run(args[0].rstrip("/\\"), threshold)


if __name__ == "__main__":
    main()
