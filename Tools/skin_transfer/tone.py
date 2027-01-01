"""python Tools/skin_transfer/tone.py <corr.npz> <material> <albedo.png> --uv-cm N [--base R,G,B] [--target L,a,b]
                                     [--sigma-cm 1.5] [--size 1024] [--set female] [--pack DIR] [--out DIR] [--preview DIR]

The skin's colour made real (user 12-13: "人物皮肤颜色还能再想办法真实一点么").  Writes <material>_hm_t.png: a slow colour
factor over the material's own colour map (RGB, 128 = 1, 255 = 2; linear).  The game's map x the factor = a skin whose
colour over centimetres is a real skin's, and whose finer picture is still the game's own.

What the game paints is a toy's skin: her nude body's albedo is L* 82, a* 21, b* 15 (hue 36 degrees: pink), her face's
L* 82, a* 13, b* 13 - measured over the skin's texels.  Real skin, measured with a spectrophotometer (Xiao et al. 2017,
Skin Research and Technology 23(1) 21-29, 202 Chinese, D65): inner arm L* 60.9 (SD 3.4) a* 7.0 b* 15.0, cheek 58.9 / 11.4 /
14.2, forehead 56.4 / 11.7 / 16.3 - a lighter skin is lighter, not pinker; the face is redder than the body, not paler.

How:
  T  the pack's photographed skin (Hanmen NEXT-GEN, the HS2 body it was painted for - correspond.py) at every texel of the
     material: redder knees, knuckles, soles, ears, nose and cheeks, whiter where the sun never comes.  Its tone is moved to
     --target (CIELAB, default L* 71, a* 9.5, b* 15: a fair skin - the measured inner arm's lightness + 3 SD, its hue) by
     one factor for the pack's body, taken from its median, and its head to --face-target (default L* 69.5, a* 11.5,
     b* 15: the measured cheek's and forehead's redness - a face is redder than a body; the pack's head is not).  The
     factors are the same for every material: a face and a body toned alike meet at the neck as the pack's do.
  L  the game's own colour, the same way: both are averaged over --sigma-cm of skin round each texel (a Gaussian in the
     material's layout), leaving out what the game paints as its own (bake.py's own_marks: an areola, the navel, the lips,
     the eyes' make-up, the scalp) and where the pack's picture has a feature of its own (its lips, nipples, eyes).
  factor = T / L, carried out past the islands' borders (bake.pad) for the texture's filtering.
So at a scale over the sigma the colour is the pack's, toned; under it the game's picture stays as it was, and a feature
of its own keeps its contrast with the skin round it (an areola stays as much darker and redder than the breast as it was).

A texel whose point on the pack's body is far off (an ear's inside, a nail) takes the factor of the skin round it.
--preview: <material>_tone_before.jpg / _after.jpg (the colour map x base colour, and x the factor) and the numbers.
"""
import argparse
import os
import sys
import time

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bake import FAR, own_marks, pad  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
# the pack's colour maps by part (1 its body, 2 its head) - the same pictures bake.py takes the fine colour from
DIFFUSE = {"female": {1: "cf_nextgen_body_02_t.png", 2: "cf_nextgen_head_00_00_t.png"},
           "male": {1: "SSA_male_body.png"}}
M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
WHITE = np.array([0.95047, 1.0, 1.08883])


def to_lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def to_srgb(l):
    l = np.clip(np.asarray(l, np.float32), 0.0, 1.0)
    return np.where(l <= 0.0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - 0.055)


def lab(rgb):
    xyz = np.asarray(rgb, np.float64) @ M.T / WHITE
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def from_lab(L, a, b):
    fy = (L + 16) / 116
    inv = lambda f: f ** 3 if f > 6 / 29 else 3 * (6 / 29) ** 2 * (f - 4 / 29)
    return np.linalg.solve(M, np.array([inv(fy + a / 500), inv(fy), inv(fy - b / 200)]) * WHITE)


def box(img, r):
    """Mean over (2r+1) squares, zeros outside the picture (the weights' blur divides that out)."""
    if r < 1:
        return img
    out = img
    for axis in (0, 1):
        c = np.cumsum(np.pad(out, [(r + 1, r) if a == axis else (0, 0) for a in range(out.ndim)]), axis=axis, dtype=np.float64)
        hi = np.take(c, np.arange(2 * r + 1, c.shape[axis]), axis=axis)
        lo = np.take(c, np.arange(0, c.shape[axis] - 2 * r - 1), axis=axis)
        out = ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return out


