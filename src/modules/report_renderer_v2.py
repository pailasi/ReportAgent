"""
改进版报告渲染器 - 使用替换标记的方式
"""
from typing import Dict, List, Any
from pathlib import Path
import docx
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import shutil
import re

from src.config import OUTPUT_DIR
from src.utils.logger import setup_logger

logger = setup_logger("ReportRenderer")


class ReportRenderer:
    """报告渲染器 - 使用查找替换方式填充模板"""

    def __init__(self):
        self.output_dir = OUTPUT_DIR
        self.output_dir.mkdir(exist_ok=True)

    def render(
        self,
        template_schema: Dict[str, Any],
        generated_content: Dict[str, Any],
        output_name: str = "实验报告.docx"
    ) -> str:
        """
        渲染最终报告
        策略：使用占位符替换的方式，而不是插入
        """
        logger.info("开始渲染报告")

        template_path = template_schema.get("template_path")

        if template_path and Path(template_path).suffix.lower() == ".docx":
            # 使用新的基于替换的方法
            output_path = self._render_by_replacement(
                template_path,
                template_schema,
                generated_content,
                output_name
            )
        else:
            # 创建新文档
            output_path = self._render_new_document(
                template_schema,
                generated_content,
                output_name
            )

        logger.info(f"报告渲染完成: {output_path}")
        return output_path

    def _render_by_replacement(
        self,
        template_path: str,
        template_schema: Dict[str, Any],
        generated_content: Dict[str, Any],
        output_name: str
    ) -> str:
        """使用查找替换方式渲染"""
        logger.info("使用占位符替换方式渲染")

        # 复制模板
        output_path = self.output_dir / output_name
        shutil.copy(template_path, output_path)

        # 打开文档
        doc = Document(str(output_path))

        # 为每个章节准备内容文本
        sections = template_schema.get("sections", [])

        for section in sections:
            section_name = section["name"]
            content = self._get_matching_content(section_name, generated_content)

            if not content:
                continue

            # 获取文本内容
            text_content = self._extract_text_from_content(content)

            # 在文档中查找章节标题，并在其后添加内容
            self._append_after_heading(doc, section_name, text_content, content)

        # 保存
        doc.save(str(output_path))
        logger.info(f"文档保存完成: {output_path}")

        return str(output_path)

    def _append_after_heading(self, doc: Document, heading_text: str, text_content: str, full_content: Dict):
        """在指定标题后追加内容"""
        found = False
        insert_index = -1

        # 查找标题
        for idx, para in enumerate(doc.paragraphs):
            if heading_text in para.text:
                found = True
                insert_index = idx
                break

        if not found:
            logger.warning(f"未找到标题: {heading_text}")
            return

        # 检查标题后是否已有内容（灰色的模板说明文字）
        # 如果有，先清除
        next_idx = insert_index + 1
        if next_idx < len(doc.paragraphs):
            next_para = doc.paragraphs[next_idx]
            # 如果下一段落是空的或是灰色说明文字，清除它
            if not next_para.text.strip() or self._is_template_placeholder(next_para):
                # 清空该段落
                next_para.text = ""

        # 在标题后插入内容
        self._insert_content_after_paragraph(doc, insert_index, text_content, full_content)

    def _is_template_placeholder(self, para) -> bool:
        """判断段落是否是模板占位符（通常是灰色文字）"""
        for run in para.runs:
            if run.font.color and run.font.color.rgb:
                # 检查是否是灰色
                rgb = run.font.color.rgb
                if rgb[0] == rgb[1] == rgb[2] and rgb[0] > 100:  # 灰色
                    return True
        return False

    def _insert_content_after_paragraph(self, doc: Document, para_idx: int, text_content: str, full_content: Dict):
        """在指定段落后插入内容"""
        # 根据content类型决定如何插入
        content_type = full_content.get("type", "text")

        if content_type == "text":
            # 插入纯文本
            for line in text_content.split("\n"):
                if line.strip():
                    p = doc.add_paragraph(line)

        elif content_type == "code":
            # 插入代码
            code_blocks = full_content.get("code_blocks", [])
            for cb in code_blocks:
                doc.add_paragraph(f"文件: {cb['file_name']}").runs[0].bold = True
                code_p = doc.add_paragraph(cb['content'])

        elif content_type == "text_with_flowchart":
            # 插入文本和流程图
            for line in text_content.split("\n"):
                if line.strip():
                    doc.add_paragraph(line)

            # 生成并插入流程图
            if full_content.get("flowchart_needed") and full_content.get("flowchart_data"):
                self._insert_flowchart(doc, full_content["flowchart_data"])

        elif content_type == "images_with_description":
            # 插入图片
            items = full_content.get("items", [])
            for item in items:
                self._insert_image(doc, item)

    def _insert_flowchart(self, doc: Document, steps: List[str]):
        """插入流程图"""
        from src.modules.image_processor import ImageProcessor
        processor = ImageProcessor()
        flowchart_path = processor.generate_flowchart(steps)

        if flowchart_path and Path(flowchart_path).exists():
            try:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run()
                run.add_picture(flowchart_path, width=Inches(5))

                caption = doc.add_paragraph("图：实验流程图")
                caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
            except Exception as e:
                logger.error(f"插入流程图失败: {e}")

    def _insert_image(self, doc: Document, item: Dict):
        """插入单张图片"""
        image_path = item.get("image_path")
        if not image_path or not Path(image_path).exists():
            return

        try:
            from src.modules.image_processor import ImageProcessor
            processor = ImageProcessor()
            resized_path = processor.resize_image_for_document(image_path)

            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run()
            run.add_picture(resized_path, width=Inches(5))

            caption = doc.add_paragraph(item.get("caption", ""))
            caption.alignment = WD_ALIGN_PARAGRAPH.CENTER

            if item.get("description"):
                doc.add_paragraph(item["description"])

        except Exception as e:
            logger.error(f"插入图片失败: {e}")

    def _extract_text_from_content(self, content: Dict) -> str:
        """从内容字典中提取文本"""
        if content.get("type") == "text" or content.get("type") == "text_with_flowchart":
            return content.get("content", "")
        return ""

    def _get_matching_content(self, section_name: str, generated_content: Dict) -> Dict:
        """获取匹配的内容"""
        # 精确匹配
        if section_name in generated_content:
            return generated_content[section_name]

        # 模糊匹配
        for key, value in generated_content.items():
            if section_name in key or key in section_name:
                return value

        return None

    def _render_new_document(self, template_schema: Dict, generated_content: Dict, output_name: str) -> str:
        """创建新文档（降级方案）"""
        logger.info("创建新文档")
        doc = Document()

        sections = template_schema.get("sections", [])
        for section in sections:
            doc.add_heading(section["name"], level=section.get("level", 1))
            content = self._get_matching_content(section["name"], generated_content)
            if content:
                text = self._extract_text_from_content(content)
                for line in text.split("\n"):
                    if line.strip():
                        doc.add_paragraph(line)

        output_path = self.output_dir / output_name
        doc.save(str(output_path))
        return str(output_path)
