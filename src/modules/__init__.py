"""
模块包初始化
"""
from .template_parser import TemplateParser
from .guide_analyzer import GuideAnalyzer
from .material_organizer_v3 import MaterialOrganizer  # 使用中转API Vision版本
from .content_generator_v2 import ContentGenerator  # 使用改进版V2
from .image_processor import ImageProcessor
from .report_renderer_v3 import ReportRenderer  # 使用V3版本

__all__ = [
    'TemplateParser',
    'GuideAnalyzer',
    'MaterialOrganizer',
    'ContentGenerator',
    'ImageProcessor',
    'ReportRenderer',
]
