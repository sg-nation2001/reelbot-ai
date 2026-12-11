import sharp from 'sharp';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const svgPath = fileURLToPath(new URL('../assets/sg-pdf-editor-icon.svg', import.meta.url));
const outputPath = fileURLToPath(new URL('../assets/sg-pdf-editor-icon.png', import.meta.url));
const svg = await readFile(svgPath);
await sharp(svg).resize(1024, 1024, { fit: 'contain' }).png({ compressionLevel: 9 }).toFile(outputPath);
console.log('Generated SG PDF Editor icon:', outputPath);
