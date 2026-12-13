"""How a body's helper bones go with its joints, learnt from that body's own clips -> <mesh>_helpers (UMishiHelperTable),
which UMishiDress uses when the body is worn on another character (user 12-12: "审音者，衣服隐藏后，胳膊还是有细微差别").

The game's rigs move helper bones with the joints: the nude body's elbow muscle (Muscle Strand040) turns half the elbow's bend
and slides 6 cm round it, the knee's helpers go with the calf, the ankle's with the foot, the collarbone's muscles with the
clavicle.  Worn on a06 (who has none of those bones) they followed rules that know nothing of that - the elbow's muscle stayed
at the joint and a bent elbow came out pointed.  Here every helper of the body that its clips move is paired with the joint
that moves it (a sister bone on the same parent, or the parent itself - whichever predicts it best), and some forty samples of
(that joint's turn, the helper's place) are kept; at run time the helper is put where the samples nearest the joint's turn
put it.

    python Tools/ue_remote.py Tools/helper_table.py all /Game/Mishi/eros04_10/Female/female /Game/Mishi/eros04_10/Female/Anims

Steps (all = the three in a row):
    dump   (in the editor)  every bone's place on its parent at every other frame of the clips -> Saved/helpers/<name>_dump.json
    fit    (system Python, numpy: the editor's Python has none; `all` starts it)                -> Saved/helpers/<name>_table.json
    asset  (in the editor)  -> <mesh folder>/<name>_helpers
"""
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
OUT = os.path.join(PROJECT, "Saved", "helpers")
# the body's own skeleton (the same list as UMishiDress's): its bones are copied whole from the character wearing it
BODY = re.compile(r"^(Bip001-(Pelvis|Spine\d?|Neck|Head|[LR]-(Clavicle|UpperArm|Forearm|Hand|Finger\d+|Thigh|Calf|Foot|Toe0))"
                  r"|root|pelvis|spine_0\d|neck_0\d|head|clavicle_[lr]|(thumb|index|middle|ring|pinky)_0\d_[lr]|ball_[lr])$")
SAMPLES = 40


def short_name(mesh_path):
    return mesh_path.rstrip("/").split("/")[-1].split(".")[0]


# ---------------------------------------------------------------------------------------------------------------- editor side
def dump(mesh_path, anim_folder, step=2):
    import unreal
    mesh = unreal.load_asset(mesh_path)
    anims = [unreal.load_asset(a) for a in unreal.EditorAssetLibrary.list_assets(anim_folder, recursive=False, include_folder=False)]
    anims = [a for a in anims if isinstance(a, unreal.AnimSequence)]
    opts = unreal.AnimPoseEvaluationOptions()
    opts.set_editor_property("optional_skeletal_mesh", mesh)
    names, parents, frames = None, None, []
    t0 = time.time()
    for anim in anims:
        length = anim.get_play_length()
        rate = 30.0
        n = int(length * rate)
        for f in range(0, n + 1, step):
            pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, min(f / rate, length), opts)
            if names is None:
                names = [str(b) for b in unreal.AnimPoseExtensions.get_bone_names(pose)]
                parents = []
                for b in names:
                    p = str(mesh.get_bone_parent(b))          # (5.8's AnimPose has no parent query; the mesh has)
                    parents.append(names.index(p) if p in names else -1)
            row = []
            for b in names:
                t = unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.LOCAL)
                p, q = t.translation, t.rotation
                row.append([round(p.x, 4), round(p.y, 4), round(p.z, 4), round(q.x, 6), round(q.y, 6), round(q.z, 6), round(q.w, 6)])
            frames.append(row)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, short_name(mesh_path) + "_dump.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"mesh": mesh_path, "bones": names, "parents": parents, "frames": frames}, f)
    unreal.log("[MISHI] helper_table dump: %d clips, %d frames, %d bones in %.0f s -> %s" % (len(anims), len(frames), len(names), time.time() - t0, path))
    return path


def asset(table_path, mesh_path):
    import unreal
    with open(table_path, encoding="utf-8") as f:
        table = json.load(f)
    eal = unreal.EditorAssetLibrary
    folder = mesh_path.rsplit("/", 1)[0]
    name = short_name(mesh_path) + "_helpers"
    path = folder + "/" + name
    if eal.does_asset_exist(path):
        data = unreal.load_asset(path)
    else:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", unreal.MishiHelperTable)
        data = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.MishiHelperTable, factory)
    helpers = []
    for h in table["helpers"]:
        s = unreal.MishiHelperDriven()
        s.set_editor_property("bone", h["bone"])
        s.set_editor_property("driver", h["driver"])
        s.set_editor_property("samples", [float(v) for v in h["samples"]])
        s.set_editor_property("ratio", float(h.get("ratio", 0.0)))
        helpers.append(s)
    data.set_editor_property("helpers", helpers)            # (struct arrays: built whole and set once)
    eal.save_loaded_asset(data)
    unreal.log("[MISHI] helper_table asset: %s, %d helpers" % (path, len(helpers)))


