# SG PDF Editor

Android-first PDF editor built with Expo SDK 54, React Native 0.81 and a local Android PDFBox module.

## Main features

The first release stays focused on three workflows:

- **Edit PDF** — view a PDF and select existing text for direct text editing.
- **Merge PDF** — combine two or more PDFs into one document.
- **Split PDF** — export validated page ranges into separate PDF files.

Imported source PDFs are kept unchanged. Editing and page operations create new files in the app-private documents folder.

## Existing text editing: custom glyph-level engine

The Android `pdf-text-engine` module uses PDFBox-Android to trace rendered glyphs to their original page/Form XObject content-stream operands. It records the source text-show operator, exact encoded byte ranges, font resource, text state, colour, glyph position and advance. It edits the source PDF text operators instead of using a white cover and substitute-font redraw.

The engine can replace a selected horizontal, single-style line even when it is fragmented across multiple `Tj` / `TJ` operators or separately positioned runs. It retains the original font resource and measures the replacement against the selected line's original advance. A saved edit is written to a temporary file, reopened, and checked for page count and the expected replacement text at the original page location before it is accepted.

The editor deliberately rejects selections it cannot safely preserve: multi-line or mixed-style selections, rotated/vertical or right-to-left text, unsupported font encodings, a line spanning separate content streams, reused Form XObject content, and replacements requiring extreme spacing adjustments. Scanned pages and vector-outlined text do not provide editable glyphs.

The UI uses an on-page text input overlay while the user types. The saved PDF is modified at the native content-stream level; the input overlay itself is not embedded in the output. This is not yet a full paragraph reflow engine, and arbitrary line wrapping or mixed-style paragraphs are not supported. The custom engine is not yet universal Sejda-equivalent; Android device acceptance is still required.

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


## Native regression tests

Tests in `modules/pdf-text-engine/android/src/test` cover text split across multiple text-show operators, save/reopen persistence, preserving a following differently styled run after editing across text matrices, and rejection of mismatched selections. The diagnostics workflow runs these tests before the Android release compile.

### Local Windows release build

From `pdf-master`:

```powershell
npm install
npm run build:android:local
```

This uses local Expo prebuild and Gradle on the PC; it does not invoke Expo EAS.
