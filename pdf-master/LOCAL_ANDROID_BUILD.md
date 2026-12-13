# Local Android build (Windows)

This is the existing SG PDF Editor app in this folder. Keep the application ID `com.sgnation.sgpdfeditor`; do not create a second Expo project.

## Requirements

- Node.js 22 LTS (or a compatible Node 20.19+ runtime for Expo SDK 54)
- JDK 17, with `java` available on PATH
- Android SDK command-line tools, platform-tools, at least one Android platform and matching build-tools
- Windows PowerShell

Nox Player is useful for running the finished APK, but Nox by itself is not the Android SDK and does not compile APKs. The Android SDK is still required for Gradle.

## Build

Open PowerShell in `pdf-master` and run:

```powershell
$env:JAVA_HOME = "C:\\Program Files\\Eclipse Adoptium\\jdk-17.0.21.1-hotspot"
$env:ANDROID_HOME = "$env:LOCALAPPDATA\\Android\\Sdk"
$env:ANDROID_SDK_ROOT = $env:ANDROID_HOME
.\scripts\build-local-android.ps1
```

Adjust the two paths to the actual JDK and Android SDK locations on the PC. The script checks prerequisites, installs dependencies, generates the PNG icon from the committed SVG, runs Expo prebuild, compiles the release APK with Gradle, and copies the result to:

`pdf-master/dist/SG-PDF-Editor-local-release.apk`

The first build may take longer because Gradle downloads its required components. Later builds reuse the local Gradle cache.

## Nox Player

After the APK exists, install it into Nox using Nox's APK-install control or its ADB connection. The emulator connection is only needed for installation/testing, not for compiling the APK. Do not assume a Nox ADB port; use the port shown by the installed Nox instance.

## Safety

The script does not clean or delete the generated Android project. Review native dependency/configuration changes before accepting any Expo prebuild changes. A successful build still needs functional PDF regression testing on representative documents.
