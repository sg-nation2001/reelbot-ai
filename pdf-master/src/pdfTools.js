import * as FileSystem from 'expo-file-system/legacy';
import { decode, encode } from 'base64-arraybuffer';
import { PDFDocument, degrees } from 'pdf-lib';

const outputDir = `${FileSystem.documentDirectory}PDFMaster/`;

async function ensureOutputDir() {
  const info = await FileSystem.getInfoAsync(outputDir);
  if (!info.exists) await FileSystem.makeDirectoryAsync(outputDir, { intermediates: true });
}

function safeName(name) {
  return (name || 'document').replace(/\.pdf$/i, '').replace(/[^a-z0-9-_]+/gi, '_').slice(0, 48) || 'document';
}

async function readPdf(uri) {
  const base64 = await FileSystem.readAsStringAsync(uri, { encoding: FileSystem.EncodingType.Base64 });
  return PDFDocument.load(decode(base64), { ignoreEncryption: false });
}

async function savePdf(pdfDoc, name) {
  await ensureOutputDir();
  const bytes = await pdfDoc.save();
  const uri = `${outputDir}${safeName(name)}_${Date.now()}.pdf`;
  await FileSystem.writeAsStringAsync(uri, encode(bytes), { encoding: FileSystem.EncodingType.Base64 });
  return uri;
}

export async function imagesToPdf(imageUris, name = 'Images_to_PDF') {
  if (!imageUris?.length) throw new Error('Choose at least one image.');
  const pdf = await PDFDocument.create();
  for (const uri of imageUris) {
    const base64 = await FileSystem.readAsStringAsync(uri, { encoding: FileSystem.EncodingType.Base64 });
    const bytes = decode(base64);
    let image;
    try { image = await pdf.embedJpg(bytes); }
    catch { image = await pdf.embedPng(bytes); }
    const page = pdf.addPage([image.width, image.height]);
    page.drawImage(image, { x: 0, y: 0, width: image.width, height: image.height });
  }
  return savePdf(pdf, name);
}

export async function mergePdfs(uris, name = 'Merged_PDF') {
  if (!uris || uris.length < 2) throw new Error('Choose at least two PDF files to merge.');
  const output = await PDFDocument.create();
  for (const uri of uris) {
    const source = await readPdf(uri);
    const pages = await output.copyPages(source, source.getPageIndices());
    pages.forEach(page => output.addPage(page));
  }
  return savePdf(output, name);
}

export async function splitPdf(uri, pageRanges) {
  const source = await readPdf(uri);
  const total = source.getPageCount();
  const results = [];
  for (const range of pageRanges) {
    const start = Math.max(1, range.start);
    const end = Math.min(total, range.end);
    if (start > end) continue;
    const output = await PDFDocument.create();
    const indices = Array.from({ length: end - start + 1 }, (_, i) => start - 1 + i);
    const pages = await output.copyPages(source, indices);
    pages.forEach(page => output.addPage(page));
    results.push(await savePdf(output, `Pages_${start}-${end}`));
  }
  if (!results.length) throw new Error("Enter a valid page range from 1 to ${total}.");
  return results;
}

export async function rotatePdf(uri, angle = 90) {
  const pdf = await readPdf(uri);
  pdf.getPages().forEach(page => page.setRotation(degrees((page.getRotation().angle + angle) % 360)));
  return savePdf(pdf, 'Rotated_PDF');
}

export async function getPdfPageCount(uri) {
  const pdf = await readPdf(uri);
  return pdf.getPageCount();
}

export async function compressPdfCloudPlaceholder() {
  throw new Error('Cloud compression is not connected yet. Local PDF tools are available; cloud processing will be added after a secure backend is configured.');
}
