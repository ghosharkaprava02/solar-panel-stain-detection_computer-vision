import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { AdmZip, sharp } from './runtime.mjs';
import { parseBoxes, orientationHashes, minimumHashDistance, laplacianVariance, safeId } from './audit.mjs';

const root = fileURLToPath(new URL('.', import.meta.url));
const archivePath = join(root, 'data/raw/uav_soiling/authors_archive.zip');
const archiveBytes = await readFile(archivePath);
const zip = new AdmZip(archiveBytes);
const entries = zip.getEntries().filter(entry => !entry.isDirectory);
const entryMap = new Map(entries.map(entry => [entry.entryName, entry]));
const sourceGroups = new Map();
const variantRows = [];
await mkdir(join(root, 'data/processed/images'), { recursive: true });
await mkdir(join(root, 'data/audit'), { recursive: true });
await mkdir(join(root, 'data/annotations'), { recursive: true });

for (const entry of entries.filter(item => item.entryName.endsWith('.jpg')).sort((a, b) => a.entryName.localeCompare(b.entryName))) {
  const match = entry.entryName.match(/^Soiling_DS_v2_14\/(train|valid|test)\/images\/(ROI_\d+)_jpg\.rf\.[a-f0-9]+\.jpg$/);
  if (!match) throw new Error(`Unexpected image path in archive: ${entry.entryName}`);
  const [, split, id] = match;
  safeId(id);
  const bytes = entry.getData();
  const labelName = entry.entryName.replace('/images/', '/labels/').replace(/\.jpg$/, '.txt');
  const label = entryMap.get(labelName);
  const parsed = label ? parseBoxes(label.getData().toString('utf8')) : { boxes: [], errors: ['Missing label file'] };
  const metadata = await sharp(bytes).metadata();
  const row = {
    id, originalSplit: split, archiveImage: entry.entryName, archiveLabel: labelName,
    sha256: createHash('sha256').update(bytes).digest('hex'), width: metadata.width, height: metadata.height,
    boxes: parsed.boxes, labelErrors: parsed.errors,
  };
  variantRows.push(row);
  if (!sourceGroups.has(id)) sourceGroups.set(id, []);
  sourceGroups.get(id).push({ row, bytes });
}

const records = [];
for (const [id, variants] of [...sourceGroups].sort((a, b) => Number(a[0].slice(4)) - Number(b[0].slice(4)))) {
  const representative = variants[0];
  const bytes = representative.bytes;
  const gray32 = await sharp(bytes).resize(32, 32, { fit: 'fill' }).greyscale().raw().toBuffer();
  const gray128 = await sharp(bytes).resize(128, 128, { fit: 'fill' }).greyscale().raw().toBuffer();
  const hashVariants = orientationHashes(gray32);
  const sharpness = laplacianVariance(gray128, 128, 128);
  const classCounts = [0, 0];
  for (const box of representative.row.boxes) classCounts[box.classId]++;
  const boxAreaSumPct = 100 * representative.row.boxes.reduce((sum, box) => sum + box.width * box.height, 0);
  const record = {
    ...representative.row, image: `data/processed/images/${id}.jpg`, variantCount: variants.length,
    variants: variants.map(item => ({ archiveImage: item.row.archiveImage, sha256: item.row.sha256 })),
    hashes: hashVariants, sharpness128: sharpness, boxAreaSumPct, classCounts,
    physicalPanelGroup: null,
    representativeSelection: 'First lexicographic export per source filename ID; augmentation orientation may be retained.',
  };
  records.push(record);
  await writeFile(join(root, record.image), bytes);
}

