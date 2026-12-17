import http from 'node:http';
import { readFile, writeFile, mkdir, readdir, access } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { join, resolve } from 'node:path';
import { promisify } from 'node:util';
import { execFile } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import sharp from 'sharp';
import { validateCorners } from './rectify.mjs';
import { measureCoverage, maskFromLogits } from './coverage.mjs';

const root = fileURLToPath(new URL('.', import.meta.url));
const modelPath = resolve(process.env.STAIN_MODEL_PATH || join(root, 'models/stain_segmenter.onnx'));
const port = Number(process.env.PORT || 4173);
const run = promisify(execFile);
const maxBytes = 24 * 1024 * 1024;
let busy = false;

const assets = new Map([
  ['/', ['public/index.html', 'text/html; charset=utf-8']],
  ['/app.js', ['public/app.js', 'text/javascript; charset=utf-8']],
  ['/styles.css', ['public/styles.css', 'text/css; charset=utf-8']],
  ['/samples/dust.jpg', ['samples/dust.jpg', 'image/jpeg']],
  ['/samples/clean.jpg', ['samples/clean.jpg', 'image/jpeg']],
]);

function sendJson(response, status, data) {
  response.writeHead(status, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
  response.end(JSON.stringify(data));
}

async function readBody(request) {
  const chunks = [];
  let size = 0;
  for await (const chunk of request) {
    size += chunk.length;
    if (size > maxBytes) throw new Error('The image is too large. Choose a smaller image.');
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

async function normalizeImage(bytes) {
  const { data, info } = await sharp(bytes, { limitInputPixels: 20000000, failOn: 'error' })
    .rotate().flatten({ background: '#ffffff' }).toColourspace('srgb').removeAlpha()
    .png().toBuffer({ resolveWithObject: true });
  if (data.length > 12 * 1024 * 1024) throw new Error('The decoded image is too large. Choose a smaller image.');
  return { image: `data:image/png;base64,${data.toString('base64')}`, width: info.width, height: info.height };
}

async function inspect(body) {
  if (!body.image?.startsWith('data:image/png;base64,')) throw new Error('Load an image before inspecting.');
  const bytes = Buffer.from(body.image.slice('data:image/png;base64,'.length), 'base64');
  const metadata = await sharp(bytes, { limitInputPixels: 20000000 }).metadata();
  validateCorners(body.corners, metadata.width, metadata.height);
  const cleaningThreshold = Number(body.cleaningThreshold);
  const maskThreshold = Number(body.maskThreshold);
  measureCoverage([0], [1], cleaningThreshold);
  maskFromLogits([0], maskThreshold);
  const job = join(root, 'results', `web-${randomUUID()}`);
  await mkdir(job, { recursive: true });
  const imagePath = join(job, 'input.png');
  const cornerPath = join(job, 'corners.json');
  await writeFile(imagePath, bytes);
  await writeFile(cornerPath, JSON.stringify(body.corners));
  await run(process.execPath, [join(root, 'cli.mjs'), '--image', imagePath,
    '--corners', cornerPath, '--model', modelPath, '--out', job,
    '--cleaning-threshold', String(cleaningThreshold), '--mask-threshold', String(maskThreshold)],
  { cwd: root, windowsHide: true, timeout: 120000, maxBuffer: 1024 * 1024 });
  const entries = await readdir(job);
  const folder = join(job, entries.find(name => name.startsWith('inspection-')));
  const report = JSON.parse(await readFile(join(folder, 'measurement.json'), 'utf8'));
  const images = {};
  for (const kind of ['rectified', 'mask', 'overlay']) {
    images[kind] = `data:image/png;base64,${(await readFile(join(folder, `${kind}.png`))).toString('base64')}`;
  }
  return { report, images };
}

await access(modelPath);
const server = http.createServer(async (request, response) => {
  response.setHeader('X-Content-Type-Options', 'nosniff');
  response.setHeader('Content-Security-Policy', "default-src 'self'; img-src 'self' data: blob:; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'");
  const host = request.headers.host;
  if (![ `127.0.0.1:${port}`, `localhost:${port}` ].includes(host)) {
    sendJson(response, 403, { error: 'Open the local application address.' }); return;
  }
  const path = new URL(request.url, `http://${host}`).pathname;
  try {
    if (request.method === 'GET' && assets.has(path)) {
      const [file, type] = assets.get(path);
      const bytes = await readFile(join(root, file));
      response.writeHead(200, { 'Content-Type': type, 'Cache-Control': 'no-store' });
      response.end(bytes); return;
    }
    if (request.method === 'GET' && path === '/api/status') {
      sendJson(response, 200, { ready: true, busy }); return;
    }
    if (request.method === 'POST') {
      if (request.headers.origin !== `http://${host}`) {
        sendJson(response, 403, { error: 'Requests must come from the local application.' }); return;
      }
      if (path === '/api/image') {
        const normalized = await normalizeImage(await readBody(request));
        sendJson(response, 200, normalized); return;
      }
      if (path === '/api/inspect') {
        if (busy) { sendJson(response, 409, { error: 'An inspection is running. Try again shortly.' }); return; }
        busy = true;
        try {
          const result = await inspect(JSON.parse((await readBody(request)).toString('utf8')));
          sendJson(response, 200, result);
        } finally { busy = false; }
        return;
      }
    }
    sendJson(response, 404, { error: 'This address was not found.' });
  } catch (error) {
    console.error(error.message);
    const message = error.killed ? 'Inspection timed out. Try a different image.' : error.message;
    sendJson(response, 400, { error: message });
  }
});
server.requestTimeout = 150000;
server.listen(port, '127.0.0.1', () => console.log(`Solar surface inspector is ready at http://127.0.0.1:${port}`));
