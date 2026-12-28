#!/bin/bash
# Build PeterProbe APK: GMS availability/location/maps/signin + WebView/network/permission probes.
set -e
cd "$(dirname "$0")"
export JAVA_HOME="$PWD/../runtime/java"
export PATH="$JAVA_HOME/bin:$PATH"
BT="$PWD/../runtime/android-sdk/build-tools/35.0.0"
AJ="$PWD/../runtime/android-sdk/platforms/android-30/android.jar"
CP=$(ls libs/*.jar | tr '\n' ':' | sed 's/:$//')
mkdir -p build/classes build/dex
javac -source 8 -target 8 -bootclasspath "$AJ" -cp "$CP" -d build/classes src/com/peter/probe/MainActivity.java
"$BT/d8" --lib "$AJ" --min-api 26 --output build/dex build/classes/com/peter/probe/*.class libs/*.jar
"$BT/aapt2" link -o build/unsigned.apk -I "$AJ" --manifest AndroidManifest.xml --min-sdk-version 26 --target-sdk-version 30
(cd build && zip -q unsigned.apk -j dex/classes*.dex)
"$BT/zipalign" -f 4 build/unsigned.apk build/aligned.apk
cp ../testapp/build/debug.keystore build/debug.keystore 2>/dev/null || keytool -genkeypair -keystore build/debug.keystore -storepass android -keypass android -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 -dname 'CN=Peter Debug'
"$BT/apksigner" sign --ks build/debug.keystore --ks-pass pass:android --key-pass pass:android --out build/peter-probe.apk build/aligned.apk
"$BT/apksigner" verify build/peter-probe.apk && ls -l build/peter-probe.apk && echo "OK build/peter-probe.apk"
