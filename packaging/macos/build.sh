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
echo "Building on $(sw_vers -productVersion) with Qt $("$qt/bin/qmake" -query QT_VERSION)"
python3 "$pkg/test_deploy.py" -v
cmake -S "$pkg" -B "$work/build" -DCMAKE_PREFIX_PATH="$qt" \
    -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=26.0 \
    -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/build" --parallel 3
mkdir -p "$stage" "$out" "$mount"
ditto "$work/build/QEdsac.app" "$app"
mkdir -p "$res/Licences"
cp macos/QEdsac.app/Contents/Resources/MacEdsac.icns "$res/"
cp -R src/data/'Edsac Tapes' src/doc "$res/"
chmod -R a-w "$res/Edsac Tapes" "$res/doc"
cp LICENSE AUTHORS.md ACKNOWLEDGMENTS "$pkg"/ThirdParty.txt "$res/Licences/"
for lic in LGPL3 GPL3; do
    curl -fsSL --retry 3 "https://raw.githubusercontent.com/qt/qtbase/5.15/LICENSE.$lic" \
        -o "$res/Licences/LICENSE.$lic"
done
for formula in qt@5 freetype libpng jpeg-turbo; do
    prefix="$(brew --prefix "$formula")"
    folder="$res/Licences/$formula"
    mkdir -p "$folder"
    cp "$prefix/.brew/$formula.rb" "$folder/"
    find -L "$prefix" -maxdepth 1 -type f \( -iname 'license*' -o -iname 'copying*' \) \
        -exec cp {} "$folder/" \;
done
plutil -insert NSHighResolutionCapable -bool YES "$app/Contents/Info.plist"
plutil -insert LSMinimumSystemVersion -string 26.0 "$app/Contents/Info.plist"
plutil -lint "$app/Contents/Info.plist"
python3 "$pkg/deploy.py" "$app" "$qt" "$(brew --prefix)"
# Exercise the alternate entry point in a copy with the same linked libraries.
testapp="$work/Relocation #1/HelloTest.app"
mkdir -p "$(dirname "$testapp")"
ditto "$work/build/HelloTest.app" "$testapp"
for subdir in Frameworks PlugIns Resources; do
    ditto "$app/Contents/$subdir" "$testapp/Contents/$subdir"
done
python3 - "$testapp" "$pkg" "$qt" "$(brew --prefix)" <<'PY'
import sys
from pathlib import Path
from subprocess import run

app, pkg, qt, brew = map(Path, sys.argv[1:])
sys.path.insert(0, str(pkg))
from deploy import Bundler

exe = app / "Contents/MacOS/HelloTest"
bundler = Bundler(app, qt, brew)
for item in bundler.frameworks.glob("*.framework"):
    lib = (item / item.stem).resolve()
    relative = lib.relative_to(bundler.frameworks.resolve())
    bundler.copied[bundler.frameworks / relative] = (qt / "lib" / relative).resolve()
bundler.relocate(exe, exe)
run(["codesign", "--force", "--sign", "-", app], check=True)
run([exe], cwd="/", check=True, timeout=45)
PY
codesign --force --sign - "$app"
ln -s /Applications "$stage/Applications"
ln -s QEdsac.app/Contents/Resources/Licences "$stage/Licences"
cp "$pkg/Install.txt" "$stage/"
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