const candidates = [];
for (let i = 0; i < records.length; i++) {
  for (let j = i + 1; j < records.length; j++) {
    const distance = minimumHashDistance(records[i].hashes, records[j].hashes);
    if (distance <= 6) candidates.push({ left: records[i].id, right: records[j].id, distance,
      acrossOriginalSplits: records[i].originalSplit !== records[j].originalSplit,
      status: 'candidate_only_requires_visual_review' });
  }
}
candidates.sort((a, b) => a.distance - b.distance || a.left.localeCompare(b.left));
const hashes = new Map();
for (const row of variantRows) {
  if (!hashes.has(row.sha256)) hashes.set(row.sha256, []);
  hashes.get(row.sha256).push(row.archiveImage);
}
const exactDuplicates = [...hashes.values()].filter(group => group.length > 1);
const training = records.filter(record => record.originalSplit === 'train');
const pilot = [];
const bins = new Map();
const areaSorted = [...training].sort((a, b) => a.boxAreaSumPct - b.boxAreaSumPct);
for (const [rank, record] of areaSorted.entries()) {
  const types = record.classCounts[0] && record.classCounts[1] ? 'mixed' : record.classCounts[0] ? 'dust' : record.classCounts[1] ? 'bird' : 'no_boxes';
  const bin = `${types}-${Math.min(2, Math.floor(3 * rank / training.length))}`;
  if (!bins.has(bin)) bins.set(bin, []);
  bins.get(bin).push(record);
}
for (const list of bins.values()) pilot.push(list[Math.floor(list.length / 2)]);
const chosen = new Set(pilot.map(record => record.id));
while (pilot.length < Math.min(30, training.length)) {
  let next;
  let best = -Infinity;
  for (const record of training) {
    if (chosen.has(record.id)) continue;
    const distance = Math.min(...pilot.map(selected => minimumHashDistance(record.hashes, selected.hashes)));
    const score = distance + Math.min(record.boxAreaSumPct, 50) / 50;
    if (score > best) { best = score; next = record; }
  }
  pilot.push(next); chosen.add(next.id);
}
// Include an explicit low-sharpness challenge case if diversity sampling missed it.
const blurry = [...training].sort((a, b) => a.sharpness128 - b.sharpness128)[0];
if (!chosen.has(blurry.id)) pilot[pilot.length - 1] = blurry;
const pilotIds = pilot.map(record => record.id);
const splitCounts = {};
for (const record of records) splitCounts[record.originalSplit] = (splitCounts[record.originalSplit] || 0) + 1;
const report = {
  schemaVersion: 1, preparedAt: new Date().toISOString(),
  archiveSha256: createHash('sha256').update(archiveBytes).digest('hex'),
  archiveImages: variantRows.length, canonicalSourceIds: records.length, canonicalOriginalSplitCounts: splitCounts,
  exactDuplicateGroups: exactDuplicates.length, invalidLabelFiles: variantRows.filter(record => record.labelErrors.length).length,
  perceptualCandidates: candidates.length, candidatesAcrossOriginalSplits: candidates.filter(edge => edge.acrossOriginalSplits).length,
  perceptualMethod: '63 AC DCT bits on 32x32 grayscale; minimum Hamming distance over eight rotations/reflections; threshold <=6.',
  identityCaution: 'Filename IDs and perceptual candidates are not verified physical-panel identities. Grid patterns can cause false similarity.',
  pilot: { ids: pilotIds, count: pilotIds.length, originalSplit: 'train',
    selection: 'Box-class/area-proxy strata followed by farthest perceptual diversity; includes a low-sharpness challenge.',
    purpose: 'Annotation protocol development. Original validation/test images are excluded from the pilot.' },
  finalSplitStatus: 'unfrozen_pending_physical_panel_group_review',
  groundTruthStatus: 'No reviewed pixel masks yet. Original boxes are not pixel-coverage ground truth.',
  licence: 'CC BY 4.0, as recorded in archive data.yaml and README.dataset.txt.',
};
await writeFile(join(root, 'data/processed/manifest.json'), JSON.stringify(records, null, 2));
await writeFile(join(root, 'data/audit/variant_manifest.json'), JSON.stringify(variantRows, null, 2));
await writeFile(join(root, 'data/audit/perceptual_candidates.json'), JSON.stringify(candidates, null, 2));
await writeFile(join(root, 'data/audit/preparation_report.json'), JSON.stringify(report, null, 2));
for (const name of ['README.dataset.txt', 'README.roboflow.txt', 'data.yaml']) {
  const entry = entryMap.get(`Soiling_DS_v2_14/${name}`);
  if (entry) await writeFile(join(root, 'data/audit', name), entry.getData());
}

async function contactSheets(list, prefix) {
  for (let start = 0; start < list.length; start += 20) {
    const composite = [];
    for (const [offset, record] of list.slice(start, start + 20).entries()) {
      const left = (offset % 4) * 200;
      const top = Math.floor(offset / 4) * 230;
      const image = await sharp(join(root, record.image)).resize(188, 188, { fit: 'contain', background: '#edf2f4' }).jpeg().toBuffer();
      const text = `<svg width="200" height="42"><rect width="200" height="42" fill="#ffffff"/><text x="6" y="16" font-family="Arial" font-size="13" fill="#172d43">${record.id} | ${record.originalSplit}</text><text x="6" y="33" font-family="Arial" font-size="11" fill="#56677a">D ${record.classCounts[0]} B ${record.classCounts[1]} | sharp ${record.sharpness128.toFixed(1)}</text></svg>`;
      composite.push({ input: image, left: left + 6, top });
      composite.push({ input: Buffer.from(text), left, top: top + 188 });
    }
    const destination = join(root, 'data/audit', `${prefix}-${String(start / 20 + 1).padStart(2, '0')}.jpg`);
    await sharp({ create: { width: 800, height: Math.ceil(Math.min(20, list.length - start) / 4) * 230, channels: 3, background: '#dce5eb' } }).composite(composite).jpeg({ quality: 90 }).toFile(destination);
  }
}
await contactSheets(records, 'contact');
await contactSheets(pilot, 'pilot');
console.log(JSON.stringify({ sourceIds: records.length, originalSplits: splitCounts,
  exactDuplicateGroups: exactDuplicates.length, perceptualCandidates: candidates.length,
  acrossSplitCandidates: report.candidatesAcrossOriginalSplits, pilot: pilotIds, labelErrors: report.invalidLabelFiles }, null, 2));
