#!/bin/zsh
# Make the app buildable from a fresh clone plus the local-only folder `local/` (backed up apart from git: the repo is public).
#   local/src/          the nude Inase body: Import/eros04_10 (FBX, per-frame tracks) + textures (PNG)   - needed
#   local/icon.png      the app icon (a render of the game model)                                         - optional
#   local/windows_tars/ what was copied off the Windows PC as it came (UE Content: no use without UE)     - not needed here
# Then: cd ios && tools/run.sh            (needs Xcode and xcodegen: brew install xcodegen)
set -e
cd "$(dirname "$0")/../.."
LOCAL=${1:-local}
[[ -d $LOCAL/src/Import/eros04_10 ]] || { echo "no $LOCAL/src/Import/eros04_10 - copy the local folder here first"; exit 1; }
python3 ios/tools/export_model.py $LOCAL/src/Import/eros04_10 $LOCAL/src/textures ios/MishiViewer/Assets
[[ -f $LOCAL/icon.png ]] && cp $LOCAL/icon.png ios/MishiViewer/Media.xcassets/AppIcon.appiconset/icon.png
cd ios && xcodegen generate
echo "ready: cd ios && tools/run.sh"
