"""
正确的报告渲染器 - 替换模板中的"注释"占位符
改进版：使用智能内容匹配
"""
from typing import Dict, List, Any
from pathlib import Path
import docx
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
import shutil

from src.config import OUTPUT_DIR
from src.utils.logger import setup_logger
from src.modules.content_matcher import ContentMatcher

logger = setup_logger("ReportRenderer")


class ReportRenderer:
    """报告渲染器 - 替换模板中的注释占位符（改进版）"""

    def __init__(self):
        self.output_dir = OUTPUT_DIR
        self.output_dir.mkdir(exist_ok=True)
        self.content_matcher = ContentMatcher()
        self.match_stats = {
            'total': 0,
            'exact': 0,
            'fuzzy': 0,
            'fallback': 0
        }

    def render(
        self,
        template_schema: Dict[str, Any],
        generated_content: Dict[str, Any],
        output_name: str = "实验报告.docx"
    ) -> str:
        """渲染最终报告"""
        logger.info("开始渲染报告")

        template_path = template_schema.get("template_path")

        if template_path and Path(template_path).suffix.lower() == ".docx":
            output_path = self._render_from_template(
                template_path,
                template_schema,
                generated_content,
                output_name
            )
        else:
            output_path = self._render_new_document(
                template_schema,
                generated_content,
                output_name
            )

        logger.info(f"报告渲染完成: {output_path}")
        return output_path

    def _render_from_template(
        self,
        template_path: str,
        template_schema: Dict[str, Any],
        generated_content: Dict[str, Any],
        output_name: str
    ) -> str:
        """从模板渲染 - 关键：替换'注释'样式的占位符"""
        logger.info("使用模板渲染，替换注释占位符")

        # 复制模板
        output_path = self.output_dir / output_name
        shutil.copy(template_path, output_path)

        # 打开文档
        doc = Document(str(output_path))

        # 遍历所有段落，找到"注释"样式的占位符并替换
        paragraphs_to_process = []

        for i, para in enumerate(doc.paragraphs):
            if para.style.name == '注释':
                # 这是一个占位符，需要被替换
                # 找到它前面的标题
                heading_text = self._find_previous_heading(doc, i)
                if heading_text:
                    paragraphs_to_process.append({
                        'index': i,
                        'heading': heading_text,
                        'placeholder': para
                    })

        logger.info(f"找到 {len(paragraphs_to_process)} 个需要填充的位置")

        # 替换每个占位符
        for item in paragraphs_to_process:
            heading = item['heading']
            placeholder = item['placeholder']
            self.match_stats['total'] += 1

            # 使用智能匹配器获取对应的内容
            content = self.content_matcher.match_content(heading, generated_content)

            if content:
                # 获取匹配置信度
                matched_key = self._find_content_key(content, generated_content)
                confidence, match_type = self.content_matcher.get_match_confidence(
                    heading, matched_key or heading
                )

                logger.info(f"填充: {heading[:30]} (匹配: {confidence:.2f}, {match_type})")

                # 更新统计
                if match_type == 'exact':
                    self.match_stats['exact'] += 1
                elif confidence > 0.5:
                    self.match_stats['fuzzy'] += 1
                else:
                    self.match_stats['fallback'] += 1

                self._replace_placeholder(placeholder, content)
            else:
                logger.warning(f"无内容: {heading[:30]}")
                self.match_stats['fallback'] += 1
                self._replace_placeholder(placeholder, None)

        # 保存
        doc.save(str(output_path))

        # 打印匹配统计
        self._print_match_stats()

        logger.info(f"文档保存完成: {output_path}")

        return str(output_path)

    def _find_content_key(self, content: Dict, generated_content: Dict) -> str:
        """找到内容对应的键名"""
        for key, val in generated_content.items():
            if val == content:
                return key
        return ""

    def _print_match_stats(self):
        """打印匹配统计信息"""
        total = self.match_stats['total']
        if total == 0:
            return

        exact = self.match_stats['exact']
        fuzzy = self.match_stats['fuzzy']
        fallback = self.match_stats['fallback']

        logger.info("=" * 60)
        logger.info("内容匹配统计:")
        logger.info(f"  总章节数: {total}")
        logger.info(f"  精确匹配: {exact} ({exact/total*100:.1f}%)")
        logger.info(f"  模糊匹配: {fuzzy} ({fuzzy/total*100:.1f}%)")
        logger.info(f"  降级填充: {fallback} ({fallback/total*100:.1f}%)")
        logger.info(f"  覆盖率: {(exact+fuzzy)/total*100:.1f}%")
        logger.info("=" * 60)

    def _find_previous_heading(self, doc: Document, current_idx: int) -> str:
        """找到指定位置前面的标题"""
        for i in range(current_idx - 1, -1, -1):
            para = doc.paragraphs[i]
            if para.style.name.startswith('Heading'):
                return para.text.strip()
        return ""

    def _replace_placeholder(self, placeholder_para, content: Dict):
        """替换占位符段落的内容"""
        # 如果没有内容，保留占位符或使用通用提示
        if not content:
            placeholder_para.text = "（请根据实验情况补充此部分内容）"
            placeholder_para.style = 'Normal'
            return

        content_type = content.get("type", "text")

        # 清空占位符段落
        placeholder_para.clear()

        if content_type == "text" or content_type == "text_with_flowchart":
            # 文本内容
            text = content.get("content", "")
            if text:
                # 将文本设置为段落内容
                placeholder_para.text = text
                # 恢复正常样式
                placeholder_para.style = 'Normal'
            else:
                placeholder_para.text = "（请根据实验情况补充此部分内容）"
                placeholder_para.style = 'Normal'

        elif content_type == "code":
            # 代码内容 - 放在占位符位置
            code_blocks = content.get("code_blocks", [])
            if code_blocks:
                # 第一个代码块放在当前段落
                first_code = code_blocks[0]
                placeholder_para.text = f"文件: {first_code['file_name']}\n{first_code['content']}"
                placeholder_para.style = 'Normal'
            else:
                placeholder_para.text = "（请补充代码）"
                placeholder_para.style = 'Normal'

        elif content_type == "images_with_description":
            # 图片 - 需要在段落中插入
            items = content.get("items", [])
            if items:
                # 第一张图片的说明
                first_item = items[0]
                desc = first_item.get("description", "") or first_item.get("caption", "")
                if desc:
                    placeholder_para.text = desc
                    placeholder_para.style = 'Normal'
                else:
                    placeholder_para.text = "（见下图）"
                    placeholder_para.style = 'Normal'
            else:
                placeholder_para.text = "（请补充截图）"
                placeholder_para.style = 'Normal'

        else:
            # 其他类型
            text = content.get("content", "")
            if text:
                placeholder_para.text = text
                placeholder_para.style = 'Normal'
            else:
                placeholder_para.text = "（请根据实验情况补充此部分内容）"
                placeholder_para.style = 'Normal'

    def _get_matching_content(self, heading_text: str, generated_content: Dict) -> Dict:
        """根据标题文本查找匹配的内容"""
        # 清理标题文本（去掉分数、空格等）
        clean_heading = heading_text.split()[0] if heading_text else ""

        # 尝试精确匹配
        for key, value in generated_content.items():
            if clean_heading in key or key in clean_heading:
                return value
            # 尝试匹配章节名称的关键词
            if any(keyword in clean_heading for keyword in ['IDA', '缓冲', '栈', '模拟', 'Flag', '提权', '文档']):
                if any(keyword in key for keyword in ['IDA', '缓冲', '栈', '模拟', 'Flag', '提权', '文档']):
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
                text = content.get("content", "")
                for line in text.split("\n"):
                    if line.strip():
                        doc.add_paragraph(line)

        output_path = self.output_dir / output_name
        doc.save(str(output_path))
        return str(output_path)
