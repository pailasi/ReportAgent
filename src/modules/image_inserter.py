"""
图片插入器
负责在Word文档中插入图片和图注
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

from src.utils.logger import setup_logger

logger = setup_logger("ImageInserter")


class ImageInserter:
    """图片插入器"""

    def __init__(self):
        self.default_width = Inches(5.5)  # 默认图片宽度
        self.caption_style = 'Caption'  # 图注样式

    def insert_images(
        self,
        doc: Document,
        section_images: Dict[str, List[Dict]],
        method: str = 'placeholder'
    ) -> Document:
        """
        在文档中插入图片

        Args:
            doc: Word文档对象
            section_images: {章节名: [图片列表]}
            method: 插入方法 ('placeholder' 或 'direct')

        Returns:
            修改后的文档
        """
        logger.info(f"开始插入图片（方法: {method}）")

        if method == 'placeholder':
            return self._insert_by_placeholder(doc, section_images)
        else:
            return self._insert_directly(doc, section_images)

    def _insert_by_placeholder(
        self,
        doc: Document,
        section_images: Dict[str, List[Dict]]
    ) -> Document:
        """
        方法A: 通过占位符插入

        查找文档中的占位符（如 [IMAGE_PLACEHOLDER: xxx]）并替换为实际图片
        """
        logger.info("使用占位符方式插入图片")

        paragraphs_to_process = []

        # 查找所有占位符
        for i, para in enumerate(doc.paragraphs):
            text = para.text
            if '[IMAGE_PLACEHOLDER:' in text or '[图片占位符:' in text:
                paragraphs_to_process.append((i, para, text))

        logger.info(f"找到 {len(paragraphs_to_process)} 个占位符")

        # 替换占位符
        for i, para, text in paragraphs_to_process:
            # 提取图注
            caption = self._extract_caption_from_placeholder(text)

            # 查找对应的图片
            image = self._find_image_by_caption(caption, section_images)

            if image:
                # 替换为图片
                self._replace_paragraph_with_image(para, image)
                logger.info(f"  插入图片: {image['file_name']}")
            else:
                logger.warning(f"  未找到图片: {caption}")

        return doc

    def _insert_directly(
        self,
        doc: Document,
        section_images: Dict[str, List[Dict]]
    ) -> Document:
        """
        方法B: 直接插入

        在章节标题后直接插入图片
        """
        logger.info("使用直接插入方式")

        total_inserted = 0

        for section_name, images in section_images.items():
            logger.info(f"处理章节: {section_name}")

            # 查找章节位置
            section_para = self._find_section_paragraph(doc, section_name)

            if not section_para:
                logger.warning(f"  未找到章节段落: {section_name}")
                continue

            # 获取插入位置
            section_index = self._get_paragraph_index(doc, section_para)
            insert_position = section_index + 1

            # 查找该章节是否已有内容段落
            # 如果有，在内容后插入；如果没有，在标题后插入
            content_para = self._find_next_content_paragraph(doc, section_index)
            if content_para:
                content_index = self._get_paragraph_index(doc, content_para)
                insert_position = content_index + 1

            # 插入图片
            for i, image in enumerate(images):
                try:
                    # 实际插入位置
                    pos = insert_position + i * 2  # 每张图占2个段落（图片+图注）

                    self._insert_single_image(doc, pos, image)
                    total_inserted += 1

                except Exception as e:
                    logger.error(f"  插入图片失败 {image['file_name']}: {e}")

        logger.info(f"共插入 {total_inserted} 张图片")
        return doc

    def _insert_single_image(
        self,
        doc: Document,
        position: int,
        image: Dict
    ):
        """
        插入单张图片

        Args:
            doc: 文档对象
            position: 插入位置（段落索引）
            image: 图片信息
        """
        image_path = image['image_path']
        caption = image['suggested_caption']

        # 在指定位置插入新段落
        if position >= len(doc.paragraphs):
            # 在末尾添加
            img_para = doc.add_paragraph()
        else:
            # 在指定位置插入
            img_para = doc.paragraphs[position]._element
            img_para = img_para.addprevious(doc.add_paragraph()._element)
            img_para = [p for p in doc.paragraphs if p._element == img_para][0]

        # 添加图片
        run = img_para.add_run()

        # 检查图片文件是否存在
        if not Path(image_path).exists():
            logger.warning(f"图片文件不存在: {image_path}")
            img_para.add_run(f"[图片缺失: {Path(image_path).name}]")
            return

        try:
            run.add_picture(image_path, width=self.default_width)
        except Exception as e:
            logger.error(f"添加图片失败 {image_path}: {e}")
            img_para.add_run(f"[图片加载失败: {Path(image_path).name}]")
            return

        # 居中对齐
        img_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # 插入图注
        caption_para = doc.add_paragraph()
        caption_run = caption_para.add_run(caption)
        caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # 设置图注样式
        try:
            caption_para.style = self.caption_style
        except:
            # 如果没有Caption样式，手动设置
            caption_run.font.size = Pt(10)
            caption_run.font.name = '宋体'

    def _replace_paragraph_with_image(self, para, image: Dict):
        """替换段落为图片"""
        # 清空段落
        para.clear()

        # 添加图片
        run = para.add_run()

        if Path(image['image_path']).exists():
            try:
                run.add_picture(image['image_path'], width=self.default_width)
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER

                # 在下一段添加图注
                # 注意：这里需要在文档中插入新段落
                # 简化处理：添加到当前段落后
                caption_run = para.add_run('\n' + image['suggested_caption'])
                caption_run.font.size = Pt(10)

            except Exception as e:
                logger.error(f"图片插入失败: {e}")
                para.add_run(f"[图片加载失败: {image['file_name']}]")
        else:
            para.add_run(f"[图片不存在: {image['file_name']}]")

    def _find_section_paragraph(self, doc: Document, section_name: str):
        """查找章节段落"""
        for para in doc.paragraphs:
            # 检查是否是标题样式
            if para.style.name in ['Heading 1', 'Heading 2', 'Heading 3']:
                # 检查文本是否匹配
                if section_name in para.text or self._similar_text(section_name, para.text):
                    return para
        return None

    def _similar_text(self, text1: str, text2: str, threshold: float = 0.6) -> bool:
        """判断两个文本是否相似"""
        # 移除标点和空格
        import re
        clean1 = re.sub(r'[^\w]', '', text1)
        clean2 = re.sub(r'[^\w]', '', text2)

        # 简单的相似度计算
        if clean1 in clean2 or clean2 in clean1:
            return True

        # 计算共同字符比例
        common = sum(1 for c in clean1 if c in clean2)
        similarity = common / max(len(clean1), len(clean2)) if clean1 and clean2 else 0

        return similarity >= threshold

    def _find_next_content_paragraph(self, doc: Document, start_index: int):
        """查找下一个内容段落（非标题）"""
        for i in range(start_index + 1, len(doc.paragraphs)):
            para = doc.paragraphs[i]

            # 跳过标题
            if para.style.name in ['Heading 1', 'Heading 2', 'Heading 3']:
                return None

            # 跳过空段落
            if not para.text.strip():
                continue

            # 找到内容段落
            if para.style.name == 'Normal':
                return para

        return None

    def _get_paragraph_index(self, doc: Document, para) -> int:
        """获取段落在文档中的索引"""
        for i, p in enumerate(doc.paragraphs):
            if p == para:
                return i
        return -1

    def _extract_caption_from_placeholder(self, placeholder_text: str) -> str:
        """从占位符文本中提取图注"""
        import re

        # 匹配 [IMAGE_PLACEHOLDER: xxx] 或 [图片占位符: xxx]
        match = re.search(r'\[(?:IMAGE_PLACEHOLDER|图片占位符):\s*(.+?)\]', placeholder_text)

        if match:
            return match.group(1).strip()

        return ""

    def _find_image_by_caption(
        self,
        caption: str,
        section_images: Dict[str, List[Dict]]
    ) -> Optional[Dict]:
        """根据图注查找图片"""
        for images in section_images.values():
            for img in images:
                if caption in img['suggested_caption'] or img['suggested_caption'] in caption:
                    return img

                # 也检查文件名
                if caption in img['file_name']:
                    return img

        return None

    def create_placeholder_content(self, images: List[Dict]) -> str:
        """
        创建占位符内容（供ContentGenerator使用）

        Args:
            images: 图片列表

        Returns:
            包含占位符的文本
        """
        if not images:
            return ""

        placeholders = []
        for img in images:
            placeholder = f"\n\n[IMAGE_PLACEHOLDER: {img['suggested_caption']}]\n\n"
            placeholders.append(placeholder)

        return "".join(placeholders)

    def generate_image_insertion_report(
        self,
        section_images: Dict[str, List[Dict]]
    ) -> str:
        """
        生成图片插入报告

        Returns:
            报告文本
        """
        report = []
        report.append("=" * 60)
        report.append("图片插入报告")
        report.append("=" * 60)
        report.append("")

        total_images = sum(len(imgs) for imgs in section_images.values())
        report.append(f"待插入图片总数: {total_images}")
        report.append(f"涉及章节数: {len(section_images)}")
        report.append("")

        report.append("插入详情:")
        report.append("-" * 60)

        for section_name, images in section_images.items():
            report.append(f"\n【{section_name}】")
            report.append(f"  图片数: {len(images)}")

            for i, img in enumerate(images, 1):
                report.append(f"  {i}. {img['file_name']}")
                report.append(f"     图注: {img['suggested_caption']}")
                report.append(f"     位置: 章节内容后")

        report.append("")
        report.append("=" * 60)

        return "\n".join(report)