# ---------------------------------------------------------------------------------------------------------------- the fit (numpy)
def fit(dump_path, samples=SAMPLES):
    import numpy as np
    with open(dump_path, encoding="utf-8") as f:
        d = json.load(f)
    names, parents = d["bones"], d["parents"]
    F = np.asarray(d["frames"], dtype=np.float64)                    # frames x bones x 7 (place cm, turn x y z w)
    nf = F.shape[0]

    def qnorm(q):
        return q / np.linalg.norm(q, axis=-1, keepdims=True)

    def qmul(a, b):                                                  # Hamilton product, x y z w (Unreal's a * b)
        x1, y1, z1, w1 = np.moveaxis(np.broadcast_to(a, np.broadcast(a, b).shape), -1, 0)
        x2, y2, z2, w2 = np.moveaxis(np.broadcast_to(b, np.broadcast(a, b).shape), -1, 0)
        return np.stack([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                         w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2], -1)

    def qinv(q):
        return q * np.array([-1, -1, -1, 1.0])

    def qlog(q):                                                     # axis x angle (radians), the shorter way round
        q = np.where(q[..., 3:] < 0, -q, q)
        v = q[..., :3]
        s = np.linalg.norm(v, axis=-1, keepdims=True)
        ang = 2 * np.arctan2(s, q[..., 3:])
        return np.where(s > 1e-9, v / np.maximum(s, 1e-9) * ang, 0.0)

    def qangle(a, b):                                                # degrees between unit quaternions (rows)
        return np.degrees(2 * np.arccos(np.clip(np.abs(np.sum(a * b, axis=-1)), 0, 1)))

    def knn(train_x, train_y_p, train_y_q, x, k=3):
        # the inverse-square blend of the k samples nearest x (by the driver's turn) - what UMishiDress::Follow does
        dots = np.abs(x @ train_x.T).clip(0, 1)
        ang = 2 * np.arccos(dots)
        idx = np.argsort(ang, axis=1)[:, :k]
        w = 1.0 / (np.take_along_axis(ang, idx, 1) + 0.01) ** 2
        p = np.einsum("nk,nkd->nd", w, train_y_p[idx]) / w.sum(1, keepdims=True)
        q = train_y_q[idx]
        sign = np.sign(np.sum(q * q[:, :1], axis=-1, keepdims=True))
        sign[sign == 0] = 1
        q = qnorm(np.einsum("nk,nkd->nd", w, q * sign))
        return p, q

    def farthest(x, k):
        chosen = [int(np.argmin(qangle(x, np.array([[0, 0, 0, 1.0]] * len(x)))))]     # the turn nearest none first
        dist = qangle(x, x[chosen[0]][None])
        while len(chosen) < min(k, len(x)):
            j = int(np.argmax(dist))
            chosen.append(j)
            dist = np.minimum(dist, qangle(x, x[j][None]))
        return chosen

    # where every bone stands in the first frame (the parents' places and turns down the chain): a helper's joint is the one
    # on its own side - the eros clips move both thighs together, and a right hip muscle took the LEFT thigh (12-12)
    def rotate(q, v):
        u, w = q[:3], q[3]
        t = 2.0 * np.cross(u, v)
        return v + w * t + np.cross(u, t)

    where = np.zeros((len(names), 3))
    turn = np.zeros((len(names), 4))
    for b in range(len(names)):
        lp, lq = F[0, b, :3], qnorm(F[0, b, 3:])
        if parents[b] < 0:
            where[b], turn[b] = lp, lq
        else:
            pq = turn[parents[b]]
            where[b] = where[parents[b]] + rotate(pq, lp)
            x1, y1, z1, w1 = pq
            x2, y2, z2, w2 = lq
            turn[b] = qnorm(np.array([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                                      w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2]))

    def twin(n):
        return n.replace("-L-", "-R-") if "-L-" in n else n.replace("-R-", "-L-") if "-R-" in n else None

    out, report = [], []
    rng = np.random.default_rng(1)
    for i, n in enumerate(names):
        p = parents[i]
        if BODY.match(n) or p < 0:
            continue
        hp, hq = F[:, i, :3], qnorm(F[:, i, 3:])
        moves = np.linalg.norm(hp - hp.mean(0), axis=1).max()
        turns = qangle(hq, hq[:1]).max()
        if moves < 0.3 and turns < 2.0:
            continue                                                  # (still on its parent: the rules of UMishiDress do)
        cands = [k for k, pk in enumerate(parents) if pk == p and k != i and BODY.match(names[k])]
        if BODY.match(names[p]) and parents[p] >= 0:
            cands.append(p)
        cands = [k for k in cands if not (twin(names[k]) in names and names.index(twin(names[k])) in cands
                                          and np.linalg.norm(where[names.index(twin(names[k]))] - where[i]) < np.linalg.norm(where[k] - where[i]))]
        if not cands:
            continue                                                  # (a face's, the hair's, a breast's: their own clips)
        up, under_head = p, False
        while up >= 0 and not under_head:
            under_head = names[up] in ("Bip001-Head", "head")
            up = parents[up]
        if under_head:
            continue                                                  # (the face moves with expressions, not with a joint)
        # how well each candidate's turn predicts the helper: samples from one half of the frames, tested on the other
        test = rng.choice(nf, size=min(nf // 2, 400), replace=False)
        train = np.setdiff1d(np.arange(nf), test)

        def err(pp, qq):
            return np.linalg.norm(pp - hp[test], axis=1).mean() + qangle(qq, hq[test]).mean() / 10.0

        base = err(np.repeat(hp[train].mean(0)[None], len(test), 0), np.repeat(hq[train][:1], len(test), 0))
        best = None
        for k in cands:
            dq = qnorm(F[:, k, 3:])
            pick = np.array(farthest(dq[train], samples))
            tr = train[pick]
            pp, qq = knn(dq[tr], hp[tr], hq[tr], dq[test])
            e = err(pp, qq)
            if best is None or e < best[1]:
                best = (k, e, tr)
        k, e, tr = best
        report.append("%-24s %-22s by %-22s error %.2f -> %.2f" % (n, "(on " + names[p] + ")", names[k], base, e))
        if e > 0.35 * base or base < 0.05:
            report[-1] += "  - not taken"
            continue
        dq = qnorm(F[:, k, 3:])
        flat = []
        for j in tr:
            flat += list(dq[j]) + list(hp[j]) + list(hq[j])
        # a sister joint: how much of its turn the helper takes (both turns on the same parent, from the straightest frame;
        # least squares on the turns' axis-angle vectors) - what it goes on taking past the samples (UMishiDress::Follow)
        ratio = 0.0
        if parents[k] == p:
            k0 = int(np.argmin(qangle(dq, np.array([[0, 0, 0, 1.0]] * len(dq)))))
            dl, hl = qlog(qmul(dq, qinv(dq[k0]))), qlog(qmul(hq, qinv(hq[k0])))
            m = np.linalg.norm(dl, axis=1) > np.radians(10)
            if m.sum() > 10:
                ratio = float(np.sum(hl[m] * dl[m]) / np.sum(dl[m] * dl[m]))
        report[-1] += "  ratio %.2f" % ratio
        out.append({"bone": n, "driver": names[k], "samples": [round(float(v), 6) for v in flat], "ratio": round(ratio, 3),
                    "error_before": round(float(base), 3), "error_after": round(float(e), 3)})
    path = dump_path.replace("_dump.json", "_table.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"mesh": d["mesh"], "helpers": out}, f)
    print("\n".join(report))
    print("%d helpers -> %s" % (len(out), path))
    return path


def main(argv):
    if not argv:
        print(__doc__)
        return
    mode = argv[0]
    if mode == "fit":
        fit(argv[1])
    elif mode == "dump":
        dump(argv[1], argv[2])
    elif mode == "asset":
        asset(argv[1], argv[2])
    elif mode == "all":
        mesh_path, anim_folder = argv[1], argv[2]
        dumped = dump(mesh_path, anim_folder)
        # (the fit in the system's Python - numpy - beside the editor)
        r = subprocess.run(["python", os.path.abspath(__file__), "fit", dumped], capture_output=True, text=True)
        import unreal
        for line in (r.stdout + r.stderr).splitlines():
            unreal.log("[MISHI] helper_table fit: " + line)
        table = dumped.replace("_dump.json", "_table.json")
        if r.returncode != 0 or not os.path.isfile(table):
            unreal.log_warning("[MISHI] helper_table: the fit failed")
            return
        asset(table, mesh_path)


if __name__ == "__main__" or "unreal" in sys.modules:      # (the editor runs a file with its arguments in sys.argv)
    main(sys.argv[1:])
