#!/bin/bash
# Run from any directory. All intermediates are in a new temporary folder.
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"
pkg="$root/packaging/macos"
if [[ "$(uname -s)" != Darwin || "$(uname -m)" != arm64 ]]; then
    echo "Build on an Apple silicon Mac using an arm64 shell." >&2
    exit 1
fi
work="$(mktemp -d "${TMPDIR:-/tmp}/qedsac.XXXXXXXX")"
mount="$work/Check #1"
cleanup() {
    if [[ -d "$mount/QEdsac.app" ]]; then hdiutil detach "$mount" || return; fi
    rm -rf "$work"
}
trap cleanup EXIT
stage="$work/disk"
app="$stage/QEdsac.app"
res="$app/Contents/Resources"
out="$root/dist"
qt="$(brew --prefix qt@5)"
export PYTHONDONTWRITEBYTECODE=1
target="$(sw_vers -productVersion | cut -d. -f1).0"
echo "Building on $(sw_vers -productVersion) with Qt $("$qt/bin/qmake" -query QT_VERSION)"
python3 "$pkg/test_deploy.py" -v
xcrun clang++ -std=c++17 -arch arm64 -Isrc "$pkg/test_memory.cc" src/tank.cc -o "$work/test_memory"
"$work/test_memory"
cmake -S "$pkg" -B "$work/build" -DCMAKE_PREFIX_PATH="$qt" \
    -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET="$target" \
    -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/build" --parallel 3
mkdir -p "$stage" "$out" "$mount"
ditto "$work/build/QEdsac.app" "$app"
mkdir -p "$res/Licences"
cp macos/QEdsac.app/Contents/Resources/MacEdsac.icns "$res/"
cp -R src/data/'Edsac Tapes' src/doc "$res/"
find "$res/Edsac Tapes" "$res/doc" -type f -exec chmod a-w {} +
cp LICENSE AUTHORS.md ACKNOWLEDGMENTS "$pkg"/ThirdParty.txt "$res/Licences/"
for lic in LGPL3 GPL3; do
    curl -fsSL --retry 3 "https://raw.githubusercontent.com/qt/qtbase/c68297f66533200c9ff626b056d096c78b4b94db/LICENSE.$lic" \
        -o "$res/Licences/LICENSE.$lic"
done
(cd "$res/Licences" && shasum -a 256 -c - <<'SUMS'
8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903  LICENSE.GPL3
da7eabb7bafdf7d3ae5e9f223aa5bdc1eece45ac569dc21b3b037520b4464768  LICENSE.LGPL3
SUMS
)
for formula in qt@5 freetype libpng glib gettext pcre2 zstd brotli md4c; do
    prefix="$(brew --prefix "$formula")"
    folder="$res/Licences/$formula"
    mkdir -p "$folder"
    cp "$prefix/.brew/$formula.rb" "$folder/"
    find -L "$prefix" -maxdepth 1 -type f \( -iname 'license*' -o -iname 'copying*' \) \
        -exec cp {} "$folder/" \;
done
plutil -insert NSHighResolutionCapable -bool YES "$app/Contents/Info.plist"
plutil -insert LSMinimumSystemVersion -string "$target" "$app/Contents/Info.plist"
plutil -lint "$app/Contents/Info.plist"
# Temporarily add the test executable so both entry points use the exact
# same copies of the libraries and data. Only the simulator goes on the disk.
cp "$work/build/HelloTest.app/Contents/MacOS/HelloTest" "$app/Contents/MacOS/"
python3 "$pkg/deploy.py" "$app" "$qt" "$(brew --prefix)"
python3 - "$app/Contents/MacOS/HelloTest" <<'PY'
import subprocess
import sys

subprocess.run([sys.argv[1]], cwd="/", check=True, timeout=45)
PY
rm "$app/Contents/MacOS/HelloTest"
codesign --force --sign - "$app"
ln -s /Applications "$stage/Applications"
ln -s QEdsac.app/Contents/Resources/Licences "$stage/Licences"
sed "s/macOS 26/macOS $target or later/" "$pkg/Install.txt" > "$stage/Install.txt"
name=QEdsac-1.0-macOS-arm64.dmg
hdiutil create -quiet -volname 'QEdsac 1.0' -fs HFS+ -format UDZO \
    -srcfolder "$stage" "$work/$name"
hdiutil verify "$work/$name"
hdiutil attach -readonly -nobrowse -mountpoint "$mount" "$work/$name"
test "$(readlink "$mount/Applications")" = /Applications
python3 "$pkg/verify.py" "$mount/QEdsac.app"
hdiutil detach "$mount"
cp "$work/$name" "$out/"
cd "$out"
shasum -a 256 "$name" | tee "$name.sha256"
ls -lh "$name"
