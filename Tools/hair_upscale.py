"""Hair cards' textures four times larger, for close-ups (user 12-11: "1" - the hair).

ROE draws every head of hair from 512 px maps: a per-character colour map whose alpha cuts the strands out, and three maps
all characters share (pc_common_hair_rgbx_MGA: per-strand occlusion / core / shade, _Normal, _Shift).  A strand is one or
two pixels wide there, so from close by the hair is a few thick wires.  This makes 2048 px copies:

  colour (RGB)                     4x-UltraSharp (ESRGAN) - the game's colour, sharper
  colour alpha, MGA channels       the same network on each mask as a grey picture: the strands' edges come out crisp and
                                   thin instead of the blur a plain resize gives (the detail between them is invented -
                                   these are game textures, not new drawings)
  normal map                       plain Lanczos, renormalised (a network trained on photos must not paint normals)
  shift noise                      left as it is (a 128 px tiled noise; nothing to gain)

The copies go to Import/_local/hair_x4/<texture name>.png - the game's pictures, so never in the repository; import_slice.py
brings them in as <name>_x4 beside the originals and the hair instances made from them take those.

    python Tools/hair_upscale.py pc_a_nk_hair_rgbx_Albedo [pc_g_nk_hair_rgbx_Albedo ...] [--common] [--esrgan E:/tools/upscale]
    python Tools/hair_upscale.py --all       (every *_hair_rgbx_Albedo in the cache + the common maps)
"""
import argparse
import glob
import os
import sys
import time

import numpy as np
from PIL import Image

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.environ.get("ROE_HQ_CACHE", r"E:\game_export\RiseOfEros\_meta\_hq_materials")
OUT = os.path.join(PROJECT, "Import", "_local", "hair_x4")
COMMON_MASKS = ("pc_common_hair_rgbx_MGA",)
COMMON_NORMAL = "pc_common_hair_rgbx_Normal"


def grey_through(net, esrgan, channel):
    """One mask channel (HxW uint8) through the colour network as a grey picture -> 4Hx4W uint8."""
    x = channel.astype(np.float32) / 255.0
    rgb = np.repeat(x[..., None], 3, axis=2)
    y = esrgan.upscale_rgb(net, rgb).mean(axis=2)
    return (np.clip(y, 0, 1) * 255.0 + 0.5).astype(np.uint8)


def colour_map(net, esrgan, name):
    src = os.path.join(CACHE, "textures", name + ".png")
    im = Image.open(src).convert("RGBA")
    a = np.asarray(im)
    rgb = esrgan.upscale_rgb(net, a[..., :3].astype(np.float32) / 255.0)
    out = np.dstack([(rgb * 255.0 + 0.5).astype(np.uint8), grey_through(net, esrgan, a[..., 3])])
    return Image.fromarray(out, "RGBA")


def mask_map(net, esrgan, name):
    im = Image.open(os.path.join(CACHE, "textures", name + ".png"))
    a = np.asarray(im.convert("RGBA"))
    chans = [grey_through(net, esrgan, a[..., i]) for i in range(3)]
    if im.mode == "RGBA":
        chans.append(grey_through(net, esrgan, a[..., 3]))
        return Image.fromarray(np.dstack(chans), "RGBA")
    return Image.fromarray(np.dstack(chans), "RGB")


def normal_map(name):
    base = os.path.join(CACHE, "textures", name)
    src = base + "__nrm.png" if os.path.isfile(base + "__nrm.png") else base + ".png"
    im = Image.open(src).convert("RGB")
    big = im.resize((im.size[0] * 4, im.size[1] * 4), Image.LANCZOS)
    n = np.asarray(big).astype(np.float32) / 127.5 - 1.0
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    return Image.fromarray(((n + 1.0) * 127.5 + 0.5).clip(0, 255).astype(np.uint8), "RGB"), os.path.basename(src)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="colour maps by texture name (pc_a_nk_hair_rgbx_Albedo)")
    ap.add_argument("--common", action="store_true", help="also the shared MGA and normal maps")
    ap.add_argument("--all", action="store_true", help="every hair colour map in the cache, and the shared maps")
    ap.add_argument("--esrgan", default=r"E:\tools\upscale", help="folder of esrgan.py and models\\")
    ap.add_argument("--model", default="4x-UltraSharp.pth")
    ap.add_argument("--force", action="store_true", help="redo files that are there already")
    args = ap.parse_args()

    names = list(args.names)
    if args.all:
        names += sorted(os.path.splitext(os.path.basename(p))[0]
                        for p in glob.glob(os.path.join(CACHE, "textures", "*_hair_rgbx_Albedo.png")))
    common = args.common or args.all
    if not names and not common:
        ap.error("nothing to do: name a colour map, or --common / --all")

    sys.path.insert(0, args.esrgan)
    import esrgan
    net = esrgan.load_model(os.path.join(args.esrgan, "models", args.model))
    os.makedirs(OUT, exist_ok=True)

    def done(name):
        return not args.force and os.path.isfile(os.path.join(OUT, name + ".png"))

    t0 = time.time()
    for name in dict.fromkeys(names):
        if done(name):
            print("  %s: there" % name)
            continue
        colour_map(net, esrgan, name).save(os.path.join(OUT, name + ".png"), compress_level=6)
        print("  %s: colour + alpha" % name)
    if common:
        for name in COMMON_MASKS:
            if not done(name):
                mask_map(net, esrgan, name).save(os.path.join(OUT, name + ".png"), compress_level=6)
                print("  %s: mask channels" % name)
        if not done(COMMON_NORMAL):
            im, src = normal_map(COMMON_NORMAL)
            im.save(os.path.join(OUT, COMMON_NORMAL + ".png"), compress_level=6)
            print("  %s: Lanczos from %s" % (COMMON_NORMAL, src))
    print("%s (%.0f s)" % (OUT, time.time() - t0))


if __name__ == "__main__":
    main()
