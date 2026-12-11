import * as FileSystem from 'expo-file-system/legacy';
import { decode, encode } from 'base64-arraybuffer';
import { PDFDocument, StandardFonts, degrees, rgb } from 'pdf-lib';
import PdfTextEngine from '../modules/pdf-text-engine/src';

const OUTPUT_DIR = FileSystem.documentDirectory + 'SGPDF/';
const clamp = (v, min, max) => Math.min(max, Math.max(min, Number.isFinite(v) ? v : min));
const safeName = (name) => (name || 'document').replace(/\.pdf$/i, '').replace(/[^a-z0-9_-]+/gi, '_').slice(0, 48) || 'document';

async function ensureOutputDir() {
  const info = await FileSystem.getInfoAsync(OUTPUT_DIR);
  if (!info.exists) await FileSystem.makeDirectoryAsync(OUTPUT_DIR, { intermediates: true });
}
async function readBytes(uri) {
  const base64 = await FileSystem.readAsStringAsync(uri, { encoding: FileSystem.EncodingType.Base64 });
  return decode(base64);
}
export async function loadPdf(uri) {
  try {
    return await PDFDocument.load(await readBytes(uri), { ignoreEncryption: false, updateMetadata: false });
  } catch (error) {
    if (/encrypt|password/i.test(String(error?.message || error))) {
      throw new Error('This PDF is password-protected or encrypted. Password-based opening is not supported in this build.');
    }
    throw error;
  }
}
async function savePdf(pdf, name = 'Edited_PDF') {
  await ensureOutputDir();
  const bytes = await pdf.save({ useObjectStreams: true });
  const uri = OUTPUT_DIR + safeName(name) + '_' + Date.now() + '.pdf';
  await FileSystem.writeAsStringAsync(uri, encode(bytes), { encoding: FileSystem.EncodingType.Base64 });
  return uri;
}
function pct(value, total, fallback) {
  return clamp(Number(value ?? fallback), 0, 100) * total / 100;
}
export async function getPdfPageCount(uri) {
  return (await loadPdf(uri)).getPageCount();
}
export async function imagesToPdf(imageUris, name = 'Images_to_PDF') {
  if (!imageUris?.length) throw new Error('Choose at least one image.');
  const pdf = await PDFDocument.create();
  for (const uri of imageUris) {
    const bytes = await readBytes(uri);
    let image;
    try { image = await pdf.embedJpg(bytes); } catch { image = await pdf.embedPng(bytes); }
    const page = pdf.addPage([image.width, image.height]);
    page.drawImage(image, { x: 0, y: 0, width: image.width, height: image.height });
  }
  return savePdf(pdf, name);
}
export async function mergePdfs(uris, name = 'Merged_PDF') {
  if (!uris || uris.length < 2) throw new Error('Choose at least two PDF files to merge.');
  const output = await PDFDocument.create();
  for (const uri of uris) {
    const source = await loadPdf(uri);
    const pages = await output.copyPages(source, source.getPageIndices());
    pages.forEach(page => output.addPage(page));
  }
  return savePdf(output, name);
}
export async function splitPdf(uri, ranges) {
  const source = await loadPdf(uri);
  const total = source.getPageCount();
  const results = [];
  for (const range of ranges || []) {
    const start = Math.max(1, Math.floor(range.start));
    const end = Math.min(total, Math.floor(range.end));
    if (start > end || start > total) continue;
    const output = await PDFDocument.create();
    const indices = Array.from({ length: end - start + 1 }, (_, i) => start - 1 + i);
    const pages = await output.copyPages(source, indices);
    pages.forEach(page => output.addPage(page));
    results.push(await savePdf(output, 'Pages_' + start + '-' + end));
  }
  if (!results.length) throw new Error('Enter a valid page range from 1 to ' + total + '.');
  return results;
}
export async function rotatePdf(uri, angle = 90, pageIndices) {
  const pdf = await loadPdf(uri);
  const pages = pdf.getPages();
  const chosen = Array.isArray(pageIndices) && pageIndices.length ? pageIndices.map(i => pages[i]).filter(Boolean) : pages;
  if (!chosen.length) throw new Error('No valid page was selected.');
  const normalized = ((Number(angle) % 360) + 360) % 360;
  if (![90, 180, 270].includes(normalized)) throw new Error('Use 90, 180 or 270 degrees.');
  chosen.forEach(page => page.setRotation(degrees((page.getRotation().angle + normalized) % 360)));
  return savePdf(pdf, 'Rotated_PDF');
}
export async function deletePage(uri, index) {
  const pdf = await loadPdf(uri);
  if (pdf.getPageCount() <= 1) throw new Error('A PDF must contain at least one page.');
  if (index < 0 || index >= pdf.getPageCount()) throw new Error('Page number is outside this document.');
  pdf.removePage(index);
  return savePdf(pdf, 'Page_Removed');
}
export async function reorderPages(uri, order) {
  const source = await loadPdf(uri);
  const count = source.getPageCount();
  if (!Array.isArray(order) || order.length !== count) throw new Error('Enter exactly ' + count + ' page numbers, separated by commas.');
  const indexes = order.map(n => Number(n) - 1);
  if (indexes.some(n => !Number.isInteger(n) || n < 0 || n >= count) || new Set(indexes).size !== count) {
    throw new Error('Use every page number from 1 to ' + count + ' exactly once.');
  }
  const output = await PDFDocument.create();
  const pages = await output.copyPages(source, indexes);
  pages.forEach(page => output.addPage(page));
  return savePdf(output, 'Reordered_PDF');
}
export async function insertBlankPage(uri, afterIndex = 0) {
  const pdf = await loadPdf(uri);
  const pages = pdf.getPages();
  const reference = pages[clamp(afterIndex, 0, pages.length - 1)] || pages[0];
  const { width, height } = reference.getSize();
  pdf.insertPage(clamp(afterIndex + 1, 0, pages.length), [width, height]);
  return savePdf(pdf, 'Blank_Page_Inserted');
}
async function getPlacement(pdf, options) {
  const index = Number(options.page || 0);
  const pages = pdf.getPages();
  if (!pages[index]) throw new Error('Selected page does not exist.');
  const page = pages[index];
  const size = page.getSize();
  const x = pct(options.x, size.width, 10);
  const top = pct(options.y, size.height, 20);
  const width = pct(options.width, size.width, 45);
  const height = pct(options.height, size.height, 10);
  return { page, pageWidth: size.width, pageHeight: size.height, x, y: size.height - top - height, width, height, top };
}
function replaceLiteralAll(source, search, replacement) {
  const needle = String(search || '').toLowerCase();
  if (!needle) return source;
  let remaining = String(source || '');
  let output = '';
  while (remaining.length) {
    const index = remaining.toLowerCase().indexOf(needle);
    if (index < 0) return output + remaining;
    output += remaining.slice(0, index) + replacement;
    remaining = remaining.slice(index + needle.length);
  }
  return output;
}

