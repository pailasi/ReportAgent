"""
图像分析器 - 增强版
负责分析截图内容、分类、提取关键词、生成图注建议
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
import base64
from openai import OpenAI

from src.config import IMAGE_API_KEY, IMAGE_API_BASE_URL
from src.utils.logger import setup_logger

logger = setup_logger("ImageAnalyzer")


class ImageAnalyzer:
    """图像分析器 - 理解截图内容"""

    # 截图分类定义
    CATEGORIES = {
        'ida_load': {
            'keywords': ['IDA', 'load', 'open', '加载', 'file', 'processor'],
            'description': 'IDA Pro加载固件界面'
        },
        'ida_analysis': {
            'keywords': ['IDA', 'function', 'disassembly', '反汇编', 'address', 'code'],
            'description': 'IDA Pro分析界面'
        },
        'buffer_overflow': {
            'keywords': ['overflow', 'buffer', 'vuln', '溢出', 'strcpy', 'gets'],
            'description': '缓冲区溢出相关'
        },
        'stack_layout': {
            'keywords': ['stack', 'memory', 'layout', '栈', 'ebp', 'esp'],
            'description': '栈布局'
        },
        'qemu_exec': {
            'keywords': ['QEMU', 'qemu', 'execution', '执行', 'run', 'simulate'],
            'description': 'QEMU模拟执行'
        },
        'flag_result': {
            'keywords': ['flag', 'Flag', 'FLAG', 'success', '成功', 'result'],
            'description': 'Flag结果'
        },
        'terminal': {
            'keywords': ['terminal', 'command', '终端', '命令', 'bash', 'shell'],
            'description': '终端命令'
        },
        'code': {
            'keywords': ['code', 'source', '代码', 'function', 'def', 'int'],
            'description': '代码片段'
        },
        'general': {
            'keywords': [],
            'description': '通用截图'
        }
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or IMAGE_API_KEY
        self.base_url = base_url or IMAGE_API_BASE_URL

        if self.api_key:
            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        else:
            self.client = None
            logger.warning("未配置图像API，将使用基础分析")

    def analyze(self, image_path: str) -> Dict[str, Any]:
        """
        分析截图

        Args:
            image_path: 图片路径

        Returns:
            {
                "description": "IDA Pro加载固件的界面...",
                "category": "ida_load",
                "confidence": 0.9,
                "keywords": ["IDA", "load", "ARM"],
                "suggested_caption": "图1-1: IDA Pro加载固件界面",
                "image_path": "/path/to/image",
                "file_name": "task1-1.png"
            }
        """
        logger.info(f"分析截图: {Path(image_path).name}")

        # 获取基本信息
        file_name = Path(image_path).name

        # 尝试使用Vision API分析
        description = self._vision_analyze(image_path)

        # 分类
        category, confidence = self._classify(description, file_name)

        # 提取关键词
        keywords = self._extract_keywords(description, category)

        # 生成图注建议
        caption = self._generate_caption(category, description, file_name)

        result = {
            "description": description,
            "category": category,
            "confidence": confidence,
            "keywords": keywords,
            "suggested_caption": caption,
            "image_path": image_path,
            "file_name": file_name
        }

        logger.info(f"  分类: {category} (置信度: {confidence:.2f})")
        return result

    def _vision_analyze(self, image_path: str) -> str:
        """使用Vision API分析截图"""
        if not self.client:
            return self._filename_inference(Path(image_path).name)

        try:
            with open(image_path, "rb") as f:
                image_data = base64.b64encode(f.read()).decode('utf-8')

            image_ext = Path(image_path).suffix.lower()
            media_type = {
                '.png': 'image/png',
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg'
            }.get(image_ext, 'image/png')

            response = self.client.chat.completions.create(
                model="gpt-4-vision-preview",
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{media_type};base64,{image_data}"}
                        },
                        {
                            "type": "text",
                            "text": """分析这张实验截图，简要描述（100字以内）：
