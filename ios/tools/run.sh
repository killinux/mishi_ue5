#!/bin/zsh
# Build, install and start the app in the simulator; a screenshot after a wait.   tools/run.sh [out.png] [seconds] [ENV=VALUE ...]
set -e
cd "$(dirname "$0")/.."
OUT=${1:-/tmp/mishi.png}; WAIT=${2:-8}; shift 2 2>/dev/null || true
DEV="iPhone 18 Pro Max"
xcodebuild -project MishiViewer.xcodeproj -scheme MishiViewer -sdk iphonesimulator -destination "platform=iOS Simulator,name=$DEV" -derivedDataPath build -quiet build 2>&1 | grep -E "error|BUILD FAILED" && exit 1
xcrun simctl bootstatus "$DEV" -b >/dev/null 2>&1 || xcrun simctl boot "$DEV"
xcrun simctl terminate "$DEV" local.mishi.viewer >/dev/null 2>&1 || true
xcrun simctl install "$DEV" build/Build/Products/Debug-iphonesimulator/MishiViewer.app
for kv in "$@"; do export SIMCTL_CHILD_${kv%%=*}="${kv#*=}"; done
xcrun simctl launch "$DEV" local.mishi.viewer >/dev/null
sleep $WAIT
xcrun simctl io "$DEV" screenshot "$OUT" >/dev/null 2>&1
echo "shot $OUT"
