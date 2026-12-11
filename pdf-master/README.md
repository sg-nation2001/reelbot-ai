# SG PDF Editor

Android-first PDF editor built with Expo SDK 54 and React Native.

## Text editing

The Android build includes a local Expo native module backed by the Apache-2.0 PdfBox-Android library. It extracts selectable text lines and their page coordinates, font name and approximate font size from text-based PDFs.

From the PDF viewer:
- Choose **Edit text**, then tap a text line on the page to select it.
- Replace or remove the selected line, change the supported font family (Helvetica, Times or Courier), font size, bold, italic and colour.
- Change the selected text box's position and size before applying the edit.
- Use **Find / replace** to replace matching text across all pages.
- Export the edited PDF using **Save to device**.

Text replacement is implemented as a white cover plus a new text layer using pdf-lib. This preserves the rest of the PDF page visually but is not a content-stream rewrite or secure redaction: the original text may remain extractable underneath the cover. The output uses standard PDF fonts and may not reproduce the exact original typeface, kerning or complex text layout. Scanned/image-only pages, outlined text, and phrases that span multiple extracted text lines are not selectable/searchable in this engine. PDFBox extraction is Android-only in this release.

## Interface

The app defaults to a clean light theme and includes a persistent light/dark theme switch in the home and PDF viewer headers. The viewer keeps the PDF page prominent with quick tools and a separate save action.

## Existing PDF tools

Open and view PDFs, persistent recent history, merge, split, rotate, reorder, delete and insert pages, add text/image overlays, visual cover-and-replace, highlight, typed signature, watermarks, page numbers, fill supported AcroForm fields, convert images to PDF and export to a selected folder.

## Important limitations

Cover-and-replace and whiteout are visual overlays, not secure redaction. OCR (including Malayalam), secure redaction, arbitrary existing image-object editing, PDF-to-Word/Excel/PowerPoint, advanced compression, encryption/decryption, and robust password workflows remain unimplemented.

## Build and release

The Android build is launched from GitHub Actions using the **workflow_dispatch** trigger. The workflow runs JavaScript bundling and Android native compilation checks before submitting the release to Expo EAS. A custom native build is required for the PDFBox-based Android text extraction module.

## Storage

Imported PDFs are saved in the app-private documents folder. The existing tools save new copies rather than overwriting imported source files.
