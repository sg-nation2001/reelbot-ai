# SG PDF Editor — implementation status

Updated: 2026-12-14

## Direct existing-text editing

The custom Android engine is implemented in `modules/pdf-text-engine` using PDFBox-Android.

It no longer relies on matching an extracted paragraph to a single raw PDF string. During page processing it records each decoded glyph and links it to:
- The original page or Form XObject content stream.
- The source text-show operator and the exact string or `TJ` array element.
- The encoded byte range for that glyph.
- The original PDF font resource, text size, horizontal scaling, character/word spacing, rendering mode and text colour.
- The glyph's page-space position and advance.

Text extraction and editing use the same glyph trace, so tap geometry and source-byte mapping share one coordinate system. Rewriting changes the original encoded text operands and retains the source font resource; it does not cover the text with a white rectangle or draw the replacement in a generic font.

The current engine can handle a selected, horizontal, single-style line fragmented across multiple `Tj` / `TJ` operations. It also traces separately positioned runs in one visual line, and can process text in a Form XObject when editing it cannot affect another reuse. A temporary output is saved, reopened, and checked for page count and the expected replacement text at the original page area before being finalized.

## Deliberate safety limits

The editor rejects cases it cannot yet prove safe, including:
- A selection spanning multiple lines or mixed fonts, sizes, or colours.
- Rotated or vertical text, right-to-left text, and mirrored/changing transforms.
- Glyphs without usable Unicode mappings, or replacement characters the original font cannot encode.
- A text line spanning multiple different content streams.
- Reused Form XObject content where editing one appearance could change another.
- Replacements that would require extreme spacing changes to fit the original line.

Scanned/image-only text and vector-outlined lettering are not editable text. The app currently presents an on-page input overlay while editing; it is not yet a full paragraph-reflow editor. Text remains on the same line and is fitted to the original line advance when it can be done safely. Complex wrapping, arbitrary layout reconstruction and mixed-style paragraphs are not supported.

## Native regression tests

Tests in `modules/pdf-text-engine/android/src/test` cover:
1. Replacing a visible line split across independent text-show operators.
2. Saving and reopening the edited PDF, then checking its text and page count.
3. Replacing a line split across text matrices while checking that following bold text remains at its original horizontal position.
4. Rejecting a selection whose supplied text does not match the mapped glyphs.

The Android diagnostics workflow is configured to run the native unit tests before the release APK compilation. The current CI result for the latest commit must be checked before treating those tests or the Android release build as passing.

## Other PDF features

Merge and split continue to use pdf-lib. The existing home screen, viewer and three initial release workflows are retained. The app's source file is never overwritten by a text edit; an edited output is created separately. Visual cover/whiteout overlays are not secure redaction.

## Remaining acceptance gates

Do not merge or release this branch until all of the following are true:
1. The latest native unit-test run passes.
2. The Android release Gradle compile passes.
3. The supplied multi-page business PDF is edited on an Android device, saved, closed and reopened successfully.
4. The edited output is visually compared with the source for font appearance, colour, baseline, spacing and preservation of neighbouring table content.
5. Repeated edits, deletion and a replacement that changes line length are checked on-device.

The custom engine is a substantial step beyond the old single-string matcher, but it is not yet a universal Sejda-equivalent editor or production-verified for every PDF structure.
