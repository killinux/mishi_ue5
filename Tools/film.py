"""Make a multi-angle film of one action of a showcase slice: it asks which, or takes it on the command line
(user 11-29: "顺带写一个制作视频的脚本，下次我可以自己选做哪个").

    python Tools\\film.py                       lists the outfits and their actions and asks
    python Tools\\film.py g05_s01               that outfit's ultimate (大招)
    python Tools\\film.py a06_s01 skill1        another action: react1 react2 skill1 skill2 skill3 hurt
    (or double-click film.cmd in the project's folder)

    --preview        a small one first (960x540, about three minutes): to look at the views before the full film
    --fps 60         frames a second (60; 30 halves the time and the file)
    --height 1080    the picture's height (720, 1080, 1440, 2160; 16:9)
    --no-captions    without the view's name in the corner (the film as recorded: out\\<slice>_tour_<tag>.mp4)
    --no-open        do not open the film when it is done
    --name 汹涌水幕   what the action is called in the title and the file name (default: its button's name, 技能 2)
    --yes            do not ask when the graphics card is busy

What it does: the storyboard (Tools/make_angles_tour.py: the action once from every view, a stance before and after),
the recording (Tools/ue.ps1 tour: offscreen, no window; the sound at -16 LUFS), the views' names and the fades
(Tools/tour_captions.py), a look for frames with something before the lens (Tools/film_scan.py) - and the film opens.
The film: out\\<slice>\\<outfit>_<action>_多机位.mp4.  System Python with numpy and Pillow; nothing else may be recording.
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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_angles_tour  # noqa: E402


def slices():
    """[(name, title, slice.json's data)] of the showcase slices that are imported (a level of that name is there)."""
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "Import", "*", "slice.json"))):
        name = os.path.basename(os.path.dirname(path))
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        if s.get("kind") == "showcase" and os.path.isfile(os.path.join(ROOT, "Content", "Mishi", "Maps", name + ".umap")):
            out.append((name, re.sub(r"\s*[（(][^（()）]*[)）]\s*$", "", s.get("title") or name), s))
    return out


def ask(prompt, count, default):
    """A number 1..count from the keyboard (Enter = the default); the default at once where nobody can be asked."""
    if not sys.stdin or not sys.stdin.isatty():
        return default
    while True:
        text = input(prompt).strip()
        if not text:
            return default
        if text.isdigit() and 1 <= int(text) <= count:
            return int(text) - 1
        print("  请输入 1 到 %d 之间的数字" % count)


