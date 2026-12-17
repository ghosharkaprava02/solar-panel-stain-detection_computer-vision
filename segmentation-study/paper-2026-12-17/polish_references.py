"""Replace preprint metadata with verified proceedings records."""
from pathlib import Path

p = Path(__file__).with_name('article.tex')
s = p.read_text(encoding='utf-8')
replacements = {
 r'\emph{arXiv preprint arXiv:2404.10518}. \url{https://doi.org/10.48550/arXiv.2404.10518}.': r'In \emph{Computer Vision -- ECCV 2024}. Springer, 78--96. \url{https://doi.org/10.1007/978-3-031-73661-2_5}.',
 r'\emph{arXiv preprint arXiv:1505.04597}. \url{https://doi.org/10.48550/arXiv.1505.04597}.': r'In \emph{Medical Image Computing and Computer-Assisted Intervention -- MICCAI 2015}. Springer, 234--241. \url{https://doi.org/10.1007/978-3-319-24574-4_28}.',
 r'\emph{arXiv preprint arXiv:2301.00808}. \url{https://doi.org/10.48550/arXiv.2301.00808}.': r'In \emph{IEEE/CVF Conference on Computer Vision and Pattern Recognition}. 16133--16142. \url{https://openaccess.thecvf.com/content/CVPR2023/html/Woo_ConvNeXt_V2_Co-Designing_and_Scaling_ConvNets_With_Masked_Autoencoders_CVPR_2023_paper.html}.',
 r'\emph{arXiv preprint arXiv:1807.10221}. \url{https://doi.org/10.48550/arXiv.1807.10221}.': r'In \emph{European Conference on Computer Vision}. 418--434. \url{https://www.ecva.net/papers/eccv_2018/papers_ECCV/html/Tete_Xiao_Unified_Perceptual_Parsing_ECCV_2018_paper.php}.',
 r'\emph{arXiv preprint arXiv:2105.15203}. \url{https://doi.org/10.48550/arXiv.2105.15203}.': r'In \emph{Advances in Neural Information Processing Systems}, Vol.~34. 12077--12090. \url{https://arxiv.org/abs/2105.15203}.',
}
for before, after in replacements.items():
    if before in s:
        s = s.replace(before, after)
    elif after not in s:
        raise ValueError('Expected reference missing: ' + before)
p.write_text(s, encoding='utf-8')
