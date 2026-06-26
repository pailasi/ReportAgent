"""
Module 4: 内容生成器 - 改进版
负责基于指导书的理解 + 用户的素材，生成各章节内容
支持细粒度章节内容生成
"""
from typing import Dict, List, Any, Optional
from openai import OpenAI

from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL
from src.utils.logger import setup_logger
from src.modules.section_analyzer import SectionAnalyzer

logger = setup_logger("ContentGenerator")


class ContentGenerator:
    """内容生成器（使用DeepSeek API）- 改进版"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or DEEPSEEK_API_KEY
        self.base_url = base_url or DEEPSEEK_BASE_URL
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        else:
            self.client = None
            logger.warning("未配置DeepSeek API Key，将使用模板填充模式")

        self.section_analyzer = SectionAnalyzer()
        self.template_schema: Dict[str, Any] = {}
        self.guide_analysis: Dict[str, Any] = {}
        self.materials: Dict[str, Any] = {}
        self.generated_content: Dict[str, Any] = {}

    def generate(
        self,
        template_schema: Dict[str, Any],
        guide_analysis: Dict[str, Any],
        materials: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        生成报告的所有章节内容 - 细粒度生成

        Args:
            template_schema: 模板结构（来自TemplateParser）
            guide_analysis: 指导书分析结果（来自GuideAnalyzer）
            materials: 整理后的素材（来自MaterialOrganizer）

        Returns:
            各章节的内容
        """
        logger.info("开始生成报告内容（细粒度模式）")

        self.template_schema = template_schema
        self.guide_analysis = guide_analysis
        self.materials = materials

        # 获取所有需要生成内容的章节
        sections = template_schema.get("sections", [])
        self.generated_content = {}

        # 统计信息
        total_sections = len(sections)
        generated_count = 0

        for section in sections:
            section_name = section["name"]

            # 跳过不需要生成内容的章节（如目录）
            if not self.section_analyzer.should_generate_content(section_name):
                logger.info(f"跳过章节: {section_name}")
                continue

            logger.info(f"生成章节: {section_name}")

            try:
                content = self._generate_section_content(section)
                self.generated_content[section_name] = content
                generated_count += 1
            except Exception as e:
                logger.error(f"生成章节失败 {section_name}: {e}")
                # 提供降级内容
                self.generated_content[section_name] = {
                    "type": "text",
                    "content": f"（请根据实验情况补充{section_name}内容）",
                    "source": "fallback"
                }

        logger.info(f"内容生成完成: {generated_count}/{total_sections} 章节")
        return self.generated_content

    def _generate_section_content(self, section: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成单个章节的内容 - 使用智能分析

        Args:
            section: 章节信息

        Returns:
            生成的内容
        """
        section_name = section["name"]
        section_level = section.get("level", 1)

        # 识别章节类型
        section_type = self.section_analyzer.detect_section_type(section_name)
        logger.info(f"  章节类型: {section_type}")

        # 对于一级标题，可能不需要详细内容
        if section_level == 1 and 'Task' in section_name:
            return {
                "type": "text",
                "content": "",  # 一级标题通常只是分组，不需要内容
                "source": "structure"
            }

        # 使用AI生成内容
        if self.client:
            return self._ai_generate_section_content(
                section_name,
                section_type,
                section_level
            )
        else:
            # 无API时的降级方案
            return self._template_generate_section_content(section_name, section_type)

    def _ai_generate_section_content(
        self,
        section_name: str,
        section_type: str,
        section_level: int
    ) -> Dict[str, Any]:
        """
        使用DeepSeek生成章节内容

        Args:
            section_name: 章节名称
            section_type: 章节类型
            section_level: 章节级别

        Returns:
            生成的内容
        """
        # 获取针对性的Prompt
        prompt = self.section_analyzer.get_prompt_template(
            section_type,
            section_name,
            self.guide_analysis
        )

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个专业的实验报告撰写助手。请根据要求生成实验报告章节内容，内容要真实、专业、简洁。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=800,
                temperature=0.3
            )

            content = response.choices[0].message.content.strip()

            # 如果是截图相关章节，返回特殊类型
            if section_type == 'screenshot':
                return {
                    "type": "images_with_description",
                    "content": content,
                    "items": self._get_related_screenshots(section_name),
                    "source": "ai_generated"
                }

            return {
                "type": "text",
                "content": content,
                "source": "ai_generated"
            }

        except Exception as e:
            logger.error(f"AI生成失败: {e}")
            return self._template_generate_section_content(section_name, section_type)

    def _template_generate_section_content(
        self,
        section_name: str,
        section_type: str
    ) -> Dict[str, Any]:
        """
        降级方案：使用模板生成内容

        Args:
            section_name: 章节名称
            section_type: 章节类型

        Returns:
            模板内容
        """
        templates = {
            'ida_analysis': "本部分描述使用IDA Pro分析固件的过程，包括加载固件、选择处理器类型、设置内存段、定位关键函数等步骤。",
            'buffer_overflow': "本部分分析存在缓冲区溢出的函数和Flag函数，说明如何在反汇编代码中识别这些函数，并分析函数调用关系。",
            'stack_analysis': "本部分说明栈的内存布局和溢出原理，包括栈帧结构、返回地址位置、以及如何通过溢出覆盖返回地址。",
            'execution': "本部分描述使用QEMU模拟执行固件的过程，包括命令参数、输入构造、以及如何验证执行结果。",
            'exploit': "本部分说明如何查找和利用提权函数，包括函数地址的获取和在shellcode中的使用。",
            'screenshot': "（请在此处插入相关截图，并添加说明）",
            'summary': "通过本次实验，加深了对物联网设备固件安全的理解，掌握了固件漏洞分析和利用的基本方法。",
        }

        content = templates.get(section_type, f"（请根据实验情况补充{section_name}内容）")

        return {
            "type": "text",
            "content": content,
            "source": "template"
        }

    def _get_related_screenshots(self, section_name: str) -> List[Dict]:
        """
        获取与章节相关的截图

        Args:
            section_name: 章节名称

        Returns:
            相关截图列表
        """
        screenshots = self.materials.get("screenshots", [])

        # 简单匹配：根据章节名称关键词匹配截图
        keywords = []
        if 'IDA' in section_name or '加载' in section_name:
            keywords = ['task1-1', 'ida', 'load']
        elif '缓冲区' in section_name or 'Flag' in section_name:
            keywords = ['task1-2', 'flag', 'buffer']
        elif '栈' in section_name:
            keywords = ['task1-3', 'stack']
        elif '模拟' in section_name or '执行' in section_name:
            keywords = ['task2', 'qemu', 'exec']
        elif '提权' in section_name:
            keywords = ['task3', 'privilege']

        # 匹配截图
        related = []
        for screenshot in screenshots:
            filename = screenshot.get('file_name', '').lower()
            if any(kw in filename for kw in keywords):
                related.append(screenshot)

        return related[:3]  # 最多返回3张

    def _generate_code_section(self) -> Dict[str, Any]:
        """生成代码章节"""
        code_files = self.materials.get("codes", [])

        if not code_files:
            return {
                "type": "text",
                "content": "（请补充实验代码）",
                "source": "template"
            }

        return {
            "type": "code",
            "code_blocks": code_files,
            "source": "material"
        }

    def _generate_flowchart_section(self) -> Dict[str, Any]:
        """生成流程图章节"""
        steps = self.guide_analysis.get("steps", [])

        if not steps:
            return {
                "type": "text",
                "content": "（请补充实验流程）",
                "source": "template"
            }

        return {
            "type": "text_with_flowchart",
            "content": "实验流程如下图所示：",
            "flowchart_needed": True,
            "flowchart_data": steps,
            "source": "guide_derived"
        }
