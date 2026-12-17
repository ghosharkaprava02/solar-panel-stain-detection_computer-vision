const $ = id => document.getElementById(id);
const canvas = $('source');
const ctx = canvas.getContext('2d');
let image = null;
let corners = [];
let current = null;
let imageData = null;
let selectedView = 'overlay';
let running = false;
let dragging = -1;
let loadingImage = false;

function fail(message) { $('error').textContent = message; $('error').hidden = false; }
function clearError() { $('error').hidden = true; }
function updateControls() {
  $('inspect').disabled = running || loadingImage || !image || corners.length !== 4;
  for (const id of ['reset', 'upload', 'sample-dust', 'sample-clean', 'mask-threshold', 'cleaning-threshold']) $(id).disabled = running || loadingImage;
  $('corner-hint').textContent = corners.length === 4 ? '4 corners selected · drag to refine' : `Select ${['top-left', 'top-right', 'bottom-right', 'bottom-left'][corners.length]} glass corner (${corners.length}/4)`;
}
function clearResult() {
  current = null;
  $('result-image').hidden = true; $('result-chip').hidden = true; $('result-placeholder').hidden = false;
  for (const id of ['coverage', 'stained-pixels', 'glass-pixels']) $(id).textContent = '—';
  $('decision').textContent = 'Awaiting inspection'; $('decision').className = 'decision-title';
  $('decision-detail').textContent = 'The configured policy will be applied to the measured percentage.';
  $('calculation').textContent = 'A result will appear after inspection.';
  $('download-overlay').disabled = true; $('download-report').disabled = true;
}
function draw() {
  if (!image) return;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(image, 0, 0);
  if (!corners.length) return;
  const scale = canvas.width / canvas.getBoundingClientRect().width;
  ctx.strokeStyle = '#edc06b'; ctx.lineWidth = 2 * scale;
  ctx.fillStyle = '#d9d64c15'; ctx.beginPath();
  corners.forEach(([x, y], index) => index ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
  if (corners.length === 4) { ctx.closePath(); ctx.fill(); }
  ctx.stroke();
  corners.forEach(([x, y], index) => {
    ctx.beginPath(); ctx.arc(x, y, 8 * scale, 0, 2 * Math.PI);
    ctx.fillStyle = '#f6d48a'; ctx.fill(); ctx.strokeStyle = '#1c3e2f'; ctx.lineWidth = 1.5 * scale; ctx.stroke();
    ctx.fillStyle = '#19392c'; ctx.font = `bold ${9 * scale}px Arial`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(index + 1, x, y);
  });
}
function position(event) {
  const rect = canvas.getBoundingClientRect();
  // Canvas CSS preserves the source aspect ratio, so pointer coordinates match the bitmap.
  return [Math.max(0, Math.min(canvas.width - 1, (event.clientX - rect.left) * canvas.width / rect.width)), Math.max(0, Math.min(canvas.height - 1, (event.clientY - rect.top) * canvas.height / rect.height))];
}
canvas.addEventListener('pointerdown', event => {
  if (running || loadingImage || !image) return;
  const point = position(event);
  const radius = 16 * canvas.width / canvas.getBoundingClientRect().width;
  dragging = corners.findIndex(([x, y]) => Math.hypot(x - point[0], y - point[1]) < radius);
  if (dragging < 0 && corners.length < 4) { corners.push(point); dragging = corners.length - 1; }
  if (dragging >= 0) { clearResult(); clearError(); canvas.setPointerCapture(event.pointerId); }
  draw(); updateControls();
});
canvas.addEventListener('pointermove', event => { if (dragging >= 0 && !running) { corners[dragging] = position(event); draw(); } });
canvas.addEventListener('pointerup', () => { dragging = -1; });
canvas.addEventListener('pointercancel', () => { dragging = -1; });
$('reset').addEventListener('click', () => { corners = []; clearResult(); clearError(); draw(); updateControls(); });

async function api(url, options) {
  const response = await fetch(url, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || 'The request failed.');
  return body;
}
async function loadImage(blob, name, sample) {
  loadingImage = true; clearError(); clearResult(); updateControls();
  try {
    const normalized = await api('/api/image', { method: 'POST', body: blob });
    const nextImage = new Image();
    nextImage.src = normalized.image;
    await nextImage.decode();
    image = nextImage; imageData = normalized.image;
    canvas.width = normalized.width; canvas.height = normalized.height;
    // Keep the displayed canvas aspect equal to its bitmap for exact corner picking.
    canvas.style.width = 'auto'; canvas.style.height = 'auto'; canvas.style.maxWidth = '100%'; canvas.style.maxHeight = '100%';
    canvas.style.aspectRatio = `${normalized.width}/${normalized.height}`;
    corners = sample ? [[8, 8], [503, 8], [503, 503], [8, 503]] : [];
    $('image-name').textContent = name;
    $('image-size').textContent = `${normalized.width} × ${normalized.height} px`;
    $('source-chip').textContent = sample ? 'GENERATED SAMPLE' : 'UPLOADED PHOTO';
    $('sample-dust').classList.toggle('active', sample === 'dust');
    $('sample-clean').classList.toggle('active', sample === 'clean');
    draw();
  } catch (error) { fail(error.message); }
  finally { loadingImage = false; updateControls(); }
}
async function sample(kind) {
  try {
    const response = await fetch(`/samples/${kind}.jpg`);
    if (!response.ok) throw new Error('Sample image could not be loaded.');
    await loadImage(await response.blob(), `${kind === 'dust' ? 'Dust accumulation' : 'Clean panel'} · generated sample`, kind);
  } catch (error) { fail(error.message); }
}
$('sample-dust').addEventListener('click', () => sample('dust'));
$('sample-clean').addEventListener('click', () => sample('clean'));
$('upload').addEventListener('change', async event => {
  const file = event.target.files[0];
  if (file) await loadImage(file, file.name, false);
  event.target.value = '';
});

function renderResult() {
  if (!current) return;
  const report = current.report;
  report.cleaningThresholdPct = Number($('cleaning-threshold').value);
  report.cleaningRecommended = report.coveragePct >= report.cleaningThresholdPct;
  $('coverage').textContent = report.coveragePct.toFixed(2);
  $('stained-pixels').textContent = report.stainedPixels.toLocaleString();
  $('glass-pixels').textContent = report.glassPixels.toLocaleString();
  $('calculation').textContent = `${report.stainedPixels.toLocaleString()} ÷ ${report.glassPixels.toLocaleString()} × 100 = ${report.coveragePct.toFixed(2)}%`;
  $('decision').textContent = report.cleaningRecommended ? 'Cleaning recommended' : 'Below cleaning threshold';
  $('decision').className = `decision-title ${report.cleaningRecommended ? 'high' : 'low'}`;
  $('decision-detail').textContent = `${report.coveragePct.toFixed(2)}% coverage ${report.cleaningRecommended ? 'meets or exceeds' : 'is below'} your ${report.cleaningThresholdPct}% cleaning threshold.`;
  $('result-image').src = current.images[selectedView]; $('result-image').hidden = false; $('result-placeholder').hidden = true;
  $('result-image').alt = `${selectedView} view of the selected panel`;
  $('result-chip').hidden = false;
  const labels = { overlay: 'RED / DETECTED STAIN', mask: 'WHITE / DETECTED STAIN', rectified: 'RECTIFIED GLASS SURFACE' };
  const captions = { overlay: 'Predicted stains highlighted on the rectified surface.', mask: 'White pixels are counted as stain; black pixels as clear.', rectified: 'The selected glass is mapped onto a uniform pixel grid.' };
  $('result-chip').textContent = labels[selectedView]; $('view-caption').textContent = captions[selectedView];
  $('download-overlay').disabled = false; $('download-report').disabled = false;
}
async function inspect() {
  if (!image || corners.length !== 4 || running) return;
  running = true; clearError(); clearResult(); updateControls(); $('loading').hidden = false;
  try {
    current = await api('/api/inspect', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ image: imageData, corners, maskThreshold: Number($('mask-threshold').value), cleaningThreshold: Number($('cleaning-threshold').value) }) });
    renderResult();
  } catch (error) { fail(error.message); }
  finally { running = false; $('loading').hidden = true; updateControls(); }
}
$('inspect').addEventListener('click', inspect);
$('cleaning-threshold').addEventListener('input', () => { $('cleaning-value').textContent = `${$('cleaning-threshold').value}%`; renderResult(); });
$('mask-threshold').addEventListener('input', () => { $('mask-value').textContent = Number($('mask-threshold').value).toFixed(2); clearResult(); });
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => {
  selectedView = button.dataset.view;
  document.querySelectorAll('[data-view]').forEach(item => item.classList.toggle('active', item === button));
  renderResult();
}));
function download(href, name) { const link = document.createElement('a'); link.href = href; link.download = name; document.body.append(link); link.click(); link.remove(); }
$('download-overlay').addEventListener('click', () => { if (current) download(current.images.overlay, 'solar-panel-stain-overlay.png'); });
$('download-report').addEventListener('click', () => {
  if (!current) return;
  const report = { ...current.report, sourceName: $('image-name').textContent };
  const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' }));
  download(url, 'solar-panel-measurement.json'); setTimeout(() => URL.revokeObjectURL(url), 1000);
});
window.addEventListener('resize', draw);
await sample('dust');
if (image) await inspect();