1. 这是什么工具/界面
2. 关键信息（函数名、地址、命令等）
3. 在实验中的作用"""
                        }
                    ]
                }],
                max_tokens=300,
                temperature=0.3
            )

            if hasattr(response, 'choices'):
                return response.choices[0].message.content.strip()
            return self._filename_inference(Path(image_path).name)

        except Exception as e:
            logger.warning(f"Vision API分析失败: {e}")
            return self._filename_inference(Path(image_path).name)

    def _filename_inference(self, filename: str) -> str:
        """基于文件名推断（降级方案）"""
        filename_lower = filename.lower()

        patterns = {
            'ida': 'IDA Pro界面截图',
            'load': 'IDA加载固件的界面',
            'task1-1': 'IDA加载固件界面',
            'task1-2': '缓冲区溢出函数和Flag函数分析',
            'qemu': 'QEMU模拟执行截图',
            'flag': '获取Flag的结果截图',
            'stack': '栈布局示意图',
            'terminal': '终端命令执行截图',
        }

        for pattern, desc in patterns.items():
            if pattern in filename_lower:
                return desc

        return "实验过程截图"

    def _classify(self, description: str, filename: str) -> tuple:
        """
        分类截图

        Returns:
            (category, confidence)
        """
        desc_lower = description.lower()
        file_lower = filename.lower()

        # 分数记录
        scores = {}

        for category, info in self.CATEGORIES.items():
            score = 0
            matched_keywords = []

            # 检查描述中的关键词
            for keyword in info['keywords']:
                if keyword.lower() in desc_lower:
                    score += 2  # 描述匹配权重更高
                    matched_keywords.append(keyword)

            # 检查文件名中的关键词
            for keyword in info['keywords']:
                if keyword.lower() in file_lower:
                    score += 1
                    matched_keywords.append(keyword)

            if score > 0:
                scores[category] = score

        # 找到最高分
        if scores:
            best_category = max(scores, key=scores.get)
            max_score = scores[best_category]

            # 计算置信度
            total_keywords = len(self.CATEGORIES[best_category]['keywords'])
            confidence = min(max_score / (total_keywords * 2), 1.0) if total_keywords > 0 else 0.5

            return best_category, confidence

        return 'general', 0.3

    def _extract_keywords(self, description: str, category: str) -> List[str]:
        """提取关键词"""
        keywords = []

        # 添加类别关键词
        if category in self.CATEGORIES:
            category_keywords = self.CATEGORIES[category]['keywords']
            for kw in category_keywords:
                if kw in description or kw.lower() in description.lower():
                    keywords.append(kw)

        # 提取常见技术词汇
        tech_terms = [
            'IDA', 'QEMU', 'Flag', 'buffer', 'overflow', 'stack',
            'function', 'address', 'memory', 'register', 'ARM',
            'shellcode', 'exploit', 'vulnerability'
        ]

        for term in tech_terms:
            if term in description:
                keywords.append(term)

        return list(set(keywords))[:10]  # 去重，最多10个

    def _generate_caption(self, category: str, description: str, filename: str) -> str:
        """生成图注建议"""
        # 从文件名提取编号
        import re
        match = re.search(r'task(\d+)-(\d+)', filename.lower())

        if match:
            task_num = match.group(1)
            img_num = match.group(2)
            prefix = f"图{task_num}-{img_num}"
        else:
            prefix = "图"

        # 生成标题
        if category in self.CATEGORIES:
            title = self.CATEGORIES[category]['description']
        else:
            # 从描述中提取主题
            if 'IDA' in description:
                title = 'IDA分析界面'
            elif 'QEMU' in description:
                title = 'QEMU执行结果'
            elif 'Flag' in description:
                title = 'Flag获取结果'
            else:
                title = '实验截图'

        return f"{prefix}: {title}"

    def batch_analyze(self, image_paths: List[str]) -> List[Dict[str, Any]]:
        """
        批量分析图片

        Args:
            image_paths: 图片路径列表

        Returns:
            分析结果列表
        """
        results = []

        for i, path in enumerate(image_paths):
            logger.info(f"分析进度: {i+1}/{len(image_paths)}")

            # 避免速率限制
            if i > 0:
                import time
                time.sleep(2)

            result = self.analyze(path)
            results.append(result)

        logger.info(f"批量分析完成: {len(results)}张图片")
        return results
