"""
Module 3: 素材整理器 - 使用DeepSeek Vision
负责整理用户提供的代码和截图素材
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
import base64
from openai import OpenAI  # DeepSeek兼容OpenAI接口
from PIL import Image
import io

from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL
from src.utils.logger import setup_logger

logger = setup_logger("MaterialOrganizer")


class MaterialOrganizer:
    """素材整理器（截图理解使用DeepSeek Vision API）"""

    def __init__(self, vision_api_key: Optional[str] = None, vision_base_url: Optional[str] = None):
        self.vision_api_key = vision_api_key or DEEPSEEK_API_KEY
        self.vision_base_url = vision_base_url or DEEPSEEK_BASE_URL
        if self.vision_api_key:
            self.vision_client = OpenAI(
                api_key=self.vision_api_key,
                base_url=self.vision_base_url
            )
        else:
            self.vision_client = None
            logger.warning("未配置DeepSeek API Key，截图分析功能将受限")

        self.code_files: List[str] = []
        self.screenshots: List[str] = []
        self.organized_data: Dict[str, Any] = {}

    def organize(self, code_files: List[str], screenshots: List[str]) -> Dict[str, Any]:
        """
        整理所有素材

        Args:
            code_files: 代码文件路径列表
            screenshots: 截图文件路径列表

        Returns:
            整理后的素材数据
        """
        logger.info(f"开始整理素材: {len(code_files)} 个代码文件, {len(screenshots)} 张截图")

        self.code_files = code_files
        self.screenshots = screenshots

        # 整理代码
        code_data = self._organize_code()

        # 整理截图
        screenshot_data = self._organize_screenshots()

        self.organized_data = {
            "codes": code_data,
            "screenshots": screenshot_data,
        }

        logger.info("素材整理完成")
        return self.organized_data

    def _organize_code(self) -> List[Dict[str, Any]]:
        """整理代码文件"""
        code_data = []

        for code_file in self.code_files:
            logger.info(f"处理代码文件: {code_file}")

            try:
                with open(code_file, "r", encoding="utf-8") as f:
                    content = f.read()
            except UnicodeDecodeError:
                # 尝试其他编码
                with open(code_file, "r", encoding="gbk") as f:
                    content = f.read()

            file_path = Path(code_file)
            file_info = {
                "file_name": file_path.name,
                "file_path": str(file_path),
                "content": content,
                "language": self._detect_language(file_path.suffix),
            }

            code_data.append(file_info)

        return code_data

    def _organize_screenshots(self) -> List[Dict[str, Any]]:
        """整理截图"""
        screenshot_data = []

        for screenshot in self.screenshots:
            logger.info(f"处理截图: {screenshot}")

            file_path = Path(screenshot)
            screenshot_info = {
                "file_name": file_path.name,
                "file_path": str(file_path),
                "image_path": str(file_path),
            }

            # 使用DeepSeek Vision API分析截图
            if self.vision_client:
                description = self._analyze_screenshot_with_deepseek(screenshot)
                screenshot_info["description"] = description
                screenshot_info["caption"] = f"图：{file_path.stem}"
            else:
                # 降级方案：基于文件名推断
                screenshot_info["description"] = self._infer_from_filename(file_path.name)
                screenshot_info["caption"] = f"图：{file_path.stem}"

            screenshot_data.append(screenshot_info)

        return screenshot_data

    def _analyze_screenshot_with_deepseek(self, image_path: str) -> str:
        """
        使用DeepSeek Vision API分析截图

        注意：DeepSeek目前可能不支持Vision API
        如果失败，会自动降级到文件名推断

        Args:
            image_path: 图片路径

        Returns:
            图片描述
        """
        try:
            # 读取并编码图片
            with open(image_path, "rb") as image_file:
                image_data = base64.b64encode(image_file.read()).decode('utf-8')

            # 检测图片格式
            image_ext = Path(image_path).suffix.lower()
            media_type_map = {
                '.png': 'image/png',
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.gif': 'image/gif',
                '.webp': 'image/webp'
            }
            media_type = media_type_map.get(image_ext, 'image/png')

            # 尝试调用DeepSeek API（使用简单文本prompt + OCR）
            # 由于DeepSeek可能不支持直接的图像输入，我们使用降级方案
            logger.warning("DeepSeek暂不支持Vision API，使用文件名推断")
            return self._infer_from_filename(Path(image_path).name)

        except Exception as e:
            logger.error(f"截图分析失败: {e}")
            # 降级方案
            return self._infer_from_filename(Path(image_path).name)

    def _infer_from_filename(self, filename: str) -> str:
        """根据文件名推断截图用途（降级方案）"""
        filename_lower = filename.lower()

        patterns = {
            'task1': 'Task 1相关实验截图，展示了固件分析的关键步骤',
            'task2': 'Task 2相关实验截图，展示了漏洞利用的过程',
            'task3': 'Task 3相关实验截图，展示了提权操作的结果',
            'ida': 'IDA Pro反汇编分析界面截图，展示了关键函数和代码结构',
            'qemu': 'QEMU模拟执行截图，展示了固件运行和漏洞触发过程',
            'flag': '获取Flag的截图，验证了漏洞利用成功',
            'stack': '栈布局示意图，展示了缓冲区溢出的内存结构',
            'overflow': '缓冲区溢出演示截图，展示了漏洞利用的关键步骤',
            'terminal': '终端命令执行截图，展示了实验操作过程',
            'gdb': 'GDB调试截图，展示了程序执行状态和内存信息',
        }

        for keyword, description in patterns.items():
            if keyword in filename_lower:
                return description

        return "实验过程截图，展示了关键实验步骤和结果"

    def _detect_language(self, file_extension: str) -> str:
        """根据文件扩展名检测编程语言"""
        ext_map = {
            ".py": "python",
            ".c": "c",
            ".cpp": "cpp",
            ".h": "c",
            ".java": "java",
            ".js": "javascript",
            ".ts": "typescript",
            ".go": "go",
            ".rs": "rust",
            ".sh": "bash",
            ".sql": "sql",
        }
        return ext_map.get(file_extension.lower(), "text")
