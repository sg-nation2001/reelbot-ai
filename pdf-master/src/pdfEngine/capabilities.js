/**
 * Capability contract for the SG PDF Editor document engine.
 *
 * Keep capabilities false until the relevant native SDK component is licensed,
 * integrated, and verified on Android. This prevents the UI from promising
 * features that are not actually available in the installed app.
 */
export const PDF_ENGINE = Object.freeze({
  activeEngine: 'pdf-lib-fallback',
  nativeEngine: 'nutrient-react-native',
  nativeEngineConfigured: true,
  licenseRequired: true,
  licenseVerified: false,
  contentEditorEntitlementRequired: true,
  capabilities: Object.freeze({
    renderPdf: true,
    pageOperations: true,
    annotationsAndOverlays: true,
    fillAcroForms: true,
    editExistingText: false,
    editExistingImages: false,
    secureRedaction: false,
    ocr: false,
    malayalamOcr: false,
    fullTextSearch: false,
    docxExport: false,
    xlsxExport: false,
    pptxExport: false,
    advancedCompression: false,
    passwordProtect: false,
    unlockWithPassword: false,
    metadataEditing: false,
    compareDocuments: false,
    undoRedoForContentEdits: false,
  }),
});

export function isCapabilityAvailable(name) {
  return PDF_ENGINE.capabilities[name] === true;
}

export function requireCapability(name) {
  if (!isCapabilityAvailable(name)) {
    throw new Error(
      'This feature is not enabled yet. The native PDF engine and its required licence must be integrated and verified first.'
    );
  }
}
