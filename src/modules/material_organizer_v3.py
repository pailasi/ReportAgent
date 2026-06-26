"""
Module 3: 素材整理器 - 使用中转API的Vision功能
负责整理用户提供的代码和截图素材
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
import base64
import time
from openai import OpenAI  # 中转API兼容OpenAI接口
from PIL import Image
import io

from src.config import IMAGE_API_KEY, IMAGE_API_BASE_URL
from src.utils.logger import setup_logger

logger = setup_logger("MaterialOrganizer")


class MaterialOrganizer:
    """素材整理器（使用中转API的Vision功能）"""

    def __init__(self, vision_api_key: Optional[str] = None, vision_base_url: Optional[str] = None):
        self.vision_api_key = vision_api_key or IMAGE_API_KEY
        self.vision_base_url = vision_base_url or IMAGE_API_BASE_URL
        if self.vision_api_key:
            self.vision_client = OpenAI(
                api_key=self.vision_api_key,
                base_url=self.vision_base_url
            )
        else:
            self.vision_client = None
            logger.warning("未配置图像API Key，截图分析功能将受限")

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

        for idx, screenshot in enumerate(self.screenshots):
            logger.info(f"处理截图 ({idx+1}/{len(self.screenshots)}): {screenshot}")

            file_path = Path(screenshot)
            screenshot_info = {
                "file_name": file_path.name,
                "file_path": str(file_path),
                "image_path": str(file_path),
            }

            # 使用中转API的Vision功能分析截图
            if self.vision_client:
                # 在处理多个截图时添加延迟，避免速率限制
                if idx > 0:
                    time.sleep(2)  # 每张截图之间等待2秒

                description = self._analyze_screenshot_with_vision(screenshot)
                screenshot_info["description"] = description
                screenshot_info["caption"] = f"图：{file_path.stem}"
            else:
                # 降级方案：基于文件名推断
                screenshot_info["description"] = self._infer_from_filename(file_path.name)
                screenshot_info["caption"] = f"图：{file_path.stem}"

            screenshot_data.append(screenshot_info)

        return screenshot_data

    def _analyze_screenshot_with_vision(self, image_path: str) -> str:
        """
        使用中转API的Vision功能分析截图（带重试机制）

        Args:
            image_path: 图片路径

        Returns:
            图片描述
        """
        max_retries = 3
        retry_delay = 2  # 秒

        for attempt in range(max_retries):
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

                # 调用中转API
                response = self.vision_client.chat.completions.create(
                    model="gpt-4-vision-preview",
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:{media_type};base64,{image_data}"
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": """请分析这张实验截图，描述以下内容：
1. 截图展示的是什么界面或工具（如IDA Pro、终端、代码编辑器等）
2. 截图中的关键信息（如函数名、地址、命令输出、错误信息等）
3. 这张截图在实验中的作用（如验证漏洞、展示分析结果等）

要求：
- 简洁专业，150字以内
- 突出关键技术细节
- 适合作为实验报告的图片说明"""
                                }
                            ]
                        }
                    ],
                    max_tokens=500,
                    temperature=0.3
                )

                # 检查响应格式
                if isinstance(response, str):
                    description = response
                elif hasattr(response, 'choices') and len(response.choices) > 0:
                    description = response.choices[0].message.content.strip()
                else:
                    logger.warning(f"未知的响应格式: {type(response)}")
                    return self._infer_from_filename(Path(image_path).name)

                logger.info(f"截图分析成功: {Path(image_path).name}")
                return description

            except Exception as e:
                error_msg = str(e)

                # 检查是否是速率限制错误
                if '429' in error_msg or 'rate' in error_msg.lower():
                    if attempt < max_retries - 1:
                        wait_time = retry_delay * (attempt + 1)
                        logger.warning(f"API速率限制，等待{wait_time}秒后重试... (尝试 {attempt + 1}/{max_retries})")
                        time.sleep(wait_time)
                        continue

                logger.error(f"截图分析失败 (尝试 {attempt + 1}/{max_retries}): {e}")

                # 最后一次尝试失败，使用降级方案
                if attempt == max_retries - 1:
                    logger.info(f"使用降级方案: 文件名推断")
                    return self._infer_from_filename(Path(image_path).name)

        # 不应该到达这里，但以防万一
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
