# SG PDF Editor — implementation status

Updated: 2026-12-11

## Implemented in source (Android device testing still required)
- Native PDF viewer with zoom, scroll, page count and link taps.
- Recent document history persisted across app restarts using Expo SQLite key-value storage.
- Import PDFs into app-private document storage; edited files are saved as new copies.
- Merge, split by page range, rotate selected or all pages, reorder pages, delete pages, insert blank pages.
- Add text overlays, cover-and-replace visual overlays, whiteout rectangles, highlight rectangles and image overlays.
- Typed italic signature placement, watermarks, page numbers, and filling supported AcroForm fields.
- Convert selected images into a PDF.
- Explicit save/export via Android Storage Access Framework and user-initiated sharing.
- Dark UI refresh and SG PDF Editor icon.

## Important limitations
- Text already printed into a PDF page content stream is not directly rewritten as editable text. Add text and cover-and-replace are overlay operations.
- Cover-and-replace only visually masks old content. It is not secure redaction and does not remove underlying text or metadata.
- OCR, hand-drawn signature capture, true arbitrary text/image object editing, PDF-to-Word, true content recompression, PDF encryption/decryption and password-protected PDF opening are not implemented.
- Complex, encrypted or damaged PDFs may not render or process correctly.
- No functionality is device-verified until the APK is installed and tested on an Android phone.

## Build
- The viewer uses native modules react-native-pdf and react-native-blob-util.
- A fresh EAS custom Android build is required; Expo Go cannot load these native modules.
- Expo SDK 54 plugin versions are pinned according to the plugin compatibility table.