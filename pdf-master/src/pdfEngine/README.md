# Native PDF engine adapter

The app currently uses pdf-lib for local page operations and visual overlays. That library is not a true arbitrary PDF text-object editor.

Nutrient React Native SDK is the recommended native engine candidate because its official React Native Android documentation describes a Content Editor for in-place text editing and a Document Editor for page-level editing.

Do not import the SDK from JavaScript until:
1. The owner has reviewed and accepted the vendor's annual licence quote and component scope.
2. The vendor has provided the required Maven repository access and licence configuration.
3. Android native integration is added using the vendor's current Expo/prebuild-compatible instructions.
4. The SDK viewer replaces the legacy viewer in a controlled Android-only integration.
5. Content Editor and Document Editor are enabled only when the matching licence components are present.
6. A real Android build is explicitly approved by the user and then tested.

The current capability registry deliberately reports licensed/native features as unavailable. This is a safety gate, not a claim that Nutrient has already been installed.