function colorFromHex(value) {
  const raw = String(value || '#202633').replace('#', '').trim();
  const full = raw.length === 3 ? raw.split('').map(ch => ch + ch).join('') : raw;
  const number = /^[0-9a-f]{6}$/i.test(full) ? parseInt(full, 16) : 0x202633;
  return rgb(((number >> 16) & 255) / 255, ((number >> 8) & 255) / 255, (number & 255) / 255);
}
function chooseStandardFont(options = {}) {
  const family = String(options.fontFamily || 'Helvetica');
  const bold = !!options.bold;
  const italic = !!options.italic;
  if (family === 'TimesRoman') {
    if (bold && italic) return StandardFonts.TimesRomanBoldItalic;
    if (bold) return StandardFonts.TimesRomanBold;
    if (italic) return StandardFonts.TimesRomanItalic;
    return StandardFonts.TimesRoman;
  }
  if (family === 'Courier') {
    if (bold && italic) return StandardFonts.CourierBoldOblique;
    if (bold) return StandardFonts.CourierBold;
    if (italic) return StandardFonts.CourierOblique;
    return StandardFonts.Courier;
  }
  if (bold && italic) return StandardFonts.HelveticaBoldOblique;
  if (bold) return StandardFonts.HelveticaBold;
  if (italic) return StandardFonts.HelveticaOblique;
  return StandardFonts.Helvetica;
}

export async function extractPdfTextPage(uri, pageNumber) {
  return PdfTextEngine.extractPageText(uri, Math.max(1, Number(pageNumber) || 1));
}
export async function findPdfText(uri, query) {
  return PdfTextEngine.findText(uri, String(query || ''));
}

