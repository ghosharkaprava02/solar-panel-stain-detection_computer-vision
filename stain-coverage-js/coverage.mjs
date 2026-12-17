/** Count a binary mask on a rectified, fully visible surface. */
export function measureCoverage(stainMask, glassMask, cleaningThreshold = 10) {
  if (stainMask.length === 0 || stainMask.length !== glassMask.length) {
    throw new Error('Stain and glass masks must have the same nonzero size.');
  }
  if (!Number.isFinite(cleaningThreshold) || cleaningThreshold < 0 || cleaningThreshold > 100) {
    throw new Error('Cleaning threshold must be between 0 and 100 percent.');
  }

  let stainedPixels = 0;
  let glassPixels = 0;
  for (let index = 0; index < stainMask.length; index++) {
    if (![0, 1].includes(stainMask[index]) || ![0, 1].includes(glassMask[index])) {
      throw new Error('Masks must contain only 0 and 1.');
    }
    if (glassMask[index] === 1) {
      glassPixels++;
      stainedPixels += stainMask[index];
    }
  }
  if (glassPixels === 0) throw new Error('No glass pixels were selected.');

  const coveragePct = 100 * stainedPixels / glassPixels;
  return {
    stainedPixels,
    glassPixels,
    coveragePct,
    cleaningThresholdPct: cleaningThreshold,
    cleaningRecommended: coveragePct >= cleaningThreshold,
  };
}

/** Match the original model's ImageNet-normalized RGB, float32 NCHW input. */
export function prepareModelInput(rgb) {
  if (rgb.length === 0 || rgb.length % 3 !== 0) throw new Error('Expected RGB pixels.');
  const means = [0.485, 0.456, 0.406];
  const stds = [0.229, 0.224, 0.225];
  const pixelCount = rgb.length / 3;
  const input = new Float32Array(rgb.length);
  for (let index = 0; index < pixelCount; index++) {
    for (let channel = 0; channel < 3; channel++) {
      input[channel * pixelCount + index] = (rgb[index * 3 + channel] / 255 - means[channel]) / stds[channel];
    }
  }
  return input;
}

export function maskFromLogits(logits, threshold = 0.5) {
  if (!Number.isFinite(threshold) || threshold <= 0 || threshold >= 1) {
    throw new Error('Mask threshold must be greater than 0 and less than 1.');
  }
  const cutoff = Math.log(threshold / (1 - threshold));
  const mask = new Uint8Array(logits.length);
  for (let index = 0; index < logits.length; index++) {
    if (!Number.isFinite(logits[index])) throw new Error('Model produced non-finite logits.');
    mask[index] = Number(logits[index] > cutoff);
  }
  return mask;
}