def card():
    """(MiB in use, MiB in all, percent busy) of the graphics card, or None."""
    try:
        line = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"]).decode().splitlines()[0]
        return tuple(int(x.strip()) for x in line.split(","))
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description="a multi-angle film of one action of a showcase slice")
    ap.add_argument("slice", nargs="?")
    ap.add_argument("action", nargs="?")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--no-open", action="store_true")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--name", default="", help="the action's name in the title and the file name")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(line_buffering=True)        # what this says and what the tools it runs say, in their order
    except Exception:
        pass

    have = slices()
    if not have:
        sys.exit("没有已导入的展示切片（Import\\<切片>\\slice.json + Content\\Mishi\\Maps\\<切片>.umap）")
    if a.slice:
        pick = next((x for x in have if x[0] == a.slice or x[0].split("_")[0] == a.slice), None)
        if not pick:
            sys.exit("没有 %s 这个切片；可选：%s" % (a.slice, "、".join(x[0] for x in have)))
    else:
        print("可以做多机位视频的服装：")
        for k, (name, title, _) in enumerate(have):
            print("  %d  %-9s %s" % (k + 1, name, title))
        pick = have[ask("选哪一套（数字，回车 = 1）：", len(have), 0)]
    name, title, s = pick
    acts = make_angles_tour.actions(s)
    if a.action:
        act = next((x for x in acts if x[0] == a.action), None)
        if not act:
            sys.exit("%s 没有 %s 这个动作；可选：%s" % (name, a.action, "、".join("%s（%s）" % (t, lab) for t, lab, _ in acts)))
    else:
        default = next((k for k, x in enumerate(acts) if x[0] == "skill3"), 0)
        if a.slice:
            act = acts[default]
        else:
            print("%s 的动作：" % title)
            for k, (trig, label, seconds) in enumerate(acts):
                print("  %d  %-7s %s（%.1f 秒）" % (k + 1, trig, label, seconds))
            act = acts[ask("选哪个动作（数字，回车 = %s）：" % acts[default][1], len(acts), default)]
    trig, label, _ = act
    if a.name:
        label = a.name

    height = 540 if a.preview else a.height
    width = height * 16 // 9
    board, seconds, said = make_angles_tour.write(os.path.join(ROOT, "Import", name), trig)
    frames = int(seconds * a.fps)
    print("\n%s · %s：%d 个机位，成片 %.0f 秒，%dx%d，%d 帧/秒（%d 帧%s）" % (
        title, label, len(json.load(open(board, encoding="utf-8"))) - 1, seconds, width, height, a.fps, frames, "，小样" if a.preview else ""))
    # the recording wants about 6 GB of the card for itself, and the frames some 6 MB each on the disk until they are packed
    got = card()
    if got:
        used, total, busy = got
        print("显卡：已用 %.1f / %.0f GB，负载 %d %%" % (used / 1024.0, total / 1024.0, busy))
        if total - used < (4500 if a.preview else 6500) and not a.yes:
            if not sys.stdin or not sys.stdin.isatty():
                sys.exit("显卡被别的程序占着（剩 %.1f GB）：等它空出来，或者加 --yes 照录" % ((total - used) / 1024.0))
            if input("显卡剩的显存不多，录制可能很慢或者失败。继续吗？（y / 回车 = 不录）：").strip().lower() not in ("y", "yes"):
                sys.exit("没有录")
    busy = subprocess.run(["tasklist", "/FI", "IMAGENAME eq UnrealEditor.exe", "/NH"], capture_output=True).stdout.decode("gbk", "replace")
    if "UnrealEditor.exe" in busy:
        print("注意：有 Unreal 的窗口或编辑器开着——录制照常进行，只是会慢一些。")

    tag = "angles" + ("" if trig == "skill3" else "_" + trig) + ("_preview" if a.preview else "")
    raw = os.path.join(ROOT, "out", "%s_tour_%s.mp4" % (name, tag))
    if os.path.isfile(raw):
        os.remove(raw)
    started = time.time()
    print("开始录制（离屏，不会弹窗口）……")
    code = subprocess.call(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, "ue.ps1"), "tour", "-Slice", name,
                            "-Shots", board, "-Tag", tag, "-ResX", str(width), "-ResY", str(height), "-Fps", str(a.fps), "-Lufs", "-16"])
    if not os.path.isfile(raw) or os.path.getsize(raw) < 100000:
        sys.exit("没有录出来（ue.ps1 退出码 %d）：看 Saved\\Logs 里最新的日志" % code)
    # (the next recording of this slice writes over Saved\MishiTour\<slice>: a copy beside the film keeps its timeline -
    # its captions can be made again from it)
    timeline = os.path.splitext(raw)[0] + ".timeline.json"
    shutil.copyfile(os.path.join(ROOT, "Saved", "MishiTour", name, "timeline.json"), timeline)
    film = raw
    if not a.no_captions:
        suit = title.split("·")[-1].strip()
        film = os.path.join(ROOT, "out", name, "%s_%s_多机位%s.mp4" % (suit, label.replace(" ", ""), "_小样" if a.preview else ""))
        code = subprocess.call([sys.executable, os.path.join(HERE, "tour_captions.py"), raw, timeline, board, film,
                                "--title", "%s · %s" % (title, label), "--fade-in", "0.4", "--fade-out", "1.0"])
        if code != 0 or not os.path.isfile(film):
            print("字幕没有加上（退出码 %d）：成片是没有字的 %s" % (code, raw))
            film = raw
    # a look through it: frames where the whole picture goes soft or black in one pass alone = the lens met something of
    # the stage there (a blow's flash comes at the same moment in several passes: that is the effect)
    try:
        import film_check
        found, light, _ = film_check.lapses(raw, timeline, board)
        labels = {b.get("name"): (b.get("label") or b.get("name")) for b in json.load(open(board, encoding="utf-8"))}
        alone = [x for x in found if x[6]]
        if alone:
            print("\n检查：有 %d 处画面突然变糊或变黑，只出现在一个机位里——多半是镜头擦到了舞台边上的东西（柱子、栏杆）：" % len(alone))
            for shot, first, count, at, action, black, _ in alone:
                print("   %s：这一段的第 %.1f 秒，%d 帧%s" % (labels.get(shot, shot), at, count, "全黑" if black else "发糊"))
            print("   改法：在 Tools\\make_angles_tour.py 的 OWN 里给 %s 的这个机位把 zoom 调小一点（1.05 左右），再做一次。" % name)
        else:
            print("\n检查：没有发现镜头被挡或擦到东西的帧。")
    except Exception as e:
        print("\n检查没有跑成（%s）；成片不受影响。" % e)
    print("\n做好了，用了 %.1f 分钟：%s" % ((time.time() - started) / 60.0, film))
    if film != raw:
        print("没有字幕的版本：%s" % raw)
    if not a.no_open:
        os.startfile(film)


if __name__ == "__main__":
    main()
