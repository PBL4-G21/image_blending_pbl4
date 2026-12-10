## @package blending
#  @brief Alpha-blending for a two-projector flat-screen display (PBL4 G2).

from .projector import Projector, intersect_ray_plane
from .mask_generator import MaskGenerator
from .image_splitter import ImageSplitter, ScreenSimulator, apply_mask
from .configurator import Configurator
from .output import ProjectorOutput, ImageOutput, PatternOutput, TunerOutput, VideoOutput

__all__ = ["Projector", "intersect_ray_plane", "MaskGenerator", "ImageSplitter",
           "ScreenSimulator", "apply_mask", "Configurator", "ProjectorOutput",
           "ImageOutput", "PatternOutput", "TunerOutput", "VideoOutput"]