def gauss(img, sigma):
    """Three box passes ~ a Gaussian of this sigma (pixels)."""
    r = max(int(round((np.sqrt(4.0 * sigma * sigma + 1.0) - 1.0) / 2.0)), 0)
    for _ in range(3):
        img = box(img, r)
    return img


def masked_mean(img, weight, sigma):
    """Each pixel: the weighted mean of img round it (a Gaussian), and how much weight was there."""
    w = gauss(weight, sigma)
    if img.ndim == 3:
        return gauss(img * weight[..., None], sigma) / np.maximum(w, 1e-6)[..., None], w
    return gauss(img * weight, sigma) / np.maximum(w, 1e-6), w


def extend_factors(factor, weight, domain, sigma):
    """Keep measured skin factors and fill gaps, including islands with no reference colour."""
    thin = weight < 0.05
    if not thin.any():
        return factor
    valid = domain & ~thin
    if not valid.any():
        return np.ones_like(factor)

    # Even the wider filter has finite reach. The centre of the man's face has no
    # samples at all, so fade to the material's typical gain as support runs out.
    wide, support = masked_mean(factor, valid.astype(np.float32), sigma * 4.0)
    typical = np.median(factor[valid], axis=0)
    t = np.clip(support[thin, None] / 0.05, 0.0, 1.0)
    t = t * t * (3.0 - 2.0 * t)
    out = factor.copy()
    out[thin] = typical + t * (np.clip(wide[thin], 0.2, 2.0) - typical)
    return out


