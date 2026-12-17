import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { sharp, ort } from './runtime.mjs';
import { prepareModelInput, maskFromLogits } from '../stain-coverage-js/coverage.mjs';
const root = fileURLToPath(new URL('.', import.meta.url));
const manifest = JSON.parse(await readFile(join(root, 'data/processed/manifest.json')));
const audit = JSON.parse(await readFile(join(root, 'data/audit/preparation_report.json')));
const modelPath = join(root, '../stain-coverage-js/models/stain_segmenter.onnx');
const modelSha256 = createHash('sha256').update(await readFile(modelPath)).digest('hex');
const session = await ort.InferenceSession.create(modelPath, { executionProviders: ['cpu'], intraOpNumThreads: 4 });
const reports = [];
try {
  for (const id of audit.pilot.ids) {
    const record = manifest.find(row => row.id === id);
    const pixels = await sharp(join(root, record.image)).resize(512, 512).removeAlpha().toColourspace('srgb').raw().toBuffer();
    const result = await session.run({ input_image: new ort.Tensor('float32', prepareModelInput(pixels), [1, 3, 512, 512]) });
    if (!result.stain_logits || result.stain_logits.data.length !== 512 * 512) throw new Error('Unexpected model output.');
    const mask = maskFromLogits(result.stain_logits.data);
    const overlay = Buffer.from(pixels);
    for (let i = 0; i < mask.length; i++) if (mask[i]) {
      overlay[3 * i] = Math.round(0.45 * overlay[3 * i] + 0.55 * 244);
      overlay[3 * i + 1] = Math.round(0.45 * overlay[3 * i + 1] + 0.55 * 93);
      overlay[3 * i + 2] = Math.round(0.45 * overlay[3 * i + 2] + 0.55 * 81);
    }
    const dir = join(root, 'data/diagnostics', id);
    await mkdir(dir, { recursive: true });
    await sharp(Buffer.from(mask.map(v => v * 255)), { raw: { width: 512, height: 512, channels: 1 } }).png().toFile(join(dir, 'mask.png'));
    await sharp(overlay, { raw: { width: 512, height: 512, channels: 3 } }).png().toFile(join(dir, 'overlay.png'));
    const report = { id, sourceSha256: record.sha256, modelSha256, threshold: 0.5,
      predictedSourceFrameFractionPct: 100 * mask.reduce((sum, v) => sum + v, 0) / mask.length,
      purpose: 'Unrectified qualitative diagnostic only. Synthetic-trained model; includes background. Not physical stain coverage, accuracy, or a cleaning decision.',
      evaluatedAt: new Date().toISOString() };
    await writeFile(join(dir, 'report.json'), JSON.stringify(report, null, 2));
    reports.push(report);
    if (reports.length % 5 === 0) console.log(`Completed ${reports.length}/${audit.pilot.ids.length} pilot diagnostics.`);
  }
} finally { await session.release(); }
await writeFile(join(root, 'data/diagnostics/baseline.json'), JSON.stringify(reports, null, 2));
console.log('Saved qualitative pilot predictions. No reviewed ground truth: no accuracy metrics computed.');
