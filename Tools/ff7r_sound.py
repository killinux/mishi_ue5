"""FINAL FANTASY VII REMAKE's sounds for a showcase: its SQEX SEAD banks (SQEXSEADSound: an .sab inside the .uexp, its streams
CRI HCA) -> one .wav per sound name, and the voice alias table (SQEXSEADSoundAliasNameSetting: "Atk_Normal_01" -> the lines
the game picks from) as JSON.

    python Tools/ff7r_sound.py bank <package.uexp> <out dir>        every named sound of the bank -> <out dir>/<name>.wav
    python Tools/ff7r_sound.py alias <package.uasset> <out.json>    {alias: [[sound name, weight], ...]}
    anim_notifies(<AnimSequence .uasset>, length, known)            when a clip plays which sound / voice / camera shake

The packages come out of the game with UE Viewer's -save (Tools/make_tifa_slice.py says which); ffmpeg (7.x has CRI HCA)
decodes the streams.  The bank: "sabf" header -> chunk table ("snd ", "seq ", "trk ", "mtrl"); a sound -> its sequence ->
the tracks it plays -> their materials, each a 0x20-byte header (channels, codec 7 = HCA, sample rate) + extra data + the
stream, which carries its own "HCA" header (sab_sounds).  All read from the bytes, 12-20.
"""
import json
import os
import struct
import subprocess
import sys

FFMPEG = r"D:\Program Files\ffmpeg\bin\ffmpeg.exe"


# ------------------------------------------------------------------------------------------------- the bank (.sab)
def hca_streams(data):
    """(offset, length) of each HCA stream, by its own header: header size + blocks x block size."""
    out = []
    pos = 0
    while True:
        i = data.find(b"HCA\x00", pos)
        if i < 0:
            break
        head = struct.unpack(">H", data[i + 6:i + 8])[0]
        blocks = block = None
        j = i + 8
        while j < i + head:
            tag = data[j:j + 4]
            if tag == b"fmt\x00":
                blocks = struct.unpack(">I", data[j + 8:j + 12])[0]
                j += 16
            elif tag in (b"comp", b"dec\x00"):
                block = struct.unpack(">H", data[j + 4:j + 6])[0]
                j += 16 if tag == b"comp" else 12
            elif tag == b"vbr\x00":
                j += 8
            elif tag == b"ath\x00":
                j += 6
            elif tag == b"loop":
                j += 16
            elif tag == b"ciph":
                j += 6
            elif tag == b"rva\x00":
                j += 8
            elif tag == b"comm":
                j = i + head
            elif tag == b"pad\x00":
                j = i + head
            else:
                j = i + head
        if blocks and block:
            out.append((i, head + blocks * block))
            pos = i + head + blocks * block
        else:
            pos = i + 4
    return out


def sab_sounds(data):
    """{sound name: [(offset, length) of each HCA stream it plays]} - read as the bank links them (12-20, from the bytes):
    the "sabf" header's chunk table (tag, offset at +8); each chunk a 0x10 header (count u16 at +4) and a table of entry
    offsets.  A sound entry: its name at the offset its byte +2 gives (a 0x20 field), then `01 00 10 00` and its sequence's
    index (u16).  A sequence plays tracks by commands `02 04 02 0c` + the track's index (u16).  A track: its material's
    index at +10.  A material: a 0x20 header (channels +4, codec +5: 7 = HCA, sample rate +8), its extra data and stream -
    the HCA's own header says how long.  (The ids beside the indices are no link: in the English voice bank every one is
    274 - read as one, each line played all 274 streams.)  Sounds without a name (a battle bank holds 3001 slots for 107
    sounds) or without a track are left out."""
    s = data.find(b"sabf")
    b = data[s:]
    u16 = lambda p: struct.unpack("<H", b[p:p + 2])[0]
    chunks = {}
    for p in range(0x20, 0x20 + 0x10 * 8, 0x10):
        if b[p:p + 4] in (b"snd ", b"seq ", b"trk ", b"mtrl"):
            chunks[b[p:p + 4].decode().strip()] = struct.unpack("<I", b[p + 8:p + 12])[0]

    def table(off):
        n = u16(off + 4)
        return [off + x for x in struct.unpack("<%dI" % n, b[off + 0x10:off + 0x10 + 4 * n])]
    mats = table(chunks["mtrl"])
    streams = {}
    for i, e in enumerate(mats):
        end = mats[i + 1] if i + 1 < len(mats) else len(b)
        if b[e + 5] != 7:
            continue
        j = b.find(b"HCA\x00", e, end)
        if j < 0:
            continue
        got = hca_streams(b[j:end])
        if got:
            streams[i] = (s + j, got[0][1])
    tracks = table(chunks["trk"])
    seqs = table(chunks["seq"])
    out = {}
    for e in table(chunks["snd"]):
        at = e + b[e + 2]
        name = b[at:b.index(b"\x00", at)].decode("latin-1")
        tail = at + 0x20
        if not name or b[tail:tail + 4] != b"\x01\x00\x10\x00":
            continue
        k = u16(tail + 4)
        if k >= len(seqs):
            continue
        end = seqs[k + 1] if k + 1 < len(seqs) else chunks["trk"]
        mats_of = []
        q = b.find(b"\x02\x04\x02\x0c", seqs[k], end)
        while q >= 0:
            t = u16(q + 4)
            if t < len(tracks):
                mats_of.append(u16(tracks[t] + 10))
            q = b.find(b"\x02\x04\x02\x0c", q + 4, end)
        got = [streams[m] for m in mats_of if m in streams]
        if got:
            out[name] = got
    return out