def sample(img, u, v):
    """img (h, w, c) at UV (v up), bilinear."""
    h, w = img.shape[:2]
    x = np.clip(u * w - 0.5, 0.0, w - 1.001)
    y = np.clip((1.0 - v) * h - 0.5, 0.0, h - 1.001)
    x0, y0 = x.astype(np.int32), y.astype(np.int32)
    fx, fy = (x - x0)[:, None].astype(np.float32), (y - y0)[:, None].astype(np.float32)
    a, b, c, d = img[y0, x0], img[y0, x0 + 1], img[y0 + 1, x0], img[y0 + 1, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def pack_picture(path, work=2048):
    """The pack's colour map, linear, at `work` px, and where it shows a feature of its own (lips, a nipple, an eye: redder
    or darker than its skin 3 cm round - its ears' and knees' slow redness is skin).  Kept beside the map as
    _cache_<name>_<work>.npz (an 8K picture takes seconds to read; tone_all.py reads it for every material)."""
    cache = os.path.join(os.path.dirname(path), "_cache_%s_%d.npz" % (os.path.splitext(os.path.basename(path))[0], work))
    if os.path.isfile(cache) and os.path.getmtime(cache) >= os.path.getmtime(path):
        c = np.load(cache)
        return c["rgb"], c["feat"], float(c["k"])
    rgb, feat, k = pack_picture_made(path, work)
    np.savez(cache, rgb=rgb, feat=feat, k=k)
    return rgb, feat, k


def pack_picture_made(path, work):
    im = Image.open(path).convert("RGB")
    k = im.size[0] / float(work)
    a = np.asarray(im.resize((work, work), Image.BOX), np.float32) / 255.0
    rgb = to_lin(a)
    r, g = a[..., 0], a[..., 1]
    red = (r - g) / np.maximum(r, 1e-3)
    lum = a.mean(2)
    skin = lum > 0.25
    sig = work / 60.0                                       # (the pack's body map is ~160 cm across: ~3 cm; the head's ~1 cm)
    red_round, _ = masked_mean(red, skin.astype(np.float32), sig)
    lum_round, _ = masked_mean(lum, skin.astype(np.float32), sig)
    feat = np.maximum(np.clip((red - red_round - 0.07) / 0.04, 0, 1), np.clip((lum_round - lum - 0.10) / 0.08, 0, 1))
    feat = np.clip(gauss(feat, work / 400.0) * 2.0, 0, 1)   # (with a soft rim)
    del im
    return rgb, feat.astype(np.float32), k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("corr")
    ap.add_argument("material")
    ap.add_argument("albedo", help="the material's own colour map (the game's _BaseMap)")
    ap.add_argument("--uv-cm", type=float, required=True, help="what a unit of the material's UV covers on the body, cm")
    ap.add_argument("--base", default="1,1,1", help="the material's _BaseColor (sRGB, as the game's data has it)")
    ap.add_argument("--target", default="71,9.5,15", help="CIELAB the pack's body skin is toned to (its median)")
    # a face is redder than a body (Xiao 2017: cheek a* 11.4, forehead 11.7 against the inner arm's 7.0, and 2 - 4 L* darker);
    # the pack's head is not (its median a* 11.1 against its body's 11.7) - its head gets its own factor to this.  Where the
    # pack's head meets its body (the neck) the two factors pass into each other over the averaging's few centimetres.
    ap.add_argument("--face-target", default="69.5,11.5,15", help="CIELAB the pack's head skin is toned to ('' : the body's factor)")
    ap.add_argument("--sigma-cm", type=float, default=1.5)
    ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--set", default="female", choices=sorted(DIFFUSE))
    ap.add_argument("--pack", default=os.path.join(HERE, "..", "..", "_work", "hs2", "pack"))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "..", "Import", "_local", "skin"))
    ap.add_argument("--preview", default="")
    a = ap.parse_args()
    t0 = time.time()
    n_out = a.size

    corr = np.load(a.corr)
    part_full, uv_full, far_full = corr["part"], corr["uv"], corr["far"]
    n = part_full.shape[0]
    step = max(n // n_out, 1)
    s = slice(step // 2, None, step)
    part = np.where(far_full[s, s] > FAR, 0, part_full[s, s]).astype(np.uint8)
    domain = part_full[s, s] > 0                            # the material's skin (the far places too: they are its own)
    uv = uv_full[s, s]
    own = own_marks(a.albedo, part_full, n, a.uv_cm)[s, s]
    del uv_full, far_full

    base = to_lin(np.array([float(x) for x in a.base.split(",")]))
    alb = np.asarray(Image.open(a.albedo).convert("RGB").resize((n_out, n_out), Image.BOX), np.float32) / 255.0
    A = to_lin(alb) * base
    # what is not skin-coloured at all - the face map's dark grey under the hair, brows, a patch of hair: the game's colour
    # stays there (factor 1), and it is no part of the skin round anything (in the first run the scalp's grey, toned like
    # skin, came out a lighter grey, and as "skin round the ear" it whitened the ear)
    ns = np.clip((0.50 - alb.mean(2)) / 0.12, 0.0, 1.0)
    # ... and hair-coloured: a scalp painted the hair's own colour (Luf's face map: a mid brown-grey, too light for the line
    # above - toned like skin it came out a lighter, skin-coloured scalp): darker AND less red than the skin (its light
    # texels' median).  A lip or an areola is redder: they stay features of the skin.
    lum = alb.mean(2)
    red = (alb[..., 0] - alb[..., 1]) / np.maximum(alb[..., 0], 1e-3)
    light = (part_full[s, s] > 0) & (lum > 0.6)
    if light.sum() > 100:
        lum0, red0 = float(np.median(lum[light])), float(np.median(red[light]))
        hair = np.clip((red0 - red - 0.03) / 0.03, 0.0, 1.0) * np.clip((lum0 - lum - 0.10) / 0.08, 0.0, 1.0)
        ns = np.maximum(ns, hair)
    ns = np.clip(gauss(ns, max(0.2 * n_out / a.uv_cm, 1.0)) * 1.5, 0.0, 1.0)

    # the pack's colour at every texel, and where its own features fall
    T_raw = np.zeros((n_out, n_out, 3), np.float32)
    pack_feat = np.zeros((n_out, n_out), np.float32)
    gains = {}
    for k, name in DIFFUSE[a.set].items():
        rgb, feat, _ = pack_picture(os.path.join(a.pack, name))
        # a factor per part of the pack: its skin's median -> the target (the body's; the head's own, or the body's factor)
        skin = (feat < 0.1) & (rgb.mean(2) > 0.1)
        med = np.median(rgb[skin], 0)
        want = a.target if k == 1 or not a.face_target else a.face_target
        if k == 2 and not a.face_target:
            gains[k] = gains[1]
        else:
            tgt = from_lab(*[float(x) for x in want.split(",")])
            gains[k] = (tgt / med).astype(np.float32)
        print("  pack %s median lin %s (L*a*b* %s) -> L*a*b* %s: factor %s" % (
            "body" if k == 1 else "head", np.round(med, 3), np.round(lab(med), 1), want, np.round(gains[k], 3)))
        m = part == k
        if m.any():
            uu, vv = uv[m][:, 0].astype(np.float64), uv[m][:, 1].astype(np.float64)
            T_raw[m] = sample(rgb, uu, vv) * gains[k]
            pack_feat[m] = sample(feat[..., None], uu, vv)[:, 0]
        del rgb, feat
    if 1 not in gains:
        raise SystemExit("the pack set has no body colour map")

    # both colours averaged the same way: over skin with a point on the pack's body, not on either side's own features
    sigma = a.sigma_cm * n_out / a.uv_cm
    # (a part of the pack with no colour map of its own - the man's head - is no skin to read: it takes its neighbours' factor)
    w = (np.isin(part, list(gains)) & domain).astype(np.float32) * (1.0 - own) * (1.0 - pack_feat) * (1.0 - ns)
    L, wl = masked_mean(A, w, sigma)
    T, _ = masked_mean(T_raw, w, sigma)
    factor = np.clip(T / np.maximum(L, 1e-4), 0.2, 2.0)
    factor = extend_factors(factor, wl, domain, sigma)
    factor = factor * (1.0 - ns[..., None]) + ns[..., None]
    enc = np.clip(factor * 127.5 + 0.5, 0, 255).astype(np.uint8)
    enc = np.concatenate([enc, np.full((n_out, n_out, 1), 255, np.uint8)], 2)
    enc = pad(enc, domain, ~domain, reach=max(n_out // 16, 8))[0]
    os.makedirs(a.out, exist_ok=True)
    out = os.path.join(a.out, a.material + "_hm_t.png")
    Image.fromarray(enc).save(out, compress_level=6)

    sk = domain & (own < 0.5) & (ns < 0.5)
    before, after = A[sk], np.clip(A * factor, 0, 1)[sk]
    lb, la = lab(np.median(before, 0)), lab(np.median(after, 0))
    print("%s: %d px, sigma %.1f px (%.1f cm), skin %.1f %% (%.1f %% with a point on the pack, %.1f %% the game's own features)" % (
        a.material, n_out, sigma, a.sigma_cm, 100.0 * domain.mean(), 100.0 * (part > 0).mean(), 100.0 * (own > 0.5).mean()))
    print("  skin median  before L* %.1f a* %.1f b* %.1f (hue %.0f)  ->  after L* %.1f a* %.1f b* %.1f (hue %.0f)" % (
        lb[0], lb[1], lb[2], np.degrees(np.arctan2(lb[2], lb[1])), la[0], la[1], la[2], np.degrees(np.arctan2(la[2], la[1]))))
    labs = lab(after)
    print("  after, over the skin: L* p5-p95 %.1f-%.1f, a* %.1f-%.1f, b* %.1f-%.1f; factor median %s" % (
        np.percentile(labs[:, 0], 5), np.percentile(labs[:, 0], 95), np.percentile(labs[:, 1], 5), np.percentile(labs[:, 1], 95),
        np.percentile(labs[:, 2], 5), np.percentile(labs[:, 2], 95), np.round(np.median(factor[sk], 0), 3)))
    print("  -> %s (%.0f s)" % (out, time.time() - t0))
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        for tag, img in (("before", A), ("after", A * factor)):
            Image.fromarray((to_srgb(img) * 255 + 0.5).astype(np.uint8)).save(os.path.join(a.preview, "%s_tone_%s.jpg" % (a.material, tag)), quality=90)
        Image.fromarray((np.stack([np.maximum(own, ns), pack_feat, w], -1) * 255).astype(np.uint8)).save(os.path.join(a.preview, "%s_tone_masks.jpg" % a.material), quality=90)


if __name__ == "__main__":
    main()
