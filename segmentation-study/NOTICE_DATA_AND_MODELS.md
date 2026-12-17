# Third-party data and model notice

SolarSight is supplied for local academic review with source attribution. Public availability is not a blanket permission to relicense photographs or models.

- Translucent author data: https://translucentdata.github.io/Tanslucentdata.github.io/ ; paper https://doi.org/10.3390/electronics13244859 . The compact package includes one attributed benchmark image/mask pair. Original archive rights must be checked separately; article CC BY does not automatically license the archive. The restoration script downloads the original release rather than republishing it.
- PVSDL: https://huggingface.co/datasets/asdmd/PVSDL_DATASET , revision adb5be58b27d58f3631496df187817380b0b75de. Publisher card declares MIT. Individual-image provenance was not independently verified. The real-dust example retains its existing stock-photo watermark; it must not be represented as the student's original image. A clean verification photo is included solely for academic testing. Do not remove source watermarks.
- MobileNetV4 public encoder: timm/mobilenetv4_conv_small.e2400_r224_in1k, revision 331fb803779522b685cf942e15f914fb6741c1eb; source model card declares Apache-2.0. Source and SHA-256 are retained in .cache/mobilenetv4/source.json.
- U-Net, SegFormer, ConvNeXt V2, UPerNet and MobileNetV4 methods are attributed in the technical report. Models are implemented through segmentation-models-pytorch and timm. Their package/model licences and ImageNet pretraining terms remain separate. Check upstream terms before public redistribution or commercial deployment.

The report contains figures computed from saved local experiments and a clearly labelled artificial geometry oracle. It does not claim dataset or model ownership. No external publication or public upload of this package was performed.

## Coverage-validation extension — 11 December 2026

The new compact package includes the openly licensed Figure 16 PNG and seven photograph/reference crops from Go et al., https://doi.org/10.3390/electronics13244859 (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). Cropping, thresholding, resizing and project overlays are documented modifications; no author model-output row is used as truth. This article licence is not silently extended to its separate source archive.

RR2 source images, original tables and method files are attributed to Smestad et al., https://doi.org/10.17632/sss2jf7t9g.1 (CC BY 4.0); associated publication https://doi.org/10.1016/j.solmat.2023.112437 . Expert CSVs are unchanged; project result JSON and figures are derived analyses. Original ImageJ macro files are retained for provenance and are not executed. The separate research addendum attributes source images in its captions. Controlled composites use the existing PVSDL photographs, retain their provenance limitations, and are clearly identified as rendered support, not natural ground truth. No public publication or external account upload was performed.

## Existing-mask real-image extension - 14 December 2026

De-Solar images and existing masks: Duran et al./UARK-AICV SolarFormer++, https://doi.org/10.1109/TIA.2025.3574675 and https://github.com/UARK-AICV/SolarFormerPlusPlus . SoilingNet annotations: ThomasGust/SoilingNet, https://github.com/ThomasGust/SoilingNet ; original DeepSolarEye imagery: Mehta et al., WACV2018. Source scripts retrieve public author files directly. No explicit broad source-image/annotation redistribution licence was identified for these two derivative mask releases. Keep attribution and source terms; do not silently grant commercial or public dataset redistribution rights. Local report figures include credited crops/overlays for academic analysis. No public dataset, model or report upload was performed. Full source corpora are omitted from the compact review package; one credited derived UAV demonstration pair supports local software review. Existing package/model pretraining licences remain separate.
