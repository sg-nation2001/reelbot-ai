# SG PDF Editor — implementation status

Updated: 2026-12-11 (source-only preparation; no build requested or run)

## Existing implemented source features (device testing still required)
- Native PDF viewer with zoom, scroll, page count and link taps (react-native-pdf).
- Recent document history persisted across app restarts using Expo SQLite key-value storage.
- Import PDFs into app-private document storage; edited files are saved as new copies.
- Merge, split by page range, rotate selected or all pages, reorder pages, delete pages, insert blank pages.
- Add text overlays, cover-and-replace visual overlays, whiteout rectangles, highlight rectangles and image overlays.
- Typed signature overlay, watermarks, page numbers, and filling supported AcroForm fields.
- Convert selected images into a PDF.
- Explicit save/export via Android Storage Access Framework and user-initiated sharing.
- Dark UI and SG PDF Editor icon.

## Recommended engine decision
The next-generation editing engine is **Nutrient React Native SDK**, behind an explicit native-engine adapter. Its official React Native documentation confirms Android support, in-place PDF text editing, a document editor for page operations, and a native build requirement. Content Editor and Document Editor require separately licensed components. The app must not advertise these as active until a valid licence and native integration are supplied.

Official references:
- React Native integration: https://www.nutrient.io/guides/react-native/getting-started/
- Text and document editing: https://www.nutrient.io/guides/react-native/editor/
- Licensing: https://www.nutrient.io/guides/android/faq/licensing/
- Pricing: https://www.nutrient.io/sdk/pricing/

## Important constraints
- No Nutrient SDK dependency or native configuration has been activated in this source-only preparation. The SDK requires a native Android setup and a licence; blindly adding an unconfigured dependency could break the existing app.
- Nutrient's documented React Native Content Editor provides direct text editing. Do not assume arbitrary image-object editing, Malayalam OCR, or every advanced desktop feature without confirming the exact licensed component and Android support with Nutrient.
- Existing pdf-lib tools remain fallback utilities for overlays and page manipulation. They do not rewrite arbitrary existing text objects.
- Whiteout and cover-and-replace are visual overlays, not secure redaction.
- OCR, Malayalam OCR, secure redaction, image-object editing, DOCX/XLSX/PPTX conversion, compression controls, password workflows, metadata editor, and compare remain unavailable unless separately implemented and verified.
- Complex, scanned, encrypted, damaged, flattened, or unusual PDFs need explicit handling and tests.
- Do not claim Sejda/Acrobat/WPS parity until each feature is implemented, licensed where necessary, and tested on real Android devices.

## Build policy
- This branch is source-only. No EAS build, APK/AAB build, deployment, or workflow dispatch is authorized by this change.
- The user will explicitly approve a build in a later step.
- The existing build workflow is restricted to pushes on main; this work is being kept on pdf-engine-foundation.
