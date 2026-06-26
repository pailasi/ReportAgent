"""
Module 1: 模板解析器
负责解析实验报告模板的结构和格式要求
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
import docx
from docx.document import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import PyPDF2
import pdfplumber

from src.utils.logger import setup_logger

logger = setup_logger("TemplateParser")


class TemplateParser:
    """模板解析器"""

    def __init__(self):
        self.template_path: Optional[str] = None
        self.document: Optional[Document] = None
        self.schema: Dict[str, Any] = {}

    def parse(self, template_path: str) -> Dict[str, Any]:
        """
        解析模板文件

        Args:
            template_path: 模板文件路径（支持.docx和.pdf）

        Returns:
            模板结构化数据
        """
        self.template_path = template_path
        file_ext = Path(template_path).suffix.lower()

        logger.info(f"开始解析模板: {template_path}")

        if file_ext == ".docx":
            return self._parse_docx()
        elif file_ext == ".pdf":
            return self._parse_pdf()
        else:
            raise ValueError(f"不支持的模板格式: {file_ext}")

    def _parse_docx(self) -> Dict[str, Any]:
        """解析docx格式的模板"""
        self.document = docx.Document(self.template_path)

        # 提取章节结构
        sections = self._extract_sections()

        # 提取样式信息
        styles = self._extract_styles()

        # 提取格式规则
        format_rules = self._extract_format_rules()

        self.schema = {
            "template_path": self.template_path,
            "format": "docx",
            "sections": sections,
            "styles": styles,
            "format_rules": format_rules,
            "has_toc": self._check_toc(),  # 是否有目录
        }

        logger.info(f"解析完成，识别到 {len(sections)} 个章节")
        return self.schema

    def _parse_pdf(self) -> Dict[str, Any]:
        """解析pdf格式的模板（先转文本分析结构）"""
        sections = []
        text_content = []

        with pdfplumber.open(self.template_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    text_content.append(text)

        # 简单的章节识别（基于常见模式）
        full_text = "\n".join(text_content)
        sections = self._identify_sections_from_text(full_text)

        self.schema = {
            "template_path": self.template_path,
            "format": "pdf",
            "sections": sections,
            "styles": {},  # PDF难以提取精确样式
            "format_rules": {},
            "text_content": full_text,
        }

        logger.info(f"PDF解析完成，识别到 {len(sections)} 个章节")
        return self.schema

    def _extract_sections(self) -> List[Dict[str, Any]]:
        """从docx文档提取章节结构"""
        sections = []
        section_keywords = [
            "实验目的", "实验原理", "实验内容", "实验步骤", "实验环境",
            "实验代码", "代码实现", "程序代码", "运行结果", "实验结果",
            "结果分析", "实验分析", "问题分析", "实验总结", "总结",
            "思考题", "实验心得"
        ]

        for idx, para in enumerate(self.document.paragraphs):
            text = para.text.strip()

            # 检查是否是章节标题
            if not text:
                continue

            # 判断是否是章节标题（包含关键词或使用标题样式）
            is_heading = (
                para.style.name.startswith("Heading") or
                any(keyword in text for keyword in section_keywords)
            )

            if is_heading:
                section = {
                    "name": text,
                    "position": idx,
                    "level": self._get_heading_level(para),
                    "style": para.style.name,
                    "placeholder": f"{{{{{text}}}}}",  # 占位符格式
                    "required_content": self._infer_required_content(text),
                }
                sections.append(section)
                logger.debug(f"识别章节: {text}")

        return sections

    def _extract_styles(self) -> Dict[str, Any]:
        """提取文档中的样式信息"""
        styles = {}

        # 提取常用样式
        for style in self.document.styles:
            if style.type == 1:  # 段落样式
                style_info = {
                    "name": style.name,
                    "font_name": None,
                    "font_size": None,
                    "bold": False,
                    "italic": False,
                }

                # 尝试获取字体信息
                if hasattr(style, "font"):
                    if style.font.name:
                        style_info["font_name"] = style.font.name
                    if style.font.size:
                        style_info["font_size"] = style.font.size.pt

                styles[style.name] = style_info

        return styles

    def _extract_format_rules(self) -> Dict[str, Any]:
        """提取格式规则（从第一个段落推断）"""
        rules = {
            "default_font": "宋体",
            "default_font_size": 12,
            "heading_font": "黑体",
            "line_spacing": 1.5,
            "alignment": "left",
        }

        # 从文档的第一个有内容的段落提取默认格式
        for para in self.document.paragraphs:
            if para.text.strip() and para.runs:
                first_run = para.runs[0]
                if first_run.font.name:
                    rules["default_font"] = first_run.font.name
                if first_run.font.size:
                    rules["default_font_size"] = first_run.font.size.pt
                break

        return rules

    def _get_heading_level(self, paragraph) -> int:
        """获取标题级别"""
        style_name = paragraph.style.name
        if "Heading" in style_name:
            try:
                return int(style_name.split()[-1])
            except:
                return 1
        return 1

    def _infer_required_content(self, section_name: str) -> List[str]:
        """根据章节名称推断需要的内容类型"""
        content_map = {
            "实验目的": ["目的描述"],
            "实验原理": ["原理说明", "公式"],
            "实验步骤": ["步骤列表", "流程图"],
            "实验代码": ["代码", "注释"],
            "运行结果": ["截图", "数据", "说明"],
            "结果分析": ["分析文本"],
            "实验总结": ["总结文本"],
        }

        for key, value in content_map.items():
            if key in section_name:
                return value

        return ["文本内容"]

    def _check_toc(self) -> bool:
        """检查是否有目录"""
        for para in self.document.paragraphs:
            if "目录" in para.text or "contents" in para.text.lower():
                return True
        return False

    def _identify_sections_from_text(self, text: str) -> List[Dict[str, Any]]:
        """从纯文本识别章节（用于PDF）"""
        sections = []
        lines = text.split("\n")

        section_keywords = [
            "实验目的", "实验原理", "实验内容", "实验步骤",
            "实验代码", "运行结果", "结果分析", "实验总结"
        ]

        for idx, line in enumerate(lines):
            line = line.strip()
            for keyword in section_keywords:
                if keyword in line and len(line) < 30:  # 标题通常较短
                    sections.append({
                        "name": line,
                        "position": idx,
                        "level": 1,
                        "required_content": self._infer_required_content(line),
                    })
                    break

        return sections

    def get_template_document(self) -> Optional[Document]:
        """获取模板文档对象（仅docx）"""
        return self.document

    def get_section_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """根据名称获取章节信息"""
        for section in self.schema.get("sections", []):
            if name in section["name"] or section["name"] in name:
                return section
        return None
