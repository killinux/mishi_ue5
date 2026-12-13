"""A body's skin weights round the elbows from another body that bends them better, on a COPY of the first (user 12-12:
"审音者，衣服隐藏后，胳膊还是有细微差别" -> "做吧").

The nude body that "hide the clothes" puts on (eros04_10's pc_a01_nk) was skinned for the eros mode, where no elbow bends past
85 degrees.  a06 holds her guqin with the right elbow at 116 and her skills go to 135: past ~90 degrees the nude body's weights
(a blend of the upper arm and the forearm's twist bone, plus muscle helpers) pinch the outside of the elbow into a point, while
a06's own body - the same two bones, weighted with a wider, smoother change across the joint - stays round.  So round each elbow
the nude body takes a06's weights: full within 7 cm of the joint, blended into its own out to 11 cm (no seam).

Which point of a06's arm a vertex of the nude arm is: both are described from their own elbow joint, along the forearm bone and
by the angle round it (from the world's up - the two binds differ by a 17 degree roll of the arm), not by plain positions (the
arms are bound 1 cm apart and not equally thick).  The 4 nearest of a06's arm vertices (by that axial distance and that angle
at a 3.5 cm radius) give the weights, by inverse distance.  Vertex numbers are the FBX's (UE's vertices of the mesh are the
FBX's control points in order: body, then hair - checked on the weights before writing).

    python Tools/ue_remote.py Tools/weight_transfer.py all
    (compute: system Python with numpy -> Saved/weights/<name>.json; apply: in the editor -> /Game/.../<mesh>_battle)
"""
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
OUT = os.path.join(PROJECT, "Saved", "weights")
TARGET_FBX = os.path.join(PROJECT, "Import", "eros04_10", "female.fbx")
SOURCE_FBX = os.path.join(PROJECT, "Import", "a06_s01", "female.fbx")
TARGET_MESH = "/Game/Mishi/eros04_10/Female/female"
COPY_MESH = "/Game/Mishi/eros04_10/Female/female_battle"
FULL_CM, BLEND_CM = 7.0, 11.0
RADIUS_CM = 3.5
NEAREST = 4
ARM = ("UpperArm", "Forearm", "ForeTwist", "ForeTwist1", "Hand", "ArmTwist", "elbow")


def compute():
    import numpy as np
    sys.path.insert(0, HERE)
    import mishi_fbx

    def body(d):
        offset = 0
        for m in d["meshes"]:
            if "body" in m["name"]:
                return m, offset
            offset += len(m["vertices"])
        raise SystemExit("no body mesh")

    def weights_of(m):
        per = [dict() for _ in m["vertices"]]
        for b, (idx, w) in m["weights"].items():
            for i, x in zip(idx, w):
                per[i][b] = per[i].get(b, 0.0) + x
        return per

    tgt, src = mishi_fbx.meshes(TARGET_FBX), mishi_fbx.meshes(SOURCE_FBX)
    tm, toff = body(tgt)
    sm, _ = body(src)
    tw, sw = weights_of(tm), weights_of(sm)
    tv, sv = np.asarray(tm["vertices"]), np.asarray(sm["vertices"])
    up = np.array([0.0, 1.0, 0.0])
    out, report = {}, []
    for side in ("R", "L"):
        def frame(d):
            M = np.asarray(d["bone_matrices"]["Bip001 %s Forearm" % side]).reshape(4, 4)
            x = M[0, :3] / np.linalg.norm(M[0, :3])
            y = up - up.dot(x) * x
            y /= np.linalg.norm(y)
            return M[3, :3], x, y, np.cross(x, y)

        def coords(v, f):
            j, x, y, z = f
            rel = v - j
            return rel @ x, np.arctan2(rel @ z, rel @ y), np.linalg.norm(rel, axis=1)

        ft, fs = frame(tgt), frame(src)
        ta, tth, td = coords(tv, ft)
        sa, sth, sd = coords(sv, fs)

        def is_arm(w):
            arm = sum(x for b, x in w.items() if (" %s " % side in b or "_%s" % side in b) and any(k in b for k in ARM))
            return arm > 0.9

        src_ids = np.array([i for i in np.where(sd < BLEND_CM + 5.0)[0] if is_arm(sw[i])])
        tgt_ids = [i for i in np.where(td < BLEND_CM)[0] if is_arm(tw[i]) or sum(
            x for b, x in tw[i].items() if "Strand" in b) > 0.0]
        if len(src_ids) == 0:
            raise SystemExit("no arm vertices of the source near its %s elbow" % side)
        changed = 0
        for i in tgt_ids:
            dth = np.angle(np.exp(1j * (sth[src_ids] - tth[i])))          # (the shorter way round)
            dist = np.sqrt((sa[src_ids] - ta[i]) ** 2 + (RADIUS_CM * dth) ** 2)
            near = np.argsort(dist)[:NEAREST]
            wsum, blend = 0.0, {}
            for k in near:
                w = 1.0 / (dist[k] + 0.05)
                wsum += w
                for b, x in sw[src_ids[k]].items():
                    blend[b] = blend.get(b, 0.0) + w * x
            blend = {b: x / wsum for b, x in blend.items()}
            t = min(1.0, max(0.0, (BLEND_CM - td[i]) / (BLEND_CM - FULL_CM)))
            final = {}
            for b in set(blend) | set(tw[i]):
                final[b] = (1.0 - t) * tw[i].get(b, 0.0) + t * blend.get(b, 0.0)
            final = {b: x for b, x in final.items() if x > 0.005}
            top = sorted(final.items(), key=lambda kv: -kv[1])[:8]
            s = sum(x for _, x in top)
            out[str(toff + i)] = {b.replace(" ", "-"): round(x / s, 5) for b, x in top}
            changed += 1
        report.append("%s elbow: %d vertices of the nude body (%d of a06's arm as the source)" % (side, changed, len(src_ids)))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "female_battle.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"source": SOURCE_FBX, "target": TARGET_FBX, "before": {k: {b.replace(" ", "-"): round(x, 5) for b, x in tw[int(k) - toff].items()}
                                                                           for k in list(out)[:50]}, "weights": out}, f)
    print("\n".join(report))
    print("%d vertices -> %s" % (len(out), path))
    return path


