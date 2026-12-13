param(
  [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "SG PDF Editor - local Android release build" -ForegroundColor Cyan

# Java 17 is the supported baseline for this Expo SDK 54 / React Native 0.81 project.
if (-not (Get-Command java -ErrorAction SilentlyContinue)) {
  throw "Java was not found on PATH. Configure JAVA_HOME to your installed JDK 17."
}
$javaOutput = (& java -version 2>&1 | Out-String)
if ($javaOutput -notmatch 'version "17\.') {
  throw "This project requires JDK 17. Detected: $javaOutput"
}

$sdk = $env:ANDROID_HOME
if (-not $sdk) { $sdk = $env:ANDROID_SDK_ROOT }
if (-not $sdk -or -not (Test-Path $sdk)) {
  throw "Android SDK not found. Set ANDROID_HOME to your Android SDK directory. Nox alone is not an Android build SDK."
}
$env:ANDROID_HOME = $sdk
$env:ANDROID_SDK_ROOT = $sdk

if (-not (Test-Path (Join-Path $sdk "platform-tools"))) {
  throw "Android SDK platform-tools are missing from $sdk."
}

if (-not $SkipInstall) {
  Write-Host "Installing project dependencies..."
  npm install
}

if (-not (Test-Path (Join-Path $ProjectRoot "node_modules"))) {
  throw "node_modules is missing. Run npm install or rerun without -SkipInstall."
}

Write-Host "Generating the app icon from the committed SVG..."
npm run assets:icon

Write-Host "Generating the native Android project (existing source files are preserved)..."
npx expo prebuild --platform android --no-install

$gradle = Join-Path $ProjectRoot "android\gradlew.bat"
if (-not (Test-Path $gradle)) {
  throw "Expo prebuild did not generate android\gradlew.bat."
}

Write-Host "Compiling release APK locally..."
Push-Location (Join-Path $ProjectRoot "android")
try {
  & .\gradlew.bat :app:assembleRelease
  if ($LASTEXITCODE -ne 0) { throw "Gradle release build failed with exit code $LASTEXITCODE." }
}
finally {
  Pop-Location
}

$apk = Join-Path $ProjectRoot "android\app\build\outputs\apk\release\app-release.apk"
if (-not (Test-Path $apk)) {
  throw "Gradle completed but the expected APK was not found at $apk."
}

$outDir = Join-Path $ProjectRoot "dist"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$target = Join-Path $outDir "SG-PDF-Editor-local-release.apk"
Copy-Item $apk $target -Force
Write-Host "BUILD SUCCESS: $target" -ForegroundColor Green