def bank(uexp, out_dir):
    """Every named sound of the bank -> <out dir>/<name>.wav (a sound of several streams: <name>~<k>.wav)."""
    from concurrent.futures import ThreadPoolExecutor
    data = open(uexp, "rb").read()
    sounds = sab_sounds(data)
    os.makedirs(out_dir, exist_ok=True)
    jobs = []
    for name, streams in sounds.items():
        for k, (off, length) in enumerate(streams):
            jobs.append((name if len(streams) == 1 else "%s~%d" % (name, k), off, length))

    def one(job):
        stem, off, length = job
        hca = os.path.join(out_dir, stem + ".hca")
        with open(hca, "wb") as f:
            f.write(data[off:off + length])
        r = subprocess.run([FFMPEG, "-v", "error", "-y", "-i", hca, os.path.join(out_dir, stem + ".wav")], capture_output=True, text=True)
        os.remove(hca)
        if r.returncode != 0:
            print("WARN %s: %s" % (stem, r.stderr.strip()[:200]))
        return r.returncode == 0
    with ThreadPoolExecutor(8) as pool:
        n = sum(pool.map(one, jobs))
    print("%s: %d sounds, %d streams -> %s" % (os.path.basename(uexp), len(sounds), n, out_dir))


# ------------------------------------------------------------------------------------------------- the alias table
def summary(uasset):
    """(names, exports, imports, total header size) of a UE 4.18 package: exports as [{"class", "name", "offset", "size"}]
    (offset into the .uexp), imports as [(class name, object name)]."""
    d = open(uasset, "rb").read()
    p = 4
    legacy = struct.unpack("<i", d[p:p + 4])[0]
    p += 4
    if legacy != -4:
        p += 4
    p += 8
    n = struct.unpack("<i", d[p:p + 4])[0]
    p += 4 + n * 20
    total = struct.unpack("<i", d[p:p + 4])[0]
    p += 4
    k = struct.unpack("<i", d[p:p + 4])[0]
    p += 4 + (k if k >= 0 else -k * 2)
    p += 4
    name_count, name_offset, _, _, export_count, export_offset, import_count, import_offset = struct.unpack("<8i", d[p:p + 32])
    names = name_map(uasset)

    def fn(q):
        i, num = struct.unpack("<ii", d[q:q + 8])
        return (names[i] if 0 <= i < len(names) else "?") + ("" if num == 0 else "_%d" % (num - 1))
    imports = []
    q = import_offset
    for _ in range(import_count):
        imports.append((fn(q + 8), fn(q + 20)))
        q += 28
    exports = []
    q = export_offset
    for _ in range(export_count):
        cls = struct.unpack("<i", d[q:q + 4])[0]
        name = fn(q + 16)
        size, offset = struct.unpack("<qq", d[q + 28:q + 44])
        exports.append({"class": imports[-cls - 1][1] if cls < 0 else "export%d" % cls, "name": name, "offset": offset - total, "size": size})
        q += 104
    return names, exports, imports, total


TRIGGER_WEIGHT = b"\xac\xc5\x27\x37"          # FAnimNotifyEvent's TriggerWeightThreshold, 1e-5: every event has it


