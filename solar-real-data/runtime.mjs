import { createRequire } from 'node:module';

// Reuse the installed, pinned image/model runtime of the existing local prototype.
const prototypeRequire = createRequire(new URL('../stain-coverage-js/package.json', import.meta.url));
const modelRequire = createRequire(prototypeRequire.resolve('onnxruntime-node'));
export const sharp = prototypeRequire('sharp');
export const ort = prototypeRequire('onnxruntime-node');
export const AdmZip = modelRequire('adm-zip');
