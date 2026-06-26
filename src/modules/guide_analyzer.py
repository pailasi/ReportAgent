"""
Module 2: 实验指导书理解器
负责理解实验指导书的内容，这是理解"实验是什么"的唯一来源
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
import docx
import PyPDF2
import pdfplumber
from openai import OpenAI

from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL
from src.utils.logger import setup_logger

logger = setup_logger("GuideAnalyzer")


class GuideAnalyzer:
    """实验指导书理解器（使用DeepSeek API）"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or DEEPSEEK_API_KEY
        self.base_url = base_url or DEEPSEEK_BASE_URL
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        else:
            self.client = None
            logger.warning("未配置DeepSeek API Key，将使用规则提取模式")

        self.guide_path: Optional[str] = None
        self.guide_content: str = ""
        self.analysis_result: Dict[str, Any] = {}

    def analyze(self, guide_path: str) -> Dict[str, Any]:
        """
        分析实验指导书

        Args:
            guide_path: 指导书文件路径（支持.docx和.pdf）

        Returns:
            实验信息结构化数据
        """
        self.guide_path = guide_path
        file_ext = Path(guide_path).suffix.lower()

        logger.info(f"开始分析实验指导书: {guide_path}")

        # 1. 提取文本内容
        if file_ext == ".docx":
            self.guide_content = self._extract_docx_content()
        elif file_ext == ".pdf":
            self.guide_content = self._extract_pdf_content()
        else:
            raise ValueError(f"不支持的指导书格式: {file_ext}")

        logger.info(f"提取文本内容完成，共 {len(self.guide_content)} 字符")

        # 2. 理解内容
        if self.client:
            self.analysis_result = self._analyze_with_ai()
        else:
            self.analysis_result = self._analyze_with_rules()

        logger.info("实验指导书分析完成")
        return self.analysis_result

    def _extract_docx_content(self) -> str:
        """从docx提取文本内容"""
        doc = docx.Document(self.guide_path)
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        return "\n".join(paragraphs)

    def _extract_pdf_content(self) -> str:
        """从pdf提取文本内容"""
        text_content = []
        with pdfplumber.open(self.guide_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    text_content.append(text)
        return "\n".join(text_content)

    def _analyze_with_ai(self) -> Dict[str, Any]:
        """使用AI理解指导书内容"""
        logger.info("使用AI分析实验指导书")

        prompt = f"""请分析以下实验指导书的内容，提取关键信息。

实验指导书内容：
{self.guide_content}

请按照以下JSON格式返回分析结果：
{{
    "experiment_name": "实验名称",
    "objectives": ["目的1", "目的2", ...],
    "principles": "实验原理的详细说明",
    "steps": ["步骤1", "步骤2", ...],
    "requirements": ["要求1", "要求2", ...],
    "expected_results": "预期结果描述",
    "environment": "实验环境要求（如有）",
    "key_concepts": ["关键概念1", "关键概念2", ...]
}}

注意：
1. objectives应该提取所有的实验目的
2. principles应该完整保留原理部分的说明
3. steps应该按顺序提取实验步骤
4. requirements提取对实验的要求（如提交内容、注意事项等）
5. 如果某个字段在指导书中找不到，设为null或空列表
"""

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "你是一个专业的实验指导书分析助手，擅长提取和结构化实验信息。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=4000,
                temperature=0.3
            )

            result_text = response.choices[0].message.content

            # 尝试解析JSON
            import json
            # 提取JSON部分（可能被markdown包裹）
            if "```json" in result_text:
                json_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                json_text = result_text.split("```")[1].split("```")[0].strip()
            else:
                json_text = result_text

            result = json.loads(json_text)

            # 添加原始内容
            result["raw_content"] = self.guide_content

            return result

        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            logger.info("降级使用规则提取")
            return self._analyze_with_rules()

    def _analyze_with_rules(self) -> Dict[str, Any]:
        """使用规则提取指导书内容（无AI时的降级方案）"""
        logger.info("使用规则分析实验指导书")

        result = {
            "experiment_name": self._extract_experiment_name(),
            "objectives": self._extract_section("实验目的", "目的"),
            "principles": self._extract_section_text("实验原理", "原理"),
            "steps": self._extract_section("实验步骤", "步骤", "实验内容"),
            "requirements": self._extract_section("实验要求", "要求", "注意事项"),
            "expected_results": self._extract_section_text("预期结果", "实验结果"),
            "environment": self._extract_section_text("实验环境", "环境"),
            "key_concepts": [],
            "raw_content": self.guide_content,
        }

        return result

    def _extract_experiment_name(self) -> str:
        """提取实验名称"""
        lines = self.guide_content.split("\n")
        for line in lines[:10]:  # 通常在前几行
            line = line.strip()
            if "实验" in line and len(line) < 50:
                return line
        return "未知实验"

    def _extract_section(self, *keywords) -> List[str]:
        """提取列表型章节内容"""
        lines = self.guide_content.split("\n")
        items = []
        in_section = False

        for line in lines:
            line = line.strip()

            # 检查是否进入目标章节
            if any(keyword in line for keyword in keywords):
                in_section = True
                continue

            # 如果遇到新章节，停止
            if in_section and any(
                marker in line for marker in ["实验", "一、", "二、", "三、", "四、", "五、"]
            ) and line.endswith(("：", ":")):
                break

            # 提取列表项
            if in_section and line:
                # 移除序号标记
                line = line.lstrip("1234567890.、）) ")
                if line:
                    items.append(line)

        return items

    def _extract_section_text(self, *keywords) -> str:
        """提取文本型章节内容"""
        lines = self.guide_content.split("\n")
        content = []
        in_section = False

        for line in lines:
            line = line.strip()

            # 检查是否进入目标章节
            if any(keyword in line for keyword in keywords):
                in_section = True
                continue

            # 如果遇到新章节，停止
            if in_section and any(
                marker in line for marker in ["实验", "一、", "二、", "三、", "四、", "五、"]
            ) and line.endswith(("：", ":")):
                break

            # 收集内容
            if in_section and line:
                content.append(line)

        return "\n".join(content)

    def get_section_content(self, section_name: str) -> Any:
        """获取特定章节的内容"""
        key_map = {
            "实验目的": "objectives",
            "实验原理": "principles",
            "实验步骤": "steps",
            "实验要求": "requirements",
            "预期结果": "expected_results",
            "实验环境": "environment",
        }

        for key, value in key_map.items():
            if key in section_name:
                return self.analysis_result.get(value)

        return None

    def get_full_content(self) -> str:
        """获取完整的指导书内容"""
        return self.guide_content
