#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

export JAVA_HOME="${JAVA_HOME:-/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home}"
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$PATH"

API_BASE="${API_BASE:-https://finger-rumadi.cmfsa-iq.com/api/v1}"

echo "JAVA_HOME=$JAVA_HOME"
java -version
flutter pub get
flutter build apk --release --target-platform=android-arm64 \
  --dart-define=API_BASE="$API_BASE"

echo ""
echo "APK ready:"
ls -lh build/app/outputs/flutter-apk/app-release.apk
