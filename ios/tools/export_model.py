"""Mishi iOS: a body and its motion out of a slice's Unity export, as the viewer app reads them.

    python3 ios/tools/export_model.py <slice dir with female.fbx, female_anim.json/.bin> <texture dir> <out dir>
    python3 ios/tools/export_model.py --outfit <id> <slice dir> <texture dir> <out dir> <material,material,...>

The second form writes outfit_<id>.json/.bin: only the meshes' parts of those materials, skinned to the slice's own skeleton
(its bones, parents and bind matrices; no motion - the app has it copy the body's pose by bone name, see Outfit.swift).

Writes <out>/model.json + model.bin and copies the textures the materials name.  Pure Python (the FBX through
Tools/mishi_fbx.py's reader: Blender 3.6 gives up on what Unity's exporter writes).

Space: the FBX's own - right-handed, Y up - in metres, which is SceneKit's.  The mesh stands as it was bound (each cluster's
Transform x TransformLink); a bone's inverse bind is its TransformLink inverted.  The motion is Unity's local transforms
(left-handed): mirrored in X on the way, position (x, y, z) -> (-x, y, z), quaternion (x, y, z, w) -> (x, -y, -z, w).
A matrix is 16 floats as the FBX has them - rows of a row-vector matrix, which is simd's column-major order.
"""
import array
import json
import math
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Tools"))
import mishi_fbx as F

OUTFIT = sys.argv[2] if sys.argv[1] == "--outfit" else None
ARGS = sys.argv[3:] if OUTFIT else sys.argv[1:]
SRC, TEX, OUT = ARGS[0], ARGS[1], ARGS[2]
KEEP = set(ARGS[3].split(",")) if OUTFIT else None
# a battle slice's parts, as the Windows version's panel names them (slice.json "phases")
BATTLE_LABELS = {"idle_01": "战斗站姿", "idle_02": "展示", "react_01": "互动 1", "react_02": "互动 2", "skill_01": "技能 1",
                 "skill_02": "技能 2", "skill_03": "大招", "hurt": "受击", "die": "倒下"}
BAKE_SHAPES = {"E04_Shoulder_Right_001": 1.0}        # a corrective the clips hold at 100 throughout


def mul(a, b):
    return [sum(a[i * 4 + k] * b[k * 4 + j] for k in range(4)) for i in range(4) for j in range(4)]


def inverse(m):
    """Inverse of an affine row-vector matrix (rows 0-2 the axes, row 3 the translation)."""
    a = [[m[i * 4 + j] for j in range(3)] for i in range(3)]
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    inv = [[0.0] * 3 for _ in range(3)]
    for i in range(3):
        for j in range(3):
            i1, i2, j1, j2 = (i + 1) % 3, (i + 2) % 3, (j + 1) % 3, (j + 2) % 3
            inv[j][i] = (a[i1][j1] * a[i2][j2] - a[i1][j2] * a[i2][j1]) / det
    t = m[12:15]
    it = [-(t[0] * inv[0][j] + t[1] * inv[1][j] + t[2] * inv[2][j]) for j in range(3)]
    return [inv[0][0], inv[0][1], inv[0][2], 0.0, inv[1][0], inv[1][1], inv[1][2], 0.0, inv[2][0], inv[2][1], inv[2][2], 0.0, it[0], it[1], it[2], 1.0], det


def point(m, p):
    return (p[0] * m[0] + p[1] * m[4] + p[2] * m[8] + m[12], p[0] * m[1] + p[1] * m[5] + p[2] * m[9] + m[13], p[0] * m[2] + p[1] * m[6] + p[2] * m[10] + m[14])


def direction(m, p):
    x, y, z = p[0] * m[0] + p[1] * m[4] + p[2] * m[8], p[0] * m[1] + p[1] * m[5] + p[2] * m[9], p[0] * m[2] + p[1] * m[6] + p[2] * m[10]
    n = math.sqrt(x * x + y * y + z * z) or 1.0
    return (x / n, y / n, z / n)


