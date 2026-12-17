# JavaScript stain coverage prototype

Runs the project's exported U-Net using Node.js and ONNX Runtime. Select four corners of a fully visible flat glass surface in a still image or extracted video frame. The program rectifies it to 512 x 512, predicts a binary stain mask, counts stained pixels, and saves a JSON measurement with images.

## Interactive inspector

Run `node server.mjs` from this directory, then open `http://127.0.0.1:4173`. The local model belongs at `models/stain_segmenter.onnx`. To use a different path, set the `STAIN_MODEL_PATH` environment variable before starting the server. `PORT` changes the default port.

The interface includes two labelled generated samples. The first sample is inspected automatically. To inspect a photo, upload JPEG, PNG or WebP, mark the four inner glass corners clockwise from top left, then choose **Inspect surface**. Drag corner points to refine the selection. Change the cleaning threshold to update the assessment or change the detection threshold and run a new inspection. Download the overlay or measurement JSON from the result panel.

The server binds only to this computer's loopback address. Uploaded images and completed inspection artifacts are saved under `results/`. Each inspection runs the same CLI calculation described below.

## Setup and run

Use Node.js 20 or later. Install dependencies with `pnpm install` (or `npm install`).

Save the glass corners in `corners.json` in top-left, top-right, bottom-right, bottom-left order. Coordinates use the original-resolution image after EXIF orientation. Exclude frame and background. Example for an already rectified 512 x 512 glass crop:

```json
[[0, 0], [511, 0], [511, 511], [0, 511]]
```

```powershell
node cli.mjs --image "panel.jpg" --corners "corners.json" --model "stain_segmenter.onnx" --out "results"
```

Pass the path of the existing `models/stain_segmenter.onnx` from the original project. A missing model is an error. The model input is RGB/ImageNet-normalized float32 NCHW. Inference uses a single view without flip TTA. Results can differ from the older PyTorch pipeline, which used automatic contours, Lanczos sampling and flip TTA.

Each successful run creates a unique inspection folder with `rectified.png`, `mask.png`, `overlay.png` and `measurement.json`. The report records the input path, corners, model SHA-256, thresholds and raw pixel counts. Runs publish their output only after all artifacts are written.

Coverage is `100 * stained glass pixels / all glass pixels`. The full rectified quadrilateral is the glass denominator. The default cleaning threshold is an illustrative 10%, configurable with `--cleaning-threshold`. Decisions use the unrounded measurement. `--mask-threshold` controls the segmentation probability cutoff. There is no stain-type prediction in this binary model.

## Validation and limitations

The existing checkpoint was trained on generated panels. Real-image accuracy still needs validation. A successful model run establishes execution, not accuracy. Use fully visible, unobstructed flat surfaces with adequate detail. Corner selection and image quality are operator responsibilities in this first version. The program does not automatically detect panels, blur, glare or occlusion.

Run numerical and geometry regression checks using `node --test`. The tests check the 12.5% worked example, masked denominators, threshold boundaries, normalization and perspective mapping.

## Next stage

Validate the 2D mask and coverage on reviewed photos, then add frame selection and panel tracking. For 3D, reconstruct surface geometry and camera poses from overlapping views, project masks onto the surface, combine observations once per surface region and calculate stain area divided by inspected surface area. Curved surfaces require area weighting on the mesh and reporting observed-area completeness. A single uncalibrated photo cannot generally determine full 3D geometry or coverage of hidden surfaces.

References: [ONNX Runtime Node.js](https://onnxruntime.ai/docs/get-started/with-javascript/node.html) and [COLMAP reconstruction tutorial](https://colmap.github.io/tutorial.html).
