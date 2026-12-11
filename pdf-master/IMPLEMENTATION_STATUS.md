# SG PDF Editor implementation status

Last updated: 2026-12-11

## Working in source

| Feature | Status | Processing |
|---|---|---|
| Images to PDF | Implemented in source; device testing pending | Local |
| Merge PDF | Implemented in source; device testing pending | Local |
| Split by page range | Implemented in source; device testing pending | Local |
| Rotate all pages by 90 degrees | Implemented in source; device testing pending | Local |
| Share processed PDF | Implemented in source; device testing pending | Android share sheet |
| Recent files | Session-only list | Local app state |

## Not implemented

PDF compression, page reorder, PDF-to-image export, text editing, watermark, signature, camera scanner, OCR, password protection, authorized password-based opening, cloud worker/API, Supabase account features, AdMob, and Google Play Billing.

## Build / release

No APK or Play Store AAB has been built or device-tested from this repository yet. The next validation gate is dependency installation, Expo startup, and testing the listed operations on a physical Android phone.
