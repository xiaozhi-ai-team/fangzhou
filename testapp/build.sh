#!/bin/bash
# Build minimal smoke APK com.peter.hello (no Gradle).
set -e
cd "$(dirname "$0")"
export JAVA_HOME="$PWD/../runtime/java"
export PATH="$JAVA_HOME/bin:$PATH"
BT="$PWD/../runtime/android-sdk/build-tools/34.0.0"
AJ="$PWD/../runtime/android-sdk/platforms/android-30/android.jar"
mkdir -p build/classes build/dex
javac -source 8 -target 8 -bootclasspath "$AJ" -d build/classes src/com/peter/hello/MainActivity.java
"$BT/d8" --lib "$AJ" --min-api 26 --output build/dex build/classes/com/peter/hello/MainActivity.class
"$BT/aapt2" link -o build/unsigned.apk -I "$AJ" --manifest AndroidManifest.xml --min-sdk-version 26 --target-sdk-version 30
(cd build && zip -q unsigned.apk -j dex/classes.dex)
"$BT/zipalign" -f 4 build/unsigned.apk build/aligned.apk
[ -f build/debug.keystore ] || keytool -genkeypair -keystore build/debug.keystore -storepass android -keypass android -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 -dname 'CN=Peter Debug'
"$BT/apksigner" sign --ks build/debug.keystore --ks-pass pass:android --key-pass pass:android --out build/peter-hello.apk build/aligned.apk
"$BT/apksigner" verify build/peter-hello.apk && echo "OK build/peter-hello.apk"
