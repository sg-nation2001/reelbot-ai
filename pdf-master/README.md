# SG PDF Editor

Android-first PDF editor built with Expo SDK 54 and React Native.

## Current source capabilities
Open and render PDFs inside the app, zoom and scroll pages, persistent recent history, merge, split, rotate, reorder, delete and insert pages, add text/image overlays, whiteout and replace visible blocks, highlight, typed signatures, watermarks, page numbers, fill supported AcroForm fields, convert images to PDF, export to a selected folder and share on demand.

## True content editing roadmap
The current JavaScript PDF layer does not directly rewrite existing text objects. The recommended next engine is Nutrient React Native SDK, subject to a valid licence for its Content Editor and Document Editor components. Official guides:
- https://www.nutrient.io/guides/react-native/getting-started/
- https://www.nutrient.io/guides/react-native/editor/
- https://www.nutrient.io/guides/android/faq/licensing/

The SDK requires native Android integration and cannot run in Expo Go. This repository currently keeps the SDK inactive until licence/access details and the native integration path are confirmed. Do not represent direct text/image editing or OCR as available before that work is complete.

## Important limitations
Add text and cover-and-replace are overlay operations. Cover-and-replace is not secure redaction. OCR (including Malayalam), secure redaction, arbitrary existing image-object editing, PDF-to-Word/Excel/PowerPoint, advanced compression, encryption/decryption, and robust password handling are not yet implemented.

## Build and release
A custom native Android build will be needed after the native PDF engine is integrated. **Do not start builds from this branch.** Build only after the user explicitly approves.

## Storage
Imported and edited documents are saved in the app-private documents folder. Export and share are user-initiated.
