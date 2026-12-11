# SG PDF Editor

Android-first PDF editor built with Expo SDK 54 and React Native.

## Current source capabilities
Open and render PDFs inside the app, zoom and scroll pages, persistent recent history, merge, split, rotate, reorder, delete and insert pages, add text/image overlays, whiteout and replace visible blocks, highlight, typed signatures, watermarks, page numbers, fill supported AcroForm fields, convert images to PDF, export to a selected folder and share on demand.

## Editing distinction
Existing text objects embedded in page content streams are not directly rewritten by the current JavaScript PDF library. Add text and cover-and-replace are overlay tools. Cover-and-replace is not certified secure redaction. OCR, hand-drawn signatures, real image recompression, encryption/decryption and PDF-to-Word are not included in this build.

## Build
Use EAS Build with the preview profile for an installable APK. The PDF viewer and blob utility require custom native code, so a fresh EAS build is required. Expo Go cannot load these modules.

## Storage
Imported and edited documents are saved in the app-private documents folder. Export and share are user-initiated.