#!/bin/sh
# Builds "MOR FullscreenKeeper.app" and prints where it is. Nothing is installed.
#
# The app is signed ad hoc unless SIGN_IDENTITY names a certificate. With an ad hoc signature
# macOS treats every build as a new app, so permissions have to be given again after a rebuild.
set -eu
cd "$(dirname "$0")"

target=$(cargo metadata --format-version 1 --no-deps |
    sed -n 's/.*"target_directory":"\([^"]*\)".*/\1/p')
version=$(cargo pkgid | sed 's/.*[#@]//')
app="$target/bundle/MOR FullscreenKeeper.app"

cargo build --release -p mor-fullscreenkeeper
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp "$target/release/mor-fullscreenkeeper" "$app/Contents/MacOS/"
cp LICENSE "$app/Contents/Resources/LICENSE"
cat > "$app/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleIdentifier</key><string>dev.mor.fullscreenkeeper</string>
    <key>CFBundleName</key><string>MOR FullscreenKeeper</string>
    <key>CFBundleExecutable</key><string>mor-fullscreenkeeper</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>$version</string>
    <key>CFBundleVersion</key><string>$version</string>
    <key>LSMinimumSystemVersion</key><string>13.0</string>
    <key>LSUIElement</key><true/>
</dict>
</plist>
EOF
codesign --force --options runtime --sign "${SIGN_IDENTITY:--}" "$app"
echo "$app"
