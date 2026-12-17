import { parseArgs } from 'node:util';
import { readFile, mkdir, writeFile, rename, rm } from 'node:fs/promises';
import { resolve, join } from 'node:path';
import { randomUUID, createHash } from 'node:crypto';
import { measureCoverage, prepareModelInput, maskFromLogits } from './coverage.mjs';
import { rectifyRgb } from './rectify.mjs';

const help = `JavaScript solar stain coverage

node cli.mjs --image image.jpg --corners corners.json --model model.onnx --out results

corners.json must contain four points [[x,y],[x,y],[x,y],[x,y]] in
top-left, top-right, bottom-right, bottom-left order, inside the metal frame.
Coordinates refer to the image after applying its EXIF orientation.
Use only a fully visible, unobstructed, flat glass surface.

--cleaning-threshold 10   Operator-selected percentage (default 10)
--mask-threshold 0.5      Segmentation probability cutoff (default 0.5)
--out results             Parent folder for a unique completed inspection
--help                    Display usage
`;

async function main() {
  const { values } = parseArgs({ options: {
    image: { type: 'string' }, corners: { type: 'string' }, model: { type: 'string' },
    out: { type: 'string', default: 'results' },
    'cleaning-threshold': { type: 'string', default: '10' },
    'mask-threshold': { type: 'string', default: '0.5' },
    help: { type: 'boolean' },
  } });
  if (values.help) { console.log(help); return; }
  for (const name of ['image', 'corners', 'model']) {
    if (!values[name]) throw new Error(`Missing --${name}. Run with --help for usage.`);
  }
  const cleaningThreshold = Number(values['cleaning-threshold']);
  const maskThreshold = Number(values['mask-threshold']);
  // Validate thresholds before loading the model or creating files.
  measureCoverage([0], [1], cleaningThreshold);
  maskFromLogits([0], maskThreshold);
  const corners = JSON.parse(await readFile(resolve(values.corners), 'utf8'));
  const modelBytes = await readFile(resolve(values.model));
  const modelSha256 = createHash('sha256').update(modelBytes).digest('hex');

  const { default: sharp } = await import('sharp');
  const ort = await import('onnxruntime-node');
  const { data, info } = await sharp(resolve(values.image))
    .rotate().flatten({ background: '#ffffff' }).toColourspace('srgb').removeAlpha()
    .raw().toBuffer({ resolveWithObject: true });
  if (info.channels !== 3) throw new Error('Expected three RGB channels.');
  const size = 512;
  const rectified = rectifyRgb(data, info.width, info.height, corners, size);
  const input = new ort.Tensor('float32', prepareModelInput(rectified), [1, 3, size, size]);
  const session = await ort.InferenceSession.create(modelBytes, { executionProviders: ['cpu'] });
  let logits;
  try {
    if (session.inputNames.length !== 1 || session.inputNames[0] !== 'input_image' || !session.outputNames.includes('stain_logits')) {
      throw new Error('Expected the project segmenter with input_image and stain_logits tensors.');
    }
    const output = (await session.run({ input_image: input })).stain_logits;
    if (output.type !== 'float32' || output.dims.join(',') !== '1,1,512,512') {
      throw new Error(`Unexpected segmentation output ${output.type} [${output.dims}].`);
    }
    logits = Float32Array.from(output.data);
  } finally {
    await session.release();
  }
  const mask = maskFromLogits(logits, maskThreshold);
  const measurement = measureCoverage(mask, new Uint8Array(size * size).fill(1), cleaningThreshold);
  const maskPng = Uint8Array.from(mask, value => value * 255);
  const overlay = Uint8Array.from(rectified);
  for (let index = 0; index < mask.length; index++) {
    if (mask[index]) {
      overlay[3 * index] = Math.round(0.55 * rectified[3 * index] + 0.45 * 235);
      overlay[3 * index + 1] = Math.round(0.55 * rectified[3 * index + 1] + 0.45 * 20);
      overlay[3 * index + 2] = Math.round(0.55 * rectified[3 * index + 2]);
    }
  }

  const parent = resolve(values.out);
  await mkdir(parent, { recursive: true });
  const id = randomUUID();
  const staging = join(parent, `.pending-${id}`);
  const destination = join(parent, `inspection-${id}`);
  await mkdir(staging);
  try {
    await sharp(Buffer.from(rectified), { raw: { width: size, height: size, channels: 3 } }).png().toFile(join(staging, 'rectified.png'));
    await sharp(Buffer.from(maskPng), { raw: { width: size, height: size, channels: 1 } }).png().toFile(join(staging, 'mask.png'));
    await sharp(Buffer.from(overlay), { raw: { width: size, height: size, channels: 3 } }).png().toFile(join(staging, 'overlay.png'));
    const report = {
      schemaVersion: 1,
      measuredAt: new Date().toISOString(),
      image: resolve(values.image),
      model: resolve(values.model),
      modelSha256,
      method: 'manual-glass-corners / homography / ONNX binary segmentation / pixel count',
      sourceWidth: info.width, sourceHeight: info.height, corners,
      rectifiedWidth: size, rectifiedHeight: size,
      maskThreshold, testTimeAugmentation: false,
      ...measurement,
      validationStatus: 'Prototype using existing synthetic-trained model; real-image accuracy unvalidated.',
      surfaceAssumption: 'Fully visible, unobstructed planar glass selected by operator.',
    };
    await writeFile(join(staging, 'measurement.json'), JSON.stringify(report, null, 2) + '\n');
    await rename(staging, destination);
  } catch (error) {
    await rm(staging, { recursive: true, force: true });
    throw error;
  }
  console.log(`${measurement.coveragePct.toFixed(2)}% visible stain coverage (${measurement.stainedPixels}/${measurement.glassPixels} pixels).`);
  console.log(`Cleaning ${measurement.cleaningRecommended ? 'recommended' : 'below threshold'} at the configured ${cleaningThreshold}% threshold.`);
  console.log(`Saved ${destination}`);
}

main().catch(error => { console.error(error.message); process.exitCode = 1; });
