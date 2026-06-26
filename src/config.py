"""
配置管理模块
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
TEMP_DIR = PROJECT_ROOT / "temp"

# 创建必要的目录
OUTPUT_DIR.mkdir(exist_ok=True)
TEMP_DIR.mkdir(exist_ok=True)

# API配置
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")  # 用于图像相关功能（Vision API）
ANTHROPIC_BASE_URL = os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com")  # 支持中转API
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")    # 用于文本理解和生成
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

# 支持的文件格式
SUPPORTED_DOC_FORMATS = [".docx", ".pdf"]
SUPPORTED_IMAGE_FORMATS = [".png", ".jpg", ".jpeg", ".bmp"]
SUPPORTED_CODE_FORMATS = [".py", ".java", ".cpp", ".c", ".js", ".ts", ".go", ".rs"]

# 默认配置
DEFAULT_FONT = "宋体"
DEFAULT_HEADING_FONT = "黑体"
DEFAULT_FONT_SIZE = 12
DEFAULT_LINE_SPACING = 1.5
