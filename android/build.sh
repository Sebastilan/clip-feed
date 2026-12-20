#!/usr/bin/env bash
# Build an unsigned APK for a local server.
set -euo pipefail
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:?Set ANDROID_HOME}
bt="$sdk/build-tools/34.0.0"
jar="$sdk/platforms/android-34/android.jar"
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
mkdir -p "$w"/{res/values,gen,classes}
echo '<resources><string name="base_url">http://localhost:8000/</string></resources>' > "$w/res/values/config.xml"
"$bt/aapt2" compile --dir "$w/res" -o "$w/res.zip"
"$bt/aapt2" link -o "$w/base.apk" -I "$jar" --manifest AndroidManifest.xml --java "$w/gen" "$w/res.zip"
javac --release 11 -cp "$jar" -d "$w/classes" "$w/gen/org/example/shorts/R.java" MainActivity.java
"$bt/d8" --lib "$jar" --min-api 24 --output "$w" "$w"/classes/org/example/shorts/*.class
(cd "$w" && zip -q base.apk classes.dex)
"$bt/zipalign" -f 4 "$w/base.apk" player-unsigned.apk
