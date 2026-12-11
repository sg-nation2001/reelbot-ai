# SG PDF Editor — implementation status

Updated: 2026-12-11 (source-only UI and native-engine preparation)

## UI changes in source
- Added a clean light theme as the default appearance.
- Added a persistent light/dark theme switch in the home and PDF viewer headers.
- Refreshed the workspace, cards, page stage, modals, and controls using a simple light palette.
- Added a dedicated **Edit text** action in the PDF viewer.

## Direct editing of existing PDF text
- Added the Nutrient React Native SDK 4.5.1 dependency and Expo config plugin.
- The viewer switches to NutrientView only when an Android licence key is provided and the Content Editor entitlement is explicitly enabled.
- When enabled, the Edit text action enters native content-editing mode; users then double-tap an existing paragraph/text block to edit it.
- The app does not apply its own font, size, or colour values to existing text. The native editor starts from the selected block's style where supported.
- When the licence/entitlement is missing, the fallback viewer remains active and the Edit text action explains that direct text editing is not enabled. It does not fake an edit using overlay text.

## Native editor limitations and safeguards
- Text content editing requires the Content Editor licence component and a writable PDF location.
- Nutrient documents text editing as left-to-right (LTR) only. Scanned/image-only pages require OCR first.
- Native editing exposes formatting controls; this React Native integration does not yet lock every font/style control against user changes. To preserve the source typography, leave those controls untouched.
- Exact visual preservation depends on the PDF's embedded/available font data and needs real-file testing. Do not promise identical font rendering for every PDF.
- The SDK's demo mode is limited and watermarked; it is not a production licence.
- OCR (including Malayalam), secure redaction, arbitrary PDF image-object editing, DOCX/XLSX/PPTX conversion, advanced compression, password workflows, metadata editing and comparison remain unimplemented.

## Existing fallback tools
- Native PDF viewer (react-native-pdf), recent history, local file import, merge, split, rotate, reorder, delete and insert pages.
- Text/image overlays, visual cover-and-replace, highlights, typed signatures, watermarks, page numbers, AcroForm filling and images-to-PDF.
- Visual cover/whiteout overlays are not secure redaction.

## Build policy
- The Android EAS build workflow is manual-dispatch only. No automatic build runs on pushes.
- This branch contains source changes only. No build, APK/AAB generation, deployment, or workflow dispatch was started.
- Build only after the user explicitly approves.