def anim_notifies(uasset, length, known=()):
    """The notifies of a UE Viewer -save'd AnimSequence: [{"time", "kind", "name"}].

    FF7R writes its objects its own compact way (no property tags: a header of which properties are there, then their bare
    values), so this reads by what is plain in the bytes (12-20): every event of the Notifies array holds the threshold 1e-5,
    then its NotifyName (FName) and its Notify object (int32: export k + 1); its time follows as a float in [0, length] - an
    instant notify's twice (DisplayTime and LinkValue).  A character sound's / a voice's notify object: the FName in it that
    is a sound or an alias the banks know (`known`) - it stands at byte 14, 16 or 18 as the object's other fields come."""
    names, exports, imports, _ = summary(uasset)
    data = open(uasset[:-len(".uasset")] + ".uexp", "rb").read()
    seq = next(e for e in exports if e["class"] == "AnimSequence")
    A = data[seq["offset"]:seq["offset"] + seq["size"]]

    def fname(b, p):
        i, n = struct.unpack("<ii", b[p:p + 8])
        return None if not 0 <= i < len(names) else names[i] + ("" if n == 0 else "_%d" % (n - 1))
    marks = []
    p = A.find(TRIGGER_WEIGHT)
    while p >= 0:
        ref = struct.unpack("<i", A[p + 12:p + 16])[0]
        if 1 <= ref <= len(exports) and exports[ref - 1]["class"] != "AnimSequence":
            marks.append((p, ref))
        p = A.find(TRIGGER_WEIGHT, p + 4)
    out = []
    for k, (p, ref) in enumerate(marks):
        end = marks[k + 1][0] - 10 if k + 1 < len(marks) else min(len(A), p + 80)
        floats = [struct.unpack("<f", A[q:q + 4])[0] for q in range(p + 16, end - 3)]
        cand = [round(v, 4) for v in floats if 0.0 <= v < length - 1e-3 and v not in (1.0,) and (v == 0.0 or v > 1e-3)]
        twice = [v for v in cand if cand.count(v) >= 2 and v != 0.0]
        t = twice[0] if twice else (cand[0] if cand else None)
        e = exports[ref - 1]
        item = {"time": t, "kind": e["class"], "object": e["name"]}
        if e["class"] == "EndBattleCameraShakeNotify" and e["size"] >= 22:
            # (its four floats after a 6-byte header: 100, the strength 8 / 12, 1, the length 0.35 / 0.5 s)
            item["floats"] = [round(x, 4) for x in struct.unpack("<4f", data[e["offset"] + 6:e["offset"] + 22])]
        if e["class"] in ("EndAnimNotifyPlayCharacterSound", "EndAnimNotifyPlayVoice"):
            for q in range(e["offset"] + 3, e["offset"] + e["size"] - 7):
                i, n = struct.unpack("<ii", data[q:q + 8])
                if 0 <= i < len(names) and 0 <= n < 16:
                    nm = names[i] + ("" if n == 0 else "_%d" % (n - 1))
                    if nm in known or names[i] in known:
                        item["name"] = nm
                        break
        out.append(item)
    return sorted([x for x in out if x["time"] is not None], key=lambda x: x["time"])


def name_map(uasset):
    """The package's names (UE 4.18 summary: ... NameCount, NameOffset; each an FString + two 16-bit hashes)."""
    d = open(uasset, "rb").read()
    p = 4
    legacy = struct.unpack("<i", d[p:p + 4])[0]
    p += 4
    if legacy != -4:
        p += 4                                       # LegacyUE3Version
    p += 8                                           # FileVersionUE4, FileVersionLicenseeUE4
    n = struct.unpack("<i", d[p:p + 4])[0]
    p += 4 + n * 20                                  # custom versions (guid + version)
    p += 4                                           # TotalHeaderSize
    k = struct.unpack("<i", d[p:p + 4])[0]
    p += 4 + (k if k >= 0 else -k * 2)               # FolderName
    p += 4                                           # PackageFlags
    count, offset = struct.unpack("<ii", d[p:p + 8])
    names, q = [], offset
    for _ in range(count):
        k = struct.unpack("<i", d[q:q + 4])[0]
        q += 4
        if k >= 0:
            names.append(d[q:q + k - 1].decode("latin-1"))
            q += k
        else:
            names.append(d[q:q - k * 2 - 2].decode("utf-16-le"))
            q += -k * 2
        q += 4                                       # the two hashes
    return names


def alias(uasset, out_json):
    """The table is not tagged properties (FF7R writes its objects its own compact way: a header of which properties are
    there, then their bare values - a tagged-property reader reads garbage from it), but its shape is plain to see (12-20):
    a count, then per alias its FName (index, number) and `80 07` + a byte or `00 07`, the number of choices, a byte, and
    per choice `05` + the sound's FName (index, number: number 1 = the bank's "_0") + its weight (int32) + a byte.
    {alias: [[sound name as the bank names it, weight], ...]}"""
    names = name_map(uasset)
    data = open(uasset[:-len(".uasset")] + ".uexp", "rb").read()

    def fname(p):
        i, n = struct.unpack("<ii", data[p:p + 8])
        if not 0 <= i < len(names):
            return None
        return names[i] if n == 0 else "%s_%d" % (names[i], n - 1)
    # (the header after the alias is `80 07` + one byte or `00 07` without it - which of the struct's fields follow; the
    # fields after the choices vary the same way, so each entry is found by its own header, not by walking from the last)
    out = {}
    for p in range(8, len(data) - 8):
        if data[p + 1] != 0x07 or data[p] not in (0x00, 0x80):
            continue
        i, n = struct.unpack("<ii", data[p - 8:p])
        if n != 0 or not 0 <= i < len(names) or not names[i][:1].isupper():
            continue
        q = p + 2 + (1 if data[p] & 0x80 else 0)
        count = struct.unpack("<i", data[q:q + 4])[0]
        q += 5
        if not 0 < count < 64 or data[q] != 0x05:
            continue
        choices = []
        for _ in range(count):
            if data[q] != 0x05:
                break
            sound, weight = fname(q + 1), struct.unpack("<i", data[q + 9:q + 13])[0]
            choices.append([sound, weight])
            q += 14
        if choices and all(c[0] for c in choices):
            out.setdefault(names[i], choices)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("%s: %d aliases -> %s" % (os.path.basename(uasset), len(out), out_json))
    return out


if __name__ == "__main__":
    if sys.argv[1] == "bank":
        bank(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "alias":
        alias(sys.argv[2], sys.argv[3])