def apply(path):
    import unreal
    eal = unreal.EditorAssetLibrary
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not eal.does_asset_exist(COPY_MESH):
        eal.duplicate_asset(TARGET_MESH, COPY_MESH)
    # its helper table goes with it (UMishiDress loads <mesh>_helpers)
    if eal.does_asset_exist(TARGET_MESH + "_helpers") and not eal.does_asset_exist(COPY_MESH + "_helpers"):
        eal.duplicate_asset(TARGET_MESH + "_helpers", COPY_MESH + "_helpers")
    mesh = unreal.load_asset(COPY_MESH)
    m = unreal.SkinWeightModifier()
    if not m.set_skeletal_mesh(mesh):
        raise RuntimeError("SkinWeightModifier would not take " + COPY_MESH)
    # the numbering is the FBX's: the weights before must be the FBX's (from the original: the copy may have been written)
    check = unreal.SkinWeightModifier()
    check.set_skeletal_mesh(unreal.load_asset(TARGET_MESH))
    bad = 0
    for vid, before in data["before"].items():
        have = {str(k): v for k, v in check.get_vertex_weights(int(vid)).items()}
        top = max(before, key=before.get)
        if top not in have or abs(have[top] - before[top]) > 0.02:
            bad += 1
    if bad:
        raise RuntimeError("the vertex numbers do not match the FBX's (%d of %d checked differ): nothing written" % (bad, len(data["before"])))
    bones = {str(b) for b in m.get_all_bone_names()}
    missing = set()
    for vid, w in data["weights"].items():
        keep = {b: x for b, x in w.items() if b in bones}
        missing |= set(w) - set(keep)
        s = sum(keep.values())
        m.set_vertex_weights(int(vid), {b: x / s for b, x in keep.items()}, True)
    ok = m.commit_weights_to_skeletal_mesh()
    eal.save_asset(COPY_MESH)
    unreal.log("[MISHI] weight_transfer: %d vertices written to %s (commit %s)%s" % (
        len(data["weights"]), COPY_MESH, ok, ("; bones not in this skeleton, dropped: " + ", ".join(sorted(missing))) if missing else ""))


def main(argv):
    mode = argv[0] if argv else ""
    if mode == "compute":
        compute()
    elif mode == "apply":
        apply(argv[1] if len(argv) > 1 else os.path.join(OUT, "female_battle.json"))
    elif mode == "all":
        r = subprocess.run(["python", os.path.abspath(__file__), "compute"], capture_output=True, text=True)
        import unreal
        for line in (r.stdout + r.stderr).splitlines():
            unreal.log("[MISHI] weight_transfer compute: " + line)
        if r.returncode != 0:
            unreal.log_warning("[MISHI] weight_transfer: compute failed")
            return
        apply(os.path.join(OUT, "female_battle.json"))
    else:
        print(__doc__)


if __name__ == "__main__" or "unreal" in sys.modules:
    main(sys.argv[1:])
