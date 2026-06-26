"""
Module 3: 素材整理器
负责整理用户提供的代码和截图素材，不做深度理解
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
import base64
from anthropic import Anthropic  # 用于Vision API
from PIL import Image
import io

from src.config import ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL
from src.utils.logger import setup_logger

logger = setup_logger("MaterialOrganizer")


class MaterialOrganizer:
    """素材整理器（截图理解使用Claude Vision API）"""

    def __init__(self, vision_api_key: Optional[str] = None, vision_base_url: Optional[str] = None):
        self.vision_api_key = vision_api_key or ANTHROPIC_API_KEY
        self.vision_base_url = vision_base_url or ANTHROPIC_BASE_URL
        if self.vision_api_key:
            self.vision_client = Anthropic(api_key=self.vision_api_key, base_url=self.vision_base_url)
        else:
            self.vision_client = None
            logger.warning("未配置Claude API Key，截图分析功能将受限")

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
                "language": self._detect_language(file_path.suffix),
                "content": content,
                "line_count": len(content.split("\n")),
                "size": len(content),
            }

            code_data.append(file_info)

        return code_data

    def _organize_screenshots(self) -> List[Dict[str, Any]]:
        """整理截图文件"""
        screenshot_data = []

        for screenshot in self.screenshots:
            logger.info(f"处理截图: {screenshot}")

            file_path = Path(screenshot)

            # 获取图片基本信息
            try:
                with Image.open(screenshot) as img:
                    width, height = img.size
                    format_type = img.format
            except Exception as e:
                logger.error(f"无法打开图片 {screenshot}: {e}")
                continue

            screenshot_info = {
                "file_name": file_path.name,
                "file_path": str(file_path),
                "width": width,
                "height": height,
                "format": format_type,
                "description": None,  # 将由AI填充
                "extracted_text": None,  # OCR提取的文本
                "key_info": [],  # 关键信息
            }

            # 使用Claude Vision API理解截图内容
            if self.vision_client:
                self._analyze_screenshot(screenshot_info)

            screenshot_data.append(screenshot_info)

        return screenshot_data

    def _analyze_screenshot(self, screenshot_info: Dict[str, Any]):
        """使用Claude Vision API理解截图内容"""
        logger.info(f"使用Claude Vision API分析截图: {screenshot_info['file_name']}")

        try:
            # 读取图片并转为base64
            with open(screenshot_info["file_path"], "rb") as f:
                image_data = base64.standard_b64encode(f.read()).decode("utf-8")

            # 判断图片类型
            ext = Path(screenshot_info["file_path"]).suffix.lower()
            media_type_map = {
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".gif": "image/gif",
                ".webp": "image/webp"
            }
            media_type = media_type_map.get(ext, "image/png")

            prompt = """请分析这张实验截图，提取关键信息。

请返回JSON格式：
{
    "description": "这是什么内容的截图（简短描述）",
    "key_info": ["关键信息1", "关键信息2", ...],
    "suggested_caption": "建议的图片说明文字"
}

例如：
- 如果是代码运行结果，提取输出的数据、错误信息等
- 如果是程序界面，描述界面的功能和状态
- 如果是配置界面，提取关键的配置项
- 如果包含数据或图表，提取具体的数值
"""

            response = self.vision_client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1000,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": media_type,
                                    "data": image_data,
                                },
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ],
                    }
                ],
            )

            result_text = response.content[0].text

            # 解析JSON
            import json
            if "```json" in result_text:
                json_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                json_text = result_text.split("```")[1].split("```")[0].strip()
            else:
                json_text = result_text

            result = json.loads(json_text)

            # 更新截图信息
            screenshot_info["description"] = result.get("description")
            screenshot_info["key_info"] = result.get("key_info", [])
            screenshot_info["suggested_caption"] = result.get("suggested_caption")

            logger.info(f"截图分析完成: {result.get('description')}")

        except Exception as e:
            logger.error(f"截图分析失败: {e}")
            screenshot_info["description"] = "截图"
            screenshot_info["key_info"] = []

    def _detect_language(self, extension: str) -> str:
        """根据文件扩展名检测编程语言"""
        lang_map = {
            ".py": "Python",
            ".java": "Java",
            ".cpp": "C++",
            ".c": "C",
            ".js": "JavaScript",
            ".ts": "TypeScript",
            ".go": "Go",
            ".rs": "Rust",
            ".php": "PHP",
            ".rb": "Ruby",
            ".swift": "Swift",
            ".kt": "Kotlin",
            ".cs": "C#",
        }
        return lang_map.get(extension.lower(), "Unknown")

    def get_code_content(self, file_name: Optional[str] = None) -> str:
        """获取代码内容（所有或指定文件）"""
        if file_name:
            for code in self.organized_data.get("codes", []):
                if code["file_name"] == file_name:
                    return code["content"]
            return ""
        else:
            # 返回所有代码
            contents = []
            for code in self.organized_data.get("codes", []):
                contents.append(f"# {code['file_name']}\n{code['content']}")
            return "\n\n".join(contents)

    def get_screenshot_info(self, index: int) -> Optional[Dict[str, Any]]:
        """获取指定索引的截图信息"""
        screenshots = self.organized_data.get("screenshots", [])
        if 0 <= index < len(screenshots):
            return screenshots[index]
        return None
