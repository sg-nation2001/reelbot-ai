# SG PDF Editor

Android-first PDF editor built with Expo SDK 54 and React Native.

## Interface
The app defaults to a clean light theme and includes a persistent light/dark theme switch in the home and PDF viewer headers. The viewer keeps the PDF page prominent with quick tools and a separate save action.

## Direct editing of existing PDF text
The current JavaScript fallback viewer and pdf-lib tools cannot rewrite arbitrary existing text objects. The optional Nutrient React Native native editor path has been wired behind a licence gate:
- Dependency: `@nutrient-sdk/react-native` 4.5.1.
- Expo config plugin: `@nutrient-sdk/react-native`.
- Requires a valid Android licence key and the Content Editor licence component.
- Configure `EXPO_PUBLIC_NUTRIENT_LICENSE_KEY` and set `EXPO_PUBLIC_NUTRIENT_CONTENT_EDITOR_ENABLED=true` only after the matching Content Editor licence entitlement is active.
- In the PDF viewer, choose **Edit text**, then double-tap an existing paragraph/text block. The editor starts from the selected block's existing styling; the app does not apply its own font, size, or colour overrides.
- Do not use the native formatting controls when the goal is to keep the original typography. Exact fidelity still depends on font data embedded in or available to the PDF and must be verified with representative files.
- Nutrient documents left-to-right (LTR) text editing only. Scanned/image-only pages need OCR before their text can be edited.

Official guides:
- https://www.nutrient.io/guides/react-native/editor/
- https://www.nutrient.io/guides/react-native/getting-started/
- https://www.nutrient.io/guides/react-native/about/licensing/

## Existing fallback tools
Open and view PDFs, persistent recent history, merge, split, rotate, reorder, delete and insert pages, add text/image overlays, visual cover-and-replace, highlight, typed signature, watermarks, page numbers, fill supported AcroForm fields, convert images to PDF and export to a selected folder.

## Important limitations
Cover-and-replace and whiteout are visual overlays, not secure redaction. OCR (including Malayalam), secure redaction, arbitrary existing image-object editing, PDF-to-Word/Excel/PowerPoint, advanced compression, encryption/decryption, robust password workflows and exact editing of every possible PDF font remain unimplemented.

## Build and release
The EAS Android build workflow is manual-dispatch only. No push-triggered build will run. A custom native build is required after the native editor integration is configured, and **must be explicitly approved by the user**.

## Storage
Imported PDFs are saved in the app-private documents folder. The existing fallback tools save new copies. The native content editor uses the imported document's writable app-private path.
