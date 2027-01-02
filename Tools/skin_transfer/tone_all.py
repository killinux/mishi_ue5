"""python Tools/skin_transfer/tone_all.py [--force] [--only MAT,MAT] [--dry] [--preview DIR]

Skin v0.3 for every skin the port shows (user 12-13: "所有的皮肤都加个这个v0.3吧").  Finds the skin materials the imported
slices wear (Import/*/ue_import_report.json and materials.json; skin = the game's ROE/Skin shader or a _SkinLutMap), and
for each one without a tone map (Import/_local/skin/<material>_hm_t.png; --force: all):
  1. a body that wears it - a main slice first, else a wardrobe outfit - is fitted to the pack's body once (fit.py; the
     fits already made are taken: fit_nude = eros15_07, fit_a08, fit_a06);
  2. the material's texels are matched to the pack's body (correspond.py at 2048 - plenty for a factor that changes over
     centimetres; a correspondence already made at any size is taken);
  3. tone.py writes the map, to the common folder and to every Import/_local/skin/on_<body>/ that holds this material's
     other maps (the importer takes a material's maps from one folder).
The target: a fair real skin (tone.py's defaults, Xiao et al. 2017), moved per CHARACTER by half of her own skin's
difference from Ines's in the game (the nude bodies' medians: Amano darker and cooler, Luf a little yellower) - every
outfit of one character gets the same skin.  His body: the pack's man (--set male) toward a man's skin; the dick has his
body's picture, so his body's map.  Left as they are: Fiona (Vindictus: a real skin already - L* 62-67, a* 10-15, b* 12-21)
and the teeth.
System Python (numpy, Pillow); Blender 3.6 for the fit and the correspondence.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import mishi_fbx  # noqa: E402

BLENDER = os.environ.get("MISHI_BLENDER", r"D:\Program Files\blender-3.6.15-windows-x64\blender.exe")
HQ = os.environ.get("ROE_HQ_CACHE", r"E:\game_export\RiseOfEros\_meta\_hq_materials")
HS2 = os.path.join(ROOT, "_work", "hs2")
SKIN = os.path.join(ROOT, "Import", "_local", "skin")
BODY_TARGET = (71.0, 9.5, 15.0)          # tone.py's --target / --face-target (a fair skin; a face redder than a body)
FACE_TARGET = (69.5, 11.5, 15.0)
MALE_TARGET = (62.0, 10.5, 16.0)         # a man's: darker and a little redder than her (the paper's Chinese 58.5 / 9.8 / 15.4 over both sexes)
KEEP = 0.5                               # of a character's own difference from Ines's skin
NUDE = {"a": "pc_a01_nk_body", "g": "pc_g01_nk_body", "j": "pc_j_nk_body", "m": "pc_m_nk_body",
        "h": "pc_h09_hd_skin",           # (12-19 Fen 芬妮克丝: only her battle suit h09 in the port - its skin stands for her nude body)
        "b": "pc_b01_nk_body",           # (12-26 Kart 卡蒂雅: her room's body, posture 19 - b_eros19_10)
        "c": "pc_c01_nk_body",           # (12-27 Misa 深月美咲 and Keleira 克拉拉: their rooms' bodies)
        "k": "pc_k_nk_body",
        "f": "pc_f01_nk_body",           # (01-01 Rana 奥莉拉娜: fair cool skin; her FM Baal form has its own darker tanned skin)
        "f_fm": "pc_f01_fm_nk_body",
        "d": "pc_d01_nk_body"}           # (01-02 Erin 艾琳: porcelain-fair skin, L* 84.5 a* 13.8 b* 14.8)
# how much of her own (lower) redness a character's BODY keeps: Fen's body keeps her lightness and her yellow but not her game
# skin's paler red - the redness of real skin is the same in every group measured (Xiao 2017), and at a* 7 her body read
# sallow (user 12-19: "宠溺女神的皮肤再真实一点").  Her FACE keeps her own shift: with it gone too the face took the photo
# face's flush over her pale, painted design and read blushing (user 12-19: "宠溺女神的脸v0.3的皮肤为什么有点红").
# Misa 深月美咲 (12-27): her game skin is Fen's (a* 15.9 against 15.7) - half of the difference kept would put her body at
# a* 7.1, where Fen's read sallow; as Fen's, none of it (her face keeps hers: a* 9.1, Fen's 9.0).
# (Keleira 克拉拉's body picture is Lynn's but for a mark or two - mean difference 0.12 of 255 - and so are her numbers.)
# Rana 奥莉拉娜 (01-01): fair cool skin (L* 78.6, a* 12.0, b* 11.2, 8.6 under Ines's a*) - half kept would put body at a* 5.2
# (sallow) and face at 7.2; body keeps none (a* 9.5), face keeps 0.6 (a* 8.9, matching Kart 8.9 / Fen 9.0 / Misa 9.1).
# Her FM form (魔王巴尔, pc_f01_fm_nk_body: L* 66.1, a* 20.2, b* 17.4) keeps its own tanned shift as f_fm (body 63.2/9.3/16.2).
# Erin 艾琳 (01-02): porcelain-fair skin (L* 84.5, a* 13.8, b* 14.8, 6.8 under Ines's a*) - half kept would put body at a* 6.1
# (sallow) and face at 8.1; body keeps none (a* 9.5), face keeps 0.75 (a* 9.0, matching Kart/Rana/Fen/Misa).
REDNESS_OWN = {"h": 0.0, "b": 0.0, "c": 0.0, "f": 0.0, "d": 0.0}
# Kart 卡蒂雅 (12-26): an ivory skin in the game - a* 7.8 where the others have 16-21, 12.8 under Ines's.  Half of that kept
# would put her body at a* 3.1 and her face at 5.1: grey, no living skin.  Her body: as Fen's, none of it.  Her face keeps
# 0.4 of it - a* 8.9, where Fen's face (9.0) is, the palest face the user has seen and found right.
FACE_REDNESS_OWN = {"b": 0.4, "f": 0.6, "d": 0.75}
SKIP = re.compile(r"^(fiona_|pc_common_tooth)")
FITS = {"eros15_07": "fit_nude.npz", "a08_s01": "fit_a08.npz", "a06_s01": "fit_a06.npz", "wardrobe_g_nude": "fit_g_nude.npz"}
MALE = {"material": "pc_a00_nk_body", "corr": "corr_male_MaleBody_8192.npz", "uv_cm": 180.8, "also": ["pc_a00_nk_dick"]}
# Faces whose own correspondence fails (12-13: 5 mm apart where every other face is 0.2 mm, 700 s instead of 15, the result a
# dark red face - their wardrobe FBX carry ~6 % more of the layout than the other faces), read through a face of the same
# character with the same layout (its covered texels all lie inside theirs: domain IoU 0.94) - with their own colour map.
CORR_FROM = {"pc_a11_hd_face": "corr_a13_s01_pc_a13_hd_face_2048.npz", "pc_a12_hd_face": "corr_a13_s01_pc_a13_hd_face_2048.npz",
             "pc_m03_hd_face": "corr_m02_s01_pc_m02_hd_face_2048.npz", "pc_m_nk_face": "corr_m02_s01_pc_m02_hd_face_2048.npz"}
M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
W = np.array([0.95047, 1.0, 1.08883])


def game_skins():
    out = {}
    for j in glob.glob(os.path.join(HQ, "*.json")):
        for n, m in json.load(open(j, encoding="utf-8")).get("materials", {}).items():
            tex = m.get("textures", {})
            if "@" in n or not (m.get("shader") == "ROE/Skin" or "_SkinLutMap" in tex):
                continue
            bm = tex.get("_BaseMap")
            out[n] = {"tex": bm.get("texture") if isinstance(bm, dict) else bm, "base": (m.get("colors", {}).get("_BaseColor") or [1, 1, 1])[:3]}
    return out


def worn():
    """material -> the slices that wear it (main slices first), from what each slice's bodies carry."""
    use = {}
    for d in sorted(glob.glob(os.path.join(ROOT, "Import", "*"))):
        sl = os.path.basename(d)
        rep = os.path.join(d, "ue_import_report.json")
        if sl.startswith("_") or not os.path.isfile(os.path.join(d, "female.fbx")):
            continue
        # (12-27: a slice exported and not imported yet counts too - its materials.json says what her body wears - so that a
        # new character's maps are there when her first room is imported, not one import later)
        steps = {}
        if os.path.isfile(rep):
            with open(rep, encoding="utf-8") as source:
                steps = json.load(source).get("steps", {})
        names = set(steps.get("female", {}).get("materials", []) or [])
        # A materials-only reimport replaces the old report. Wardrobe slices
        # contain only her mesh, so their material list also identifies the wearer.
        if sl.startswith("wardrobe_"):
            names.update(steps.get("materials", {}).get("from_game") or [])
        # (a main slice's last import may not have had the bodies' step: its materials.json says what her body wears)
        mj = os.path.join(d, "materials.json")
        if os.path.isfile(mj):
            with open(mj, encoding="utf-8") as source:
                names.update(k for k, v in json.load(source).items() if isinstance(v, dict) and v.get("used_by") == "female")
        for n in names:
            use.setdefault(n, []).append(sl)
    for n in use:
        # a main slice first, one with a fit already, a nude outfit (the whole body is skin there)
        use[n].sort(key=lambda s: (s.startswith("wardrobe_"), s not in FITS, not s.endswith("_nude"), s))
    return use


