# SG PDF Editor — implementation status

Updated: 2026-12-14

## Current direct text-editing implementation (source review)

- The active editor in this branch is a custom Android PDFBox engine in `modules/pdf-text-engine`.
- Text selection uses PDFTextStripper character positions to create visual text blocks, then displays a React Native inline TextInput overlay.
- Replacement currently parses only the page content stream and supports a selected string found unambiguously in one `Tj` or one element of a `TJ` operation.
- It does not yet map extracted glyph positions back to the exact PDF content-stream operators. Visual extraction order and content-stream order are different; occurrence indexes must not be treated as equivalent.
- Multi-run lines, repeated text, nested Form XObjects, complex text matrices, and unsupported font encodings may be rejected. This is an intentional safety limit, not full Sejda-style editing.
- Replacement uses the original PDF font when it can encode the replacement. It attempts horizontal compensation for following text, but this has not been validated against all PDF text-state parameters or real-device rendering.
- The current output is reopened and checked for page count and expected text before the output is accepted. This is a basic validity check, not a complete visual comparison.

## Screenshot error diagnosis

The reported “layout that cannot be safely edited as one text run” error occurs when the selected visible line cannot be found as one unambiguous text string in the page's top-level content stream. It is expected with the current implementation for text split across multiple operators or stored in unsupported nested content. Removing the guard would risk editing the wrong text or corrupting the document.

## Work required for Sejda-like behavior

1. Replace the single-string matcher with glyph/run-level mapping that records text, font, text matrix, character spacing, word spacing, horizontal scaling, rendering mode, colour, and bounding boxes while processing page and nested Form XObject streams.
2. Map a tap/selection rectangle to those glyph runs, not to an unrelated extraction-order index.
3. Replace or reconstruct all selected runs while preserving original font resources and text state; safely compensate positioning and handle line wrapping/overflow.
4. Validate by reopening, extracting, and rendering the saved PDF, then comparing unaffected regions and edited text placement.
5. Test the supplied multi-page business PDF on an Android device, including edit, save, close, reopen, and repeated edits.

## Other PDF features

Merge and split continue to use pdf-lib. Existing page operations and visual overlays remain separate from direct existing-text editing. Whiteout/cover overlays are not secure redaction.

## Build and release status

- Source changes are on `pdf-inline-editing-fixes`.
- No Android build or device test has been completed for the latest native-engine changes.
- The existing `.github/workflows/pdf-master-build.yml` workflow performs a local Gradle compile and then invokes EAS cloud build; it is not a pure local-only build workflow.
- Do not describe the current engine as Sejda-equivalent or production-verified until the acceptance tests above pass.
