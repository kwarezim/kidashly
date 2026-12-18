#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export MACOSX_DEPLOYMENT_TARGET=13.0
work=$(mktemp -d)
app="$work/KiDashly.app"
bin="$app/Contents/MacOS"
mkdir -p "$bin" dist
version=$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' Info.plist)
archive="dist/KiDashly-$version${RELEASE_SUFFIX:-}-macOS-$(uname -m).zip"
cp Info.plist "$app/Contents/"
/usr/libexec/PlistBuddy -c 'Delete LSUIElement' "$app/Contents/Info.plist"
/usr/libexec/PlistBuddy -c 'Set CFBundleIdentifier local.kidashly.desktop' "$app/Contents/Info.plist"
/usr/libexec/PlistBuddy -c 'Add LSMinimumSystemVersion string 13.0' "$app/Contents/Info.plist"
.venv/bin/python -m PyInstaller --log-level WARN --onefile --name KiDashlyServer \
  --specpath "$work" --workpath "$work/build" --distpath "$bin" --add-data "$PWD/editor.html:." \
  --add-data "$PWD/reader.js:." --add-data "$PWD/reader.css:." "$PWD/server.py"
xcrun swiftc -swift-version 5 -O -framework AppKit -framework WebKit -framework UserNotifications Desktop.swift -o "$bin/KiDashly"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
ditto -c -k --keepParent "$app" "$archive"
shasum -a 256 "$archive"
