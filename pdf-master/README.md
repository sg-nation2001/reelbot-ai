# PDF Master — Android app

PDF Master is a standalone Expo / React Native Android app inside the REELBOT AI repository. It is deliberately kept in its own folder so it can be developed and built without changing the REELBOT web app or its existing mobile-control companion.

## Implemented locally

- Select images and create a PDF.
- Merge two or more PDF files.
- Extract a selected continuous page range into a new PDF.
- Rotate every page in a PDF by 90 degrees.
- Share processed PDFs with Android's share sheet.
- Home and recent-files screens with a light interface.

The available operations process files locally on the device. Recent-file entries currently last only for the active app session.

## Not connected yet

Compression, page reordering, text editing, watermarking, signatures, scanning, OCR, password protection/unlocking, cloud processing, AdMob, and Google Play Billing are not implemented. They must not be marketed as working until implemented and tested. The app has no user account, analytics SDK, advertising SDK, or cloud file upload in this starter.

## Run from the existing repository

1. Open the existing `reelbot-ai` repository on your computer.
2. Open a terminal in the `pdf-master` folder.
3. Run `npm install`.
4. Run `npx expo start` and scan the QR code with Expo Go for a development preview.

For a standalone APK preview, log in to EAS and run `npm run build:preview`. For a Play Store AAB, run `npm run build:production` after setting up the EAS project and signing credentials.

## Android application ID

The initial application ID is `com.sgnation.pdfmaster`. Treat it as the permanent Play Store identity once the first release is published.

## Hybrid-processing plan

- Keep supported basic operations on-device so users can work offline and their documents are not uploaded unnecessarily.
- Add cloud processing only for operations that genuinely need it, through a separate authenticated API with file-size limits, automatic deletion, transport encryption, and quota controls.
- Never store document contents in analytics or application logs.

## Release checklist

- Install dependencies and launch on a real Android device.
- Test image conversion, merge, split, rotate, and sharing using varied PDFs and images.
- Test cancellation, malformed files, encrypted files, large files, and low-storage conditions.
- Add a privacy policy and complete Play Console Data safety declarations.
- Integrate AdMob with test ad units first, then configure production units after policy review.
- Integrate Play Billing and verify purchases / entitlements before enabling Pro access.
- Complete the closed-testing and production-access requirements that apply to the Play Console developer account.