def main():
    with open(os.path.join(SRC, "female_anim.json"), encoding="utf-8") as f:
        meta = json.load(f)
    bones, parents = meta["bones"], meta["parents"]
    bone_index = {b: i for i, b in enumerate(bones)}
    root = F.read(os.path.join(SRC, "female.fbx"))
    objects, links = root.find("Objects"), root.find("Connections")
    unit = 0.01                                           # the file's centimetres -> metres
    geometry = {g.props[0]: g for g in objects.all("Geometry") if g.props[2] == "Mesh"}
    shapes = {g.props[0]: g for g in objects.all("Geometry") if g.props[2] == "Shape"}
    materials = {m.props[0]: F._name(m.props[1]) for m in objects.all("Material")}
    models = {m.props[0]: m for m in objects.all("Model")}
    deformers = {d.props[0]: d for d in objects.all("Deformer")}
    of_model, mats_of, skin_of, sub_of, bone_of, shape_of_channel = {}, {}, {}, {}, {}, {}
    for c in links.all("C"):
        if c.props[0] != "OO":
            continue
        child, parent = c.props[1], c.props[2]
        if child in geometry and parent in models:
            of_model[child] = parent
        elif child in materials and parent in models:
            mats_of.setdefault(parent, []).append(materials[child])
        elif child in deformers and parent in geometry:
            skin_of.setdefault(parent, []).append(child)
        elif child in deformers and parent in deformers:
            sub_of.setdefault(parent, []).append(child)
        elif child in models and parent in deformers:
            bone_of[parent] = child
        elif child in shapes and parent in deformers:
            shape_of_channel[parent] = child

    blob = bytearray()

    def put(fmt, values):
        while len(blob) % 4:
            blob.append(0)
        at = len(blob)
        blob.extend(array.array(fmt, values).tobytes())
        return at

    inv_bind = {}
    mirrored = set()
    out_meshes = []
    lo, hi = [1e9] * 3, [-1e9] * 3
    for gid, g in geometry.items():
        model = models[of_model[gid]]
        name = F._name(model.props[1])
        v = list(g.find("Vertices").props[0])
        pvi = g.find("PolygonVertexIndex").props[0]
        nrm = g.find("LayerElementNormal").find("Normals").props[0]
        tan = g.find("LayerElementTangent").find("Tangents").props[0] if g.find("LayerElementTangent") is not None else None
        bin_ = g.find("LayerElementBinormal").find("Binormals").props[0] if g.find("LayerElementBinormal") is not None else None
        uvl = g.all("LayerElementUV")[0]
        uv, uvi = uvl.find("UV").props[0], uvl.find("UVIndex").props[0]
        ml = g.find("LayerElementMaterial")
        per_polygon = ml.find("Materials").props[0] if ml.find("MappingInformationType").props[0] == "ByPolygon" else None
        names = mats_of.get(of_model[gid], [])
        if KEEP is not None and not KEEP & set(names):
            continue
        # the skin, and the shapes baked in
        weights = [[] for _ in range(len(v) // 3)]
        bind = None
        for did in skin_of.get(gid, []):
            d = deformers[did]
            kind = d.props[2]
            if kind == "Skin":
                for cid in sub_of.get(did, []):
                    cl = deformers[cid]
                    bone = F._name(models[bone_of[cid]].props[1])
                    link, tr = cl.find("TransformLink").props[0], cl.find("Transform").props[0]
                    if bind is None:
                        bind = mul(tr, link)
                    if bone not in bone_index:
                        print("  (cluster of %s: not a bone of the motion)" % bone)
                        continue
                    lm = list(link[:12]) + [link[12] * unit, link[13] * unit, link[14] * unit, 1.0]
                    inv, det = inverse(lm)
                    inv_bind.setdefault(bone, inv)
                    if det < 0:
                        mirrored.add(bone)
                    idx, w = cl.find("Indexes"), cl.find("Weights")
                    if idx is not None and w is not None:
                        for i, x in zip(idx.props[0], w.props[0]):
                            if x > 0.0:
                                weights[i].append((x, bone_index[bone]))
            elif kind == "BlendShape":
                for ch in sub_of.get(did, []):
                    sname = F._name(deformers[ch].props[1])
                    amount = BAKE_SHAPES.get(sname)
                    sh = shapes.get(shape_of_channel.get(ch))
                    if not amount or sh is None:
                        continue
                    idx, dv = sh.find("Indexes").props[0], sh.find("Vertices").props[0]
                    for k, i in enumerate(idx):
                        for a in range(3):
                            v[i * 3 + a] += dv[k * 3 + a] * amount
                    print("  shape %s baked into %s (%d vertices)" % (sname, name, len(idx)))
        if bind is None:
            bind = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]
        # corners -> vertices, by material
        groups, seen = {}, {}
        positions, normals, tangents, uvs, bidx, bwgt = [], [], [], [], [], []
        poly, corner, polygon = [], 0, 0
        for index in pvi:
            last = index < 0
            vi = -index - 1 if last else index
            n = (nrm[corner * 3], nrm[corner * 3 + 1], nrm[corner * 3 + 2])
            t = (tan[corner * 3], tan[corner * 3 + 1], tan[corner * 3 + 2]) if tan else (1.0, 0.0, 0.0)
            sign = 1.0
            if tan and bin_:
                b = (bin_[corner * 3], bin_[corner * 3 + 1], bin_[corner * 3 + 2])
                cx, cy, cz = n[1] * t[2] - n[2] * t[1], n[2] * t[0] - n[0] * t[2], n[0] * t[1] - n[1] * t[0]
                sign = 1.0 if cx * b[0] + cy * b[1] + cz * b[2] >= 0 else -1.0
            ui = uvi[corner]
            key = (vi, ui, round(n[0], 3), round(n[1], 3), round(n[2], 3), sign)
            k = seen.get(key)
            if k is None:
                k = seen[key] = len(positions) // 3
                p = point(bind, (v[vi * 3], v[vi * 3 + 1], v[vi * 3 + 2]))
                p = (p[0] * unit, p[1] * unit, p[2] * unit)
                for a in range(3):
                    lo[a], hi[a] = min(lo[a], p[a]), max(hi[a], p[a])
                positions.extend(p)
                normals.extend(direction(bind, n))
                tangents.extend(direction(bind, t) + (sign,))
                uvs.extend((uv[ui * 2], 1.0 - uv[ui * 2 + 1]))            # (v down, as an image's rows go)
                ws = sorted(weights[vi], reverse=True)[:4]
                total = sum(x for x, _ in ws) or 1.0
                ws = [(x / total, b) for x, b in ws] + [(0.0, 0)] * (4 - len(ws))
                bwgt.extend(x for x, _ in ws)
                bidx.extend(b for _, b in ws)
            poly.append(k)
            corner += 1
            if last:
                m = per_polygon[polygon] if per_polygon is not None else 0
                mat = names[m] if m < len(names) else names[0]
                if KEEP is None or mat in KEEP:
                    tri = groups.setdefault(mat, [])
                    for i in range(1, len(poly) - 1):
                        tri.extend((poly[0], poly[i], poly[i + 1]))
                poly = []
                polygon += 1
        nv = len(positions) // 3
        entry = {"name": name, "vertices": nv,
                 "positions": put("f", positions), "normals": put("f", normals), "tangents": put("f", tangents),
                 "uvs": put("f", uvs), "bone_indices": put("H", bidx), "bone_weights": put("f", bwgt), "parts": []}
        for mat, tri in groups.items():
            entry["parts"].append({"material": mat, "indices": len(tri), "offset": put("I", tri)})
        out_meshes.append(entry)
        print("mesh %s: %d vertices, parts %s" % (name, nv, [(p["material"], p["indices"] // 3) for p in entry["parts"]]))

    identity = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]
    flat = []
    for b in bones:
        flat.extend(inv_bind.get(b, identity))
    inv_at = put("f", flat)

    # the motion
    if OUTFIT and not os.path.isfile(os.path.join(SRC, "female_anim.bin")):
        meta["clips"] = []
    data = array.array("f")
    if meta["clips"]:
        with open(os.path.join(SRC, "female_anim.bin"), "rb") as f:
            data.frombytes(f.read())
    fpf, nb = int(meta["floats_per_frame"]), len(bones)
    clips, offset = [], 0
    flips = set()
    for clip in meta["clips"]:
        n = int(clip["frames"])
        track = array.array("f", bytes(4 * n * nb * 10))
        for fr in range(n):
            base = offset + fr * fpf
            o = fr * nb * 10
            for bi in range(nb):
                s = base + bi * 10
                sx, sy, sz = data[s + 7], data[s + 8], data[s + 9]
                # a bone mirrored through its own origin: kept only where the bind pose has the mirror too (they cancel)
                if sx < 0 and sy < 0 and sz < 0 and bones[bi] not in mirrored:
                    sx, sy, sz = -sx, -sy, -sz
                    flips.add(bones[bi])
                track[o + bi * 10:o + bi * 10 + 10] = array.array("f", (-data[s], data[s + 1], data[s + 2],
                                                                        data[s + 3], -data[s + 4], -data[s + 5], data[s + 6], sx, sy, sz))
        clips.append({"name": clip["name"], "frames": n, "offset": put("f", track)})
        offset += n * fpf
    if flips:
        print("mirror dropped from the motion of (the bind pose has none):", sorted(flips))
    if mirrored:
        print("bind poses with a mirror:", sorted(mirrored))

    if OUTFIT:
        # its own motion too (a battle slice's), in its own bones' order; the app sets her bones from it by name.
        # (only the vertices the kept parts use would be leaner; the whole mesh's vertices are kept - the indices point into them)
        with open(os.path.join(SRC, "slice.json"), encoding="utf-8") as f:
            sl = json.load(f)
        parts = [{"name": p["name"], "clip": p.get("female_clip"), "loop": bool(p.get("loop")), "next": p.get("next") or "",
                  "label": BATTLE_LABELS.get(p["name"], "")} for p in sl.get("parts", []) if p.get("female_clip")]
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, "outfit_%s.json" % OUTFIT), "w", encoding="utf-8") as f:
            json.dump({"fps": meta["fps"], "bones": bones, "parents": parents, "inverse_bind": inv_at, "meshes": out_meshes,
                       "mirrored": sorted(mirrored), "clips": clips, "parts": parts}, f, ensure_ascii=False)
        with open(os.path.join(OUT, "outfit_%s.bin" % OUTFIT), "wb") as f:
            f.write(blob)
        print("outfit %s: %d bones, %d meshes, %d clips, %.1f MB" % (OUTFIT, len(bones), len(out_meshes), len(clips), len(blob) / 1e6))
        return

    # how well the two agree: a bone's distance from its parent, bound and in the first frame
    worst = (0.0, "")
    link_pos = {}
    for b, inv in inv_bind.items():
        m, _ = inverse(inv)
        link_pos[b] = m[12:15]
    first = clips[0]["offset"]
    fr0 = array.array("f"); fr0.frombytes(bytes(blob[first:first + 4 * nb * 10]))
    for bi, b in enumerate(bones):
        p = parents[bi]
        if p < 0 or b not in link_pos or bones[p] not in link_pos:
            continue
        bound = math.dist(link_pos[b], link_pos[bones[p]])
        moved = math.sqrt(sum(fr0[bi * 10 + a] ** 2 for a in range(3)))
        if abs(bound - moved) > worst[0]:
            worst = (abs(bound - moved), b)
    print("bone lengths, bind against the first frame: worst %.4f m (%s)" % worst)

    with open(os.path.join(SRC, "slice.json"), encoding="utf-8") as f:
        sl = json.load(f)
    parts = [{"name": p["name"], "clip": p.get("female_clip"), "loop": bool(p.get("loop")), "next": p.get("next") or ""} for p in sl["parts"]]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "model.json"), "w", encoding="utf-8") as f:
        json.dump({"fps": meta["fps"], "bones": bones, "parents": parents, "inverse_bind": inv_at, "meshes": out_meshes, "clips": clips,
                   "parts": parts, "bounds": [lo, hi]}, f)
    with open(os.path.join(OUT, "model.bin"), "wb") as f:
        f.write(blob)
    n = 0
    for f in sorted(os.listdir(TEX)):
        if f.endswith(".png") and "_ld_" not in f and not (f.endswith("_Normal.png") and os.path.isfile(os.path.join(TEX, f[:-4] + "__nrm.png"))):
            shutil.copy2(os.path.join(TEX, f), os.path.join(OUT, f))
            n += 1
    print("bounds %s .. %s; model.bin %.1f MB, %d textures -> %s" % ([round(x, 3) for x in lo], [round(x, 3) for x in hi], len(blob) / 1e6, n, OUT))


if __name__ == "__main__":
    main()
