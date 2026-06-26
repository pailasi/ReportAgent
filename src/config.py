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
# DeepSeek API（用于文本生成）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

# 图像API（用于截图分析 - 使用中转API）
IMAGE_API_KEY = os.getenv("IMAGE_API_KEY")
IMAGE_API_BASE_URL = os.getenv("IMAGE_API_BASE_URL", "https://api.camel-hub.com/v1")

# 支持的文件格式
SUPPORTED_DOC_FORMATS = [".docx", ".pdf"]
SUPPORTED_IMAGE_FORMATS = [".png", ".jpg", ".jpeg", ".bmp"]
SUPPORTED_CODE_FORMATS = [".py", ".java", ".cpp", ".c", ".js", ".ts", ".go", ".rs"]

# 默认配置
DEFAULT_FONT = "宋体"
DEFAULT_HEADING_FONT = "黑体"
DEFAULT_FONT_SIZE = 12
DEFAULT_LINE_SPACING = 1.5
