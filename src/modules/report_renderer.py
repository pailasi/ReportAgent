"""
Module 6: 报告渲染器
负责将生成的内容按照模板格式渲染成最终的docx文档
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
import docx
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import shutil

from src.config import OUTPUT_DIR
from src.utils.logger import setup_logger

logger = setup_logger("ReportRenderer")


class ReportRenderer:
    """报告渲染器"""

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

        Args:
            template_schema: 模板结构（来自TemplateParser）
            generated_content: 生成的内容（来自ContentGenerator）
            output_name: 输出文件名

        Returns:
            生成的报告文件路径
        """
        logger.info("开始渲染报告")

        template_path = template_schema.get("template_path")
        template_format = template_schema.get("format")

        if template_format == "docx" and template_path:
            # 使用docx模板
            output_path = self._render_from_docx_template(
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

    def _render_from_docx_template(
        self,
        template_path: str,
        template_schema: Dict[str, Any],
        generated_content: Dict[str, Any],
        output_name: str
    ) -> str:
        """从docx模板渲染（推荐方式）"""
        logger.info("使用docx模板渲染")

        # 复制模板
        output_path = self.output_dir / output_name
        shutil.copy(template_path, output_path)

        # 打开复制的文档
        doc = Document(str(output_path))

        # 遍历段落，查找并填充内容
        sections = template_schema.get("sections", [])

        for section in sections:
            section_name = section["name"]
            logger.info(f"填充章节: {section_name}")

            # 查找该章节在文档中的位置
            section_para_idx = self._find_section_paragraph(doc, section_name)

            if section_para_idx is None:
                logger.warning(f"未找到章节: {section_name}")
                continue

            # 获取该章节的内容
            content = self._get_matching_content(section_name, generated_content)

            if not content:
                logger.warning(f"无内容可填充: {section_name}")
                continue

            # 在章节标题后插入内容
            self._insert_content_after_section(
                doc,
                section_para_idx,
                content
            )

        # 保存文档
        doc.save(str(output_path))
        logger.info(f"文档保存完成: {output_path}")

        return str(output_path)

    def _render_new_document(
        self,
        template_schema: Dict[str, Any],
        generated_content: Dict[str, Any],
        output_name: str
    ) -> str:
        """创建新文档（无模板时使用）"""
        logger.info("创建新文档")

        doc = Document()

        # 设置默认样式
        self._setup_default_styles(doc, template_schema.get("format_rules", {}))

        # 添加标题
        experiment_name = generated_content.get("实验目的", {}).get("content", "")
        if experiment_name:
            doc.add_heading("实验报告", 0)

        # 按章节添加内容
        sections = template_schema.get("sections", [])

        for section in sections:
            section_name = section["name"]
            logger.info(f"添加章节: {section_name}")

            # 添加章节标题
            doc.add_heading(section_name, level=section.get("level", 1))

            # 获取并添加内容
            content = self._get_matching_content(section_name, generated_content)

            if content:
                self._add_content_to_document(doc, content)
            else:
                doc.add_paragraph("（待填充）")

        # 保存文档
        output_path = self.output_dir / output_name
        doc.save(str(output_path))

        logger.info(f"新文档创建完成: {output_path}")
        return str(output_path)

    def _find_section_paragraph(self, doc: Document, section_name: str) -> Optional[int]:
        """查找章节标题所在的段落索引"""
        for idx, para in enumerate(doc.paragraphs):
            if section_name in para.text:
                return idx
        return None

    def _get_matching_content(
        self,
        section_name: str,
        generated_content: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """获取匹配的内容"""
        # 精确匹配
        if section_name in generated_content:
            return generated_content[section_name]

        # 模糊匹配
        for key, value in generated_content.items():
            if section_name in key or key in section_name:
                return value

        return None

    def _insert_content_after_section(
        self,
        doc: Document,
        section_idx: int,
        content: Dict[str, Any]
    ):
        """在章节标题后插入内容"""
        content_type = content.get("type", "text")

        if content_type == "text":
            self._insert_text_content(doc, section_idx, content)
        elif content_type == "code":
            self._insert_code_content(doc, section_idx, content)
        elif content_type == "text_with_flowchart":
            self._insert_text_with_flowchart(doc, section_idx, content)
        elif content_type == "images_with_description":
            self._insert_images_content(doc, section_idx, content)
        else:
            self._insert_text_content(doc, section_idx, content)

    def _insert_text_content(self, doc: Document, section_idx: int, content: Dict[str, Any]):
        """插入文本内容"""
        text = content.get("content", "")

        if not text:
            return

        # 简化方法：直接在文档末尾添加段落（更安全）
        for line in text.split("\n"):
            if line.strip():
                para = doc.add_paragraph(line)
                # 可以在这里设置段落样式
                # para.style = 'Normal'

    def _insert_code_content(self, doc: Document, section_idx: int, content: Dict[str, Any]):
        """插入代码内容"""
        code_blocks = content.get("code_blocks", [])

        if not code_blocks:
            return

        for code_block in code_blocks:
            file_name = code_block.get("file_name", "代码")
            code_content = code_block.get("content", "")

            # 添加文件名
            para = doc.add_paragraph()
            run = para.add_run(f"文件: {file_name}")
            run.bold = True

            # 添加代码（使用等宽字体）
            code_para = doc.add_paragraph(code_content)
            code_para.style.font.name = 'Consolas'
            code_para.style.font.size = Pt(9)

    def _insert_text_with_flowchart(self, doc: Document, section_idx: int, content: Dict[str, Any]):
        """插入文本和流程图"""
        # 先插入文本
        self._insert_text_content(doc, section_idx, content)

        # 如果有流程图，插入流程图
        if content.get("flowchart_needed") and content.get("flowchart_data"):
            from src.modules.image_processor import ImageProcessor

            processor = ImageProcessor()
            flowchart_path = processor.generate_flowchart(content["flowchart_data"])

            if flowchart_path and Path(flowchart_path).exists():
                # 在文本后插入图片
                try:
                    # 找到最后插入的段落
                    para_idx = section_idx + 1
                    while para_idx < len(doc.paragraphs) and doc.paragraphs[para_idx].text:
                        para_idx += 1

                    if para_idx < len(doc.paragraphs):
                        para = doc.paragraphs[para_idx]
                    else:
                        para = doc.add_paragraph()

                    run = para.add_run()
                    run.add_picture(flowchart_path, width=Inches(5))

                    # 添加图片说明
                    caption_para = doc.add_paragraph("图：实验流程图")
                    caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

                except Exception as e:
                    logger.error(f"插入流程图失败: {e}")

    def _insert_images_content(self, doc: Document, section_idx: int, content: Dict[str, Any]):
        """插入图片和描述"""
        items = content.get("items", [])

        if not items:
            return

        for item in items:
            image_path = item.get("image_path")
            caption = item.get("caption", "")
            description = item.get("description", "")

            if not image_path or not Path(image_path).exists():
                continue

            try:
                # 调整图片大小
                from src.modules.image_processor import ImageProcessor
                processor = ImageProcessor()
                resized_path = processor.resize_image_for_document(image_path)

                # 插入图片
                para = doc.add_paragraph()
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = para.add_run()
                run.add_picture(resized_path, width=Inches(5))

                # 插入图片说明
                caption_para = doc.add_paragraph(caption)
                caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

                # 插入描述
                if description:
                    doc.add_paragraph(description)

            except Exception as e:
                logger.error(f"插入图片失败 {image_path}: {e}")

    def _add_content_to_document(self, doc: Document, content: Dict[str, Any]):
        """添加内容到新文档"""
        content_type = content.get("type", "text")

        if content_type == "text":
            text = content.get("content", "")
            for line in text.split("\n"):
                if line.strip():
                    doc.add_paragraph(line)

        elif content_type == "code":
            code_blocks = content.get("code_blocks", [])
            for code_block in code_blocks:
                file_name = code_block.get("file_name", "代码")
                code_content = code_block.get("content", "")

                doc.add_paragraph(f"文件: {file_name}", style='Heading 3')
                para = doc.add_paragraph(code_content)
                para.style.font.name = 'Consolas'
                para.style.font.size = Pt(9)

        elif content_type == "images_with_description":
            items = content.get("items", [])
            for item in items:
                image_path = item.get("image_path")
                caption = item.get("caption", "")

                if image_path and Path(image_path).exists():
                    try:
                        para = doc.add_paragraph()
                        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        run = para.add_run()
                        run.add_picture(image_path, width=Inches(5))

                        caption_para = doc.add_paragraph(caption)
                        caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

                    except Exception as e:
                        logger.error(f"添加图片失败: {e}")

    def _setup_default_styles(self, doc: Document, format_rules: Dict[str, Any]):
        """设置默认样式"""
        # 设置正文样式
        style = doc.styles['Normal']
        font = style.font
        font.name = format_rules.get("default_font", "宋体")
        font.size = Pt(format_rules.get("default_font_size", 12))

        # 设置中文字体
        style.element.rPr.rFonts.set(qn('w:eastAsia'), format_rules.get("default_font", "宋体"))