def lab(rgb):
    xyz = np.asarray(rgb, np.float64) @ M.T / W
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def lin(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def skin_lab(path, base):
    s = np.asarray(Image.open(path).convert("RGB").resize((512, 512), Image.BOX), np.float64).reshape(-1, 3) / 255.0
    r, g, b = s[:, 0], s[:, 1], s[:, 2]
    keep = (s.mean(1) > 0.5) & (r >= g) & (g >= b * 0.9) & ((r - b) / np.maximum(r, 1e-3) > 0.06)
    return lab(np.median(lin(s[keep]) * lin(base), 0))


def albedo_path(info, slices):
    for cand in [os.path.join(HQ, "textures", info["tex"] + ".png")] + [os.path.join(ROOT, "Import", s, "textures", info["tex"] + ".png") for s in slices]:
        if os.path.isfile(cand):
            return cand
    return None


def run(cmd, label):
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = (p.stdout or "").splitlines() + (p.stderr or "").splitlines()
    keep = [l for l in lines if re.search(r"round 10|landmarks|hundred|found their point|skin median|after,|-> |rror|Traceback", l)]
    print("    %s (%.0f s, exit %d)%s" % (label, time.time() - t0, p.returncode, "".join("\n      " + l.strip() for l in keep[-6:])), flush=True)
    return p.returncode == 0


def safe(n):
    return re.sub(r"[^A-Za-z0-9_-]", "_", n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--preview", default="")
    a = ap.parse_args()
    only = set(x for x in a.only.split(",") if x)
    skins, use = game_skins(), worn()
    todo = sorted(n for n in use if n in skins and not SKIP.match(n) and (not only or n in only))
    print("%d skin materials worn (%s left out: %s)" % (len([n for n in use if n in skins]), "these", ", ".join(sorted(n for n in use if n in skins and SKIP.match(n)))))

    # the characters' own skins in the game, against Ines's: half of the difference stays
    ref = {c: skin_lab(albedo_path(skins[n], use.get(n, [])), skins[n]["base"]) for c, n in NUDE.items() if n in skins}
    shift = {c: KEEP * (ref[c] - ref["a"]) for c in ref}
    body_shift = {c: s.copy() for c, s in shift.items()}
    for c, k in REDNESS_OWN.items():
        if c in body_shift:
            body_shift[c][1] *= k
    face_shift = {c: s.copy() for c, s in shift.items()}
    for c, k in FACE_REDNESS_OWN.items():
        if c in face_shift:
            face_shift[c][1] *= k
    for c in sorted(shift):
        print("  character %s: game skin L* %.1f a* %.1f b* %.1f -> target shift %+.1f %+.1f %+.1f (body a* %+.1f, face a* %+.1f)" % (
            c, *ref[c], *shift[c], body_shift[c][1], face_shift[c][1]))

    fitted = {}
    t_all = time.time()
    for n in todo:
        out = os.path.join(SKIN, n + "_hm_t.png")
        if os.path.isfile(out) and not a.force:
            print("%-26s has a tone map" % n)
            continue
        fm = re.match(r"pc_([a-z])\d*_fm_", n)
        char = fm[1] + "_fm" if fm and (fm[1] + "_fm") in shift else (re.match(r"pc_([a-z])", n) or [None, "a"])[1]
        if char not in shift:
            print("%-26s character %s unknown - skipped" % (n, char))
            continue
        sl = use[n][0]
        fbx = os.path.join(ROOT, "Import", sl, "female.fbx")
        alb = albedo_path(skins[n], use[n])
        uv = mishi_fbx.uv_scale(fbx).get(n)
        if uv and uv > 1000.0:
            uv /= 100.0                      # (a wardrobe outfit's FBX: a hundred times too large - fit.py reads it at 1/100)
        tgt = tuple(float(x) for x in np.round(np.array(BODY_TARGET) + body_shift[char], 1))
        ftg = tuple(float(x) for x in np.round(np.array(FACE_TARGET) + face_shift[char], 1))
        print("%-26s char %s, body %s (%s), uv %.1f cm, %s, target %s / face %s" % (n, char, sl, os.path.basename(alb or "NO PICTURE"),
              uv or 0, "base " + ",".join("%.3f" % x for x in skins[n]["base"]), tgt, ftg), flush=True)
        if a.dry or not alb or not uv:
            continue
        if n in CORR_FROM and os.path.isfile(os.path.join(HS2, CORR_FROM[n])):
            cmd = [sys.executable, os.path.join(HERE, "tone.py"), os.path.join(HS2, CORR_FROM[n]), n, alb, "--uv-cm", "%.2f" % uv,
                   "--base", ",".join("%.4f" % x for x in skins[n]["base"]), "--target", "%g,%g,%g" % tgt, "--face-target", "%g,%g,%g" % ftg,
                   "--out", SKIN] + (["--preview", a.preview] if a.preview else [])
            run(cmd, "tone through %s" % CORR_FROM[n])
            continue
        fit = os.path.join(HS2, FITS.get(sl, "fit_%s.npz" % sl))
        tag = os.path.basename(fit)[4:-4]
        if not os.path.isfile(fit) and fit not in fitted:
            mats = sorted(m for m, ss in use.items() if sl in ss and m in skins)
            fitted[fit] = run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "fit.py"), "--",
                               os.path.join(HS2, "body_female.npz"), fbx, fit, "--skin", ",".join(mats)], "fit %s on %s" % (sl, ",".join(mats)))
        if not os.path.isfile(fit):
            print("    no fit - skipped")
            continue
        have = sorted(glob.glob(os.path.join(HS2, "corr_%s_%s_*.npz" % (tag, safe(n)))) + glob.glob(os.path.join(HS2, "corr_%s_%s_*.npz" % (tag, n))))
        corr = have[0] if have else os.path.join(HS2, "corr_%s_%s_2048.npz" % (tag, safe(n)))
        if not have and not run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "correspond.py"), "--",
                                 os.path.join(HS2, "body_female.npz"), fit, fbx, n, "2048", corr], "correspond %s 2048" % n):
            continue
        cmd = [sys.executable, os.path.join(HERE, "tone.py"), corr, n, alb, "--uv-cm", "%.2f" % uv,
               "--base", ",".join("%.4f" % x for x in skins[n]["base"]), "--target", "%g,%g,%g" % tgt, "--face-target", "%g,%g,%g" % ftg,
               "--out", SKIN]
        if a.preview:
            cmd += ["--preview", a.preview]
        run(cmd, "tone")

    # his body
    m = MALE["material"]
    if (not only or m in only) and (a.force or not os.path.isfile(os.path.join(SKIN, m + "_hm_t.png"))) and m in skins and not a.dry:
        print("%-26s his body (the pack's man), target %s" % (m, MALE_TARGET), flush=True)
        cmd = [sys.executable, os.path.join(HERE, "tone.py"), os.path.join(HS2, MALE["corr"]), m, albedo_path(skins[m], []),
               "--uv-cm", str(MALE["uv_cm"]), "--base", ",".join("%.4f" % x for x in skins[m]["base"]), "--set", "male",
               "--target", "%g,%g,%g" % MALE_TARGET, "--face-target", "", "--out", SKIN]
        if a.preview:
            cmd += ["--preview", a.preview]
        run(cmd, "tone")
    if not a.dry and (not only or m in only) and os.path.isfile(os.path.join(SKIN, m + "_hm_t.png")):
        for other in MALE["also"]:
            shutil.copy2(os.path.join(SKIN, m + "_hm_t.png"), os.path.join(SKIN, other + "_hm_t.png"))

    # a material whose maps lie in an on_<body> folder takes them all from there: its tone map goes there too
    for folder in sorted(glob.glob(os.path.join(SKIN, "on_*"))):
        for nmap in glob.glob(os.path.join(folder, "*_hm_n.png")):
            name = os.path.basename(nmap)[:-len("_hm_n.png")]
            if only and name not in only:
                continue
            src, dst = os.path.join(SKIN, name + "_hm_t.png"), os.path.join(folder, name + "_hm_t.png")
            if os.path.isfile(src) and (a.force or not os.path.isfile(dst)) and not a.dry:
                shutil.copy2(src, dst)
                print("  %s -> %s" % (os.path.basename(src), os.path.relpath(dst, SKIN)))
    print("done in %.0f s" % (time.time() - t_all))


if __name__ == "__main__":
    main()
