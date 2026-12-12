#!/bin/zsh
# Make the app buildable from a fresh clone plus the local-only folder `local/` (backed up apart from git: the repo is public).
#   local/src/          the nude Inase body: Import/eros04_10 (FBX, per-frame tracks) + textures (PNG)   - needed
#                       her outfits: Import/a08_s01 (嫉妒女神: female.fbx + female_anim.json/.bin, its battle moves) + textures - optional
#   local/icon.png      the app icon (a render of the game model)                                         - optional
#   local/windows_tars/ what was copied off the Windows PC as it came (UE Content: no use without UE)     - not needed here
# Then: cd ios && tools/run.sh            (needs Xcode and xcodegen: brew install xcodegen)
set -e
cd "$(dirname "$0")/../.."
LOCAL=${1:-local}
[[ -d $LOCAL/src/Import/eros04_10 ]] || { echo "no $LOCAL/src/Import/eros04_10 - copy the local folder here first"; exit 1; }
python3 ios/tools/export_model.py $LOCAL/src/Import/eros04_10 $LOCAL/src/textures ios/MishiViewer/Assets
# the outfits: only the body-and-clothes parts (the head stays hers), the 4K maps halved
for spec in "a08 a08_s01 pc_a08_hd_skin,pc_a08_hd_body1,pc_a08_hd_body2,wp_a_08_hd"; do
    set -- ${=spec}
    [[ -f $LOCAL/src/Import/$2/female.fbx ]] || continue
    python3 ios/tools/export_model.py --outfit $1 $LOCAL/src/Import/$2 $LOCAL/src/textures ios/MishiViewer/Assets $3
done
for f in ios/MishiViewer/Assets/pc_a08_hd_*.png(N) ios/MishiViewer/Assets/wp_a08_*.png(N); do sips -Z 2048 $f >/dev/null; done
[[ -f $LOCAL/icon.png ]] && cp $LOCAL/icon.png ios/MishiViewer/Media.xcassets/AppIcon.appiconset/icon.png
cd ios && xcodegen generate
echo "ready: cd ios && tools/run.sh"