export async function replacePdfTextBlock(uri, block, options = {}) {
  const pdf = await loadPdf(uri);
  const pageIndex = Math.max(0, Number(block.pageNumber || options.pageNumber || 1) - 1);
  const page = pdf.getPages()[pageIndex];
  if (!page) throw new Error('The selected text is not on a valid page.');
  const { width: pageWidth, height: pageHeight } = page.getSize();
  const x = clamp(Number(options.x ?? (block.x / pageWidth * 100)), 0, 100);
  const y = clamp(Number(options.y ?? (block.y / pageHeight * 100)), 0, 100);
  const width = clamp(Number(options.width ?? (block.width / pageWidth * 100)), 1, 100 - x);
  const height = clamp(Number(options.height ?? (block.height / pageHeight * 100)), 1, 100 - y);
  const pad = Math.max(1.2, Math.min(4, Number(options.padding) || 1.8));
  const xPt = x * pageWidth / 100;
  const topPt = y * pageHeight / 100;
  const wPt = width * pageWidth / 100;
  const hPt = height * pageHeight / 100;
  // Always cover the original location first. The replacement can then be moved or resized.
  const oldX = clamp(Number(block.x) || 0, 0, pageWidth);
  const oldTop = clamp(Number(block.y) || 0, 0, pageHeight);
  const oldWidth = clamp(Number(block.width) || 3, 3, pageWidth - oldX);
  const oldHeight = clamp(Math.max(Number(block.height) || 0, Number(block.fontSize) || 12), 3, pageHeight - oldTop);
  page.drawRectangle({
    x: Math.max(0, oldX - pad),
    y: pageHeight - oldTop - oldHeight - pad,
    width: Math.min(pageWidth - Math.max(0, oldX - pad), oldWidth + pad * 2),
    height: oldHeight + pad * 2,
    color: rgb(1, 1, 1), opacity: 1, borderWidth: 0
  });
  const text = String(options.text ?? '');
  if (text.trim()) {
    const requestedSize = clamp(Number(options.fontSize) || Number(block.fontSize) || 12, 5, 96);
    const font = await pdf.embedFont(chooseStandardFont({
      fontFamily: options.fontFamily || block.fontFamily || 'Helvetica',
      bold: options.bold ?? block.bold,
      italic: options.italic ?? block.italic
    }));
    const availableWidth = Math.max(8, wPt - pad * 2);
    // Keep the detected size when possible; shrink only as much as needed to fit the original line width.
    const measuredWidth = font.widthOfTextAtSize(text, requestedSize);
    const size = measuredWidth > availableWidth
      ? Math.max(5, requestedSize * availableWidth / measuredWidth)
      : requestedSize;
    const fittedHeight = Math.max(size, Math.min(hPt, size * 1.35));
    page.drawText(text, {
      x: xPt + pad,
      y: pageHeight - topPt - Math.max(size, fittedHeight) - pad,
      size, font, color: colorFromHex(options.color),
      maxWidth: availableWidth,
      lineHeight: size * 1.12
    });
  }
  return savePdf(pdf, 'Text_Edited');
}

export async function replaceAllPdfText(uri, search, replacement, options = {}) {
  const term = String(search || '').trim();
  if (!term) throw new Error('Enter the text to find.');
  const matches = await findPdfText(uri, term);
  if (!matches.length) throw new Error('No matching text was found in this PDF.');
  const pdf = await loadPdf(uri);
  let changed = 0;
  for (const block of matches) {
    const page = pdf.getPages()[Number(block.pageNumber) - 1];
    if (!page) continue;
    const pageSize = page.getSize();
    const x = Number(block.x), top = Number(block.y);
    const width = Number(block.width), height = Number(block.height);
    const pad = 1.8;
    page.drawRectangle({
      x: Math.max(0, x - pad),
      y: pageSize.height - top - height - pad,
      width: Math.min(pageSize.width - Math.max(0, x - pad), width + pad * 2),
      height: height + pad * 2,
      color: rgb(1, 1, 1), opacity: 1, borderWidth: 0
    });
    const text = replaceLiteralAll(String(block.text || ''), term, String(replacement ?? ''));
    if (text.trim()) {
      const size = clamp(Number(options.fontSize) || Number(block.fontSize) || 12, 5, 96);
      const font = await pdf.embedFont(chooseStandardFont({
        fontFamily: options.fontFamily || 'Helvetica',
        bold: options.bold ?? block.bold, italic: options.italic ?? block.italic
      }));
      page.drawText(text, {
        x: x + pad, y: pageSize.height - top - size - pad,
        size, font, color: colorFromHex(options.color),
        maxWidth: Math.max(8, width - pad * 2), lineHeight: size * 1.18
      });
    }
    changed += 1;
  }
  if (!changed) throw new Error('No matching text was found in this PDF.');
  return savePdf(pdf, 'Find_Replace_Edited');
}

