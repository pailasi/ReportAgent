"""
Module 4: 内容生成器
负责基于指导书的理解 + 用户的素材，生成各章节内容
"""
from typing import Dict, List, Any, Optional
from openai import OpenAI

from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL
from src.utils.logger import setup_logger

logger = setup_logger("ContentGenerator")


class ContentGenerator:
    """内容生成器（使用DeepSeek API）"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or DEEPSEEK_API_KEY
        self.base_url = base_url or DEEPSEEK_BASE_URL
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        else:
            self.client = None
            logger.warning("未配置DeepSeek API Key，将使用模板填充模式")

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
        生成报告的所有章节内容

        Args:
            template_schema: 模板结构（来自TemplateParser）
            guide_analysis: 指导书分析结果（来自GuideAnalyzer）
            materials: 整理后的素材（来自MaterialOrganizer）

        Returns:
            各章节的内容
        """
        logger.info("开始生成报告内容")

        self.template_schema = template_schema
        self.guide_analysis = guide_analysis
        self.materials = materials

        # 根据模板的章节生成对应内容
        sections = template_schema.get("sections", [])
        self.generated_content = {}

        for section in sections:
            section_name = section["name"]
            logger.info(f"生成章节: {section_name}")

            content = self._generate_section_content(section)
            self.generated_content[section_name] = content

        logger.info("内容生成完成")
        return self.generated_content

    def _generate_section_content(self, section: Dict[str, Any]) -> Dict[str, Any]:
        """生成单个章节的内容"""
        section_name = section["name"]

        # 根据章节名称分发到不同的生成函数
        if "目的" in section_name:
            return self._generate_objectives()
        elif "原理" in section_name:
            return self._generate_principles()
        elif "步骤" in section_name or "内容" in section_name:
            return self._generate_steps()
        elif "代码" in section_name or "程序" in section_name:
            return self._generate_code_section()
        elif "结果" in section_name and "分析" not in section_name:
            return self._generate_results()
        elif "分析" in section_name:
            return self._generate_analysis()
        elif "总结" in section_name or "心得" in section_name:
            return self._generate_summary()
        else:
            return self._generate_generic_section(section_name)

    def _generate_objectives(self) -> Dict[str, Any]:
        """生成实验目的章节"""
        objectives = self.guide_analysis.get("objectives", [])

        if objectives:
            content = "\n".join([f"{i+1}. {obj}" for i, obj in enumerate(objectives)])
        else:
            content = "（请补充实验目的）"

        return {
            "type": "text",
            "content": content,
            "source": "guide",
        }

    def _generate_principles(self) -> Dict[str, Any]:
        """生成实验原理章节"""
        principles = self.guide_analysis.get("principles", "")

        if not principles:
            principles = "（请补充实验原理）"

        return {
            "type": "text",
            "content": principles,
            "source": "guide",
        }

    def _generate_steps(self) -> Dict[str, Any]:
        """生成实验步骤章节"""
        steps = self.guide_analysis.get("steps", [])

        if steps:
            content = "\n".join([f"{i+1}. {step}" for i, step in enumerate(steps)])
        else:
            content = "（请补充实验步骤）"

        return {
            "type": "text_with_flowchart",
            "content": content,
            "flowchart_needed": True,
            "flowchart_data": steps,  # 用于生成流程图
            "source": "guide",
        }

    def _generate_code_section(self) -> Dict[str, Any]:
        """生成实验代码章节"""
        codes = self.materials.get("codes", [])

        if not codes:
            return {
                "type": "code",
                "content": "（无代码文件）",
                "source": "material",
            }

        # 如果有多个代码文件，合并或分别展示
        code_blocks = []
        for code in codes:
            code_blocks.append({
                "file_name": code["file_name"],
                "language": code["language"],
                "content": code["content"],
                "line_count": code["line_count"],
            })

        return {
            "type": "code",
            "code_blocks": code_blocks,
            "source": "material",
        }

    def _generate_results(self) -> Dict[str, Any]:
        """生成运行结果章节"""
        screenshots = self.materials.get("screenshots", [])

        if not screenshots:
            return {
                "type": "text",
                "content": "（无运行结果截图）",
                "source": "material",
            }

        # 组织截图和描述
        result_items = []
        for idx, screenshot in enumerate(screenshots):
            item = {
                "image_path": screenshot["file_path"],
                "caption": screenshot.get("suggested_caption", f"图 {idx+1}"),
                "description": screenshot.get("description", ""),
                "key_info": screenshot.get("key_info", []),
            }
            result_items.append(item)

        return {
            "type": "images_with_description",
            "items": result_items,
            "source": "material",
        }

    def _generate_analysis(self) -> Dict[str, Any]:
        """生成结果分析章节"""
        # 这部分需要基于实际结果进行分析
        screenshots = self.materials.get("screenshots", [])
        expected_results = self.guide_analysis.get("expected_results", "")

        if not self.client:
            # 无AI时提供框架
            return {
                "type": "text",
                "content": "（请根据实验结果进行分析）\n\n分析要点：\n1. 实验结果是否符合预期\n2. 结果的准确性和合理性\n3. 存在的问题和改进方向",
                "source": "template",
                "user_input_required": True,
            }

        # 使用AI生成分析
        try:
            analysis_content = self._ai_generate_analysis(screenshots, expected_results)
            return {
                "type": "text",
                "content": analysis_content,
                "source": "ai_generated",
                "user_review_required": True,  # 建议用户审核
            }
        except Exception as e:
            logger.error(f"AI生成分析失败: {e}")
            return self._generate_analysis()  # 降级到模板模式

    def _generate_summary(self) -> Dict[str, Any]:
        """生成实验总结章节"""
        objectives = self.guide_analysis.get("objectives", [])

        if not self.client:
            # 无AI时提供框架
            summary_template = "通过本次实验，"
            if objectives:
                summary_template += "掌握了" + "、".join(objectives[:2]) + "等内容。"
            summary_template += "\n\n（请补充个人心得体会）"

            return {
                "type": "text",
                "content": summary_template,
                "source": "template",
                "user_input_required": True,
            }

        # 使用AI生成总结框架
        try:
            summary_content = self._ai_generate_summary()
            return {
                "type": "text",
                "content": summary_content,
                "source": "ai_generated",
                "user_review_required": True,
            }
        except Exception as e:
            logger.error(f"AI生成总结失败: {e}")
            return self._generate_summary()

    def _generate_generic_section(self, section_name: str) -> Dict[str, Any]:
        """生成通用章节"""
        return {
            "type": "text",
            "content": f"（请补充{section_name}内容）",
            "source": "template",
        }

    def _ai_generate_analysis(self, screenshots: List[Dict], expected_results: str) -> str:
        """使用DeepSeek生成结果分析"""
        logger.info("使用DeepSeek生成结果分析")

        screenshot_descriptions = []
        for idx, ss in enumerate(screenshots):
            desc = f"截图{idx+1}: {ss.get('description', '无描述')}"
            if ss.get('key_info'):
                desc += f" 关键信息: {', '.join(ss['key_info'])}"
            screenshot_descriptions.append(desc)

        prompt = f"""基于实验结果，生成结果分析。

实验预期结果：
{expected_results or '未提供'}

实际运行结果：
{chr(10).join(screenshot_descriptions)}

请生成结果分析，包括：
1. 实验结果是否符合预期
2. 结果的准确性分析
3. 可能存在的问题或改进方向

要求：
- 基于实际结果进行分析，不要编造数据
- 语言简洁专业
- 200-400字
"""

        response = self.client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "你是一个专业的实验结果分析助手。"},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1500,
            temperature=0.3
        )

        return response.choices[0].message.content

    def _ai_generate_summary(self) -> str:
        """使用DeepSeek生成实验总结"""
        logger.info("使用DeepSeek生成实验总结")

        objectives = self.guide_analysis.get("objectives", [])
        experiment_name = self.guide_analysis.get("experiment_name", "")

        prompt = f"""基于实验信息，生成实验总结。

实验名称：{experiment_name}
实验目的：
{chr(10).join([f"{i+1}. {obj}" for i, obj in enumerate(objectives)])}

请生成实验总结，包括：
1. 通过本次实验掌握的知识和技能
2. 实验过程中的收获
3. 需要改进的地方（可选）

要求：
- 总结要真实，基于实验目的
- 语言简洁，符合学生口吻
- 150-300字
- 留出空间让用户补充个人体会
"""

        response = self.client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "你是一个专业的实验总结撰写助手。"},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1200,
            temperature=0.3
        )

        content = response.choices[0].message.content
        content += "\n\n（可补充个人心得体会）"

        return content

    def get_section_content(self, section_name: str) -> Optional[Dict[str, Any]]:
        """获取指定章节的内容"""
        for key in self.generated_content:
            if section_name in key or key in section_name:
                return self.generated_content[key]
        return None
