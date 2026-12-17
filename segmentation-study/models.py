import segmentation_models_pytorch as smp
import torch
from pathlib import Path
MODELS={
    'unet_resnet34':{'architecture':'U-Net','encoder':'resnet34','pretraining':'ImageNet'},
    'segformer_b0':{'architecture':'SegFormer','encoder':'mit_b0','pretraining':'ImageNet'},
    'upernet_convnextv2_atto':{'architecture':'UPerNet','encoder':'tu-convnextv2_atto.fcmae_ft_in1k','pretraining':'FCMAE then ImageNet fine-tuning'},
    'upernet_mobilenetv4':{'architecture':'UPerNet','encoder':'tu-mobilenetv4_conv_small.e2400_r224_in1k','pretraining':'ImageNet-1k, timm public 2024 MobileNetV4 checkpoint'},
}
def build(name,pretrained=True):
    # Use the original public weight endpoints rather than an HF cache transport
    # which stalled in this environment. Never silently fall back to random weights.
    if name=='unet_resnet34':
        m=smp.Unet(encoder_name='resnet34',encoder_weights=None,in_channels=3,classes=1)
        if pretrained:m.encoder.load_state_dict(torch.hub.load_state_dict_from_url('https://download.pytorch.org/models/resnet34-333f7ec4.pth',map_location='cpu',check_hash=True))
        return m
    if name=='segformer_b0':
        m=smp.Segformer(encoder_name='mit_b0',encoder_weights=None,in_channels=3,classes=1,decoder_segmentation_channels=128)
        if pretrained:m.encoder.load_state_dict(torch.hub.load_state_dict_from_url('https://github.com/qubvel/segmentation_models.pytorch/releases/download/v0.0.2/mit_b0.pth',map_location='cpu'))
        return m
    if name=='upernet_convnextv2_atto':
        return smp.UPerNet(encoder_name=MODELS[name]['encoder'],encoder_weights='imagenet' if pretrained else None,in_channels=3,classes=1,decoder_channels=128,
            pretrained_cfg_overlay={'url':'https://dl.fbaipublicfiles.com/convnext/convnextv2/im1k/convnextv2_atto_1k_224_ema.pt','hf_hub_id':None})
    if name=='upernet_mobilenetv4':
        checkpoint=Path(__file__).resolve().parent/'.cache/mobilenetv4/model.safetensors'
        if pretrained and not checkpoint.exists():raise RuntimeError('Run acquire_mobile.py first. No silent random-pretraining fallback.')
        return smp.UPerNet(encoder_name=MODELS[name]['encoder'],encoder_weights='imagenet' if pretrained else None,in_channels=3,classes=1,decoder_channels=128,
            pretrained_cfg_overlay={'file':str(checkpoint),'hf_hub_id':None,'url':None})
    raise ValueError(name)