export async function drawTextOverlay(uri, options) {
  const pdf = await loadPdf(uri);
  const p = await getPlacement(pdf, options);
  const text = String(options.text || '').trim();
  if (!text) throw new Error('Enter text to add.');
  const font = await pdf.embedFont(options.signature ? StandardFonts.TimesRomanItalic : chooseStandardFont(options));
  const size = clamp(Number(options.fontSize) || 18, 6, 96);
  p.page.drawText(text, {
    x: p.x, y: p.pageHeight - pct(options.y, p.pageHeight, 20) - size,
    size, font, color: colorFromHex(options.color),
    maxWidth: Math.max(20, p.pageWidth - p.x - 12), lineHeight: size * 1.25
  });
  return savePdf(pdf, options.signature ? 'Signed_PDF' : 'Text_Added');
}
export async function whiteout(uri, options) {
  const pdf = await loadPdf(uri);
  const p = await getPlacement(pdf, options);
  p.page.drawRectangle({ x: p.x, y: p.y, width: Math.max(3, p.width), height: Math.max(3, p.height), color: rgb(1, 1, 1), opacity: 1, borderWidth: 0 });
  return savePdf(pdf, 'Whiteout_PDF');
}
export async function coverAndReplace(uri, options) {
  const pdf = await loadPdf(uri);
  const p = await getPlacement(pdf, options);
  p.page.drawRectangle({ x: p.x, y: p.y, width: Math.max(24, p.width), height: Math.max(12, p.height), color: rgb(1, 1, 1), opacity: 1, borderWidth: 0 });
  const text = String(options.text || '').trim();
  if (!text) throw new Error('Enter replacement text.');
  const font = await pdf.embedFont(StandardFonts.Helvetica);
  const size = clamp(Number(options.fontSize) || 16, 6, 72);
  p.page.drawText(text, { x: p.x + 2, y: p.y + Math.max(2, p.height - size - 3), size, font, color: rgb(0.08, 0.10, 0.14), maxWidth: Math.max(20, p.width - 4), lineHeight: size * 1.2 });
  return savePdf(pdf, 'Covered_And_Replaced');
}
export async function drawHighlight(uri, options) {
  const pdf = await loadPdf(uri);
  const p = await getPlacement(pdf, options);
  p.page.drawRectangle({ x: p.x, y: p.y, width: Math.max(3, p.width), height: Math.max(3, p.height), color: rgb(1, 0.82, 0.12), opacity: 0.36, borderWidth: 0 });
  return savePdf(pdf, 'Highlighted_PDF');
}
export async function addImageOverlay(uri, imageUri, pageIndex = 0) {
  const pdf = await loadPdf(uri);
  const page = pdf.getPages()[pageIndex];
  if (!page) throw new Error('Selected page does not exist.');
  const bytes = await readBytes(imageUri);
  let image;
  try { image = await pdf.embedJpg(bytes); } catch { image = await pdf.embedPng(bytes); }
  const size = page.getSize();
  const ratio = Math.min((size.width * 0.42) / image.width, (size.height * 0.24) / image.height, 1);
  const width = image.width * ratio;
  const height = image.height * ratio;
  page.drawImage(image, { x: (size.width - width) / 2, y: (size.height - height) / 2, width, height });
  return savePdf(pdf, 'Image_Added');
}
export async function addWatermark(uri, text = 'CONFIDENTIAL') {
  const pdf = await loadPdf(uri);
  const font = await pdf.embedFont(StandardFonts.HelveticaBold);
  for (const page of pdf.getPages()) {
    const size = page.getSize();
    const fontSize = Math.min(54, size.width / Math.max(5, text.length * 0.62));
    const textWidth = font.widthOfTextAtSize(text, fontSize);
    page.drawText(text, { x: (size.width - textWidth) / 2, y: size.height / 2, size: fontSize, font, color: rgb(0.55, 0.08, 0.12), opacity: 0.18, rotate: degrees(32) });
  }
  return savePdf(pdf, 'Watermarked_PDF');
}
export async function addPageNumbers(uri, margin = 28) {
  const pdf = await loadPdf(uri);
  const font = await pdf.embedFont(StandardFonts.Helvetica);
  const pages = pdf.getPages();
  pages.forEach((page, index) => {
    const { width } = page.getSize();
    const label = String(index + 1);
    const size = 10;
    const textWidth = font.widthOfTextAtSize(label, size);
    page.drawText(label, { x: (width - textWidth) / 2, y: clamp(margin, 8, 100), size, font, color: rgb(0.28, 0.31, 0.36) });
  });
  return savePdf(pdf, 'Page_Numbered_PDF');
}
export async function listFormFields(uri) {
  const pdf = await loadPdf(uri);
  return pdf.getForm().getFields().map(field => ({ name: field.getName(), type: field.constructor?.name || 'Field' }));
}
export async function fillFormField(uri, fieldName, value) {
  const pdf = await loadPdf(uri);
  const form = pdf.getForm();
  const field = form.getField(String(fieldName || '').trim());
  if (!field) throw new Error('No field with that exact name was found. Check the field list.');
  if (typeof field.setText === 'function') field.setText(String(value));
  else if (typeof field.check === 'function') {
    if (String(value).toLowerCase() === 'true' || String(value) === '1') field.check();
    else field.uncheck();
  } else if (typeof field.select === 'function') field.select(String(value));
  else throw new Error('This field type cannot be filled by the current editor.');
  return savePdf(pdf, 'Form_Filled_PDF');
}
