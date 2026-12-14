# SG PDF Editor

Android-first PDF editor built with Expo SDK 54, React Native 0.81 and a local Android PDFBox module.

## Main features

The first release stays focused on three workflows:

- **Edit PDF** — view a PDF and select existing text for direct text editing.
- **Merge PDF** — combine two or more PDFs into one document.
- **Split PDF** — export validated page ranges into separate PDF files.

Imported source PDFs are kept unchanged. Editing and page operations create new files in the app-private documents folder.

## Existing text editing: current implementation and limits

The Android text engine uses PDFBox-Android to extract visible text blocks and their approximate page coordinates, then edits the original page content stream.

The current replacement implementation can edit a selected text string only when it maps unambiguously to one text operand in a top-level page content stream (`Tj` or one `TJ` array element). It attempts to keep the original font resource and compensate for the changed text width.

It may reject text split across multiple PDF operations, repeated ambiguous strings, text stored in nested Form XObjects, outlined/vector text, scanned pages, and replacement characters not supported by the embedded font. This guard protects the user's document from accidental edits elsewhere on the page. The engine is **not yet equivalent to Sejda** and has not yet passed complete Android device acceptance tests.

The saved native edit is reopened and checked for page count and the expected text. This is a basic integrity check, not a guarantee that every visual detail, spacing value, or line wrap is preserved. Exact appearance depends on the source PDF structure and its fonts.

## Save and split safeguards

- PDF outputs are written to a temporary file first.
- The temporary PDF is reopened and page count is checked before it is moved to its final filename.
- Split ranges are validated as whole page numbers before any output files are created.
- If one split output fails, any earlier outputs from that same split operation are removed.
- Rapid repeated actions are guarded to prevent concurrent PDF writes in the app.

## Local Android build (Windows)

From the `pdf-master` folder in VS Code terminal:

```powershell
npm install
npm run build:android:local
```

The local build command does not invoke EAS. It runs Expo prebuild and the Android Gradle release task on your Windows PC.

The APK is generated under:

```
pdf-master/android/app/build/outputs/apk/release/app-release.apk
```

The diagnostics workflow also performs an Android Gradle release compile on GitHub Actions. It does **not** invoke Expo EAS or consume the user's Expo cloud build quota. The separate EAS workflow is not used by this local-build path.

## Important limitations

Scanned pages need OCR before their text can be edited. Text converted to vector outlines is not selectable text. The current app does not provide OCR, secure redaction, password recovery, or arbitrary editing of embedded image objects. A white cover/overlay is not secure redaction.

## Storage

Imported PDFs and generated outputs are stored inside the app's private documents directory. The original imported PDF is not overwritten by the editing workflows.
