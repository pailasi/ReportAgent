"""
主入口文件 - 增强版（图像模块完整集成）
整合所有模块，提供完整的报告生成流程
"""
import argparse
from pathlib import Path
from typing import List, Optional
from docx import Document

from src.modules import (
    TemplateParser,
    GuideAnalyzer,
    MaterialOrganizer,
    ContentGenerator,
    ImageProcessor,
    ReportRenderer
)
# 新增模块
from src.modules.image_analyzer import ImageAnalyzer
from src.modules.image_matcher import ImageMatcher
from src.modules.diagram_generator import DiagramGenerator
from src.modules.image_inserter import ImageInserter

from src.utils import scan_folder, setup_logger
from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, IMAGE_API_KEY, IMAGE_API_BASE_URL

logger = setup_logger("Main")


class ReportAgent:
    """实验报告生成Agent（完整版 - 包含图像处理）"""

    def __init__(
        self,
        deepseek_api_key: Optional[str] = None,
        deepseek_base_url: Optional[str] = None,
        image_api_key: Optional[str] = None,
        image_api_base_url: Optional[str] = None,
        enable_image_insertion: bool = True,
        enable_diagram_generation: bool = True
    ):
        self.deepseek_api_key = deepseek_api_key or DEEPSEEK_API_KEY
        self.deepseek_base_url = deepseek_base_url or DEEPSEEK_BASE_URL
        self.image_api_key = image_api_key or IMAGE_API_KEY
        self.image_api_base_url = image_api_base_url or IMAGE_API_BASE_URL

        self.enable_image_insertion = enable_image_insertion
        self.enable_diagram_generation = enable_diagram_generation

        # 初始化所有模块
        self.template_parser = TemplateParser()
        self.guide_analyzer = GuideAnalyzer(self.deepseek_api_key, self.deepseek_base_url)
        self.material_organizer = MaterialOrganizer(self.image_api_key, self.image_api_base_url)
        self.content_generator = ContentGenerator(self.deepseek_api_key, self.deepseek_base_url)
        self.image_processor = ImageProcessor()
        self.report_renderer = ReportRenderer()

        # 新增模块
        self.image_analyzer = ImageAnalyzer(self.image_api_key, self.image_api_base_url)
        self.image_matcher = ImageMatcher()
        self.diagram_generator = DiagramGenerator()
        self.image_inserter = ImageInserter()

    def generate_report(
        self,
        template_path: str,
        guide_path: str,
        code_files: List[str],
        screenshots: List[str],
        output_name: str = "实验报告.docx"
    ) -> str:
        """
        生成实验报告（完整版）

        Args:
            template_path: 模板文件路径
            guide_path: 指导书文件路径
            code_files: 代码文件列表
            screenshots: 截图文件列表
            output_name: 输出文件名

        Returns:
            生成的报告文件路径
        """
        logger.info("=" * 60)
        logger.info("开始生成实验报告（完整版 - 含图像处理）")
        logger.info("=" * 60)

        # Step 1: 解析模板
        logger.info("\n[1/7] 解析实验报告模板...")
        template_schema = self.template_parser.parse(template_path)
        logger.info(f"识别到 {len(template_schema.get('sections', []))} 个章节")

        # Step 2: 理解指导书
        logger.info("\n[2/7] 分析实验指导书...")
        guide_analysis = self.guide_analyzer.analyze(guide_path)
        logger.info(f"实验名称: {guide_analysis.get('experiment_name', '未知')}")
        logger.info(f"实验目的: {len(guide_analysis.get('objectives', []))} 项")
        logger.info(f"实验步骤: {len(guide_analysis.get('steps', []))} 个")

        # Step 3: 分析截图（新增）
        logger.info("\n[3/7] 分析实验截图...")
        analyzed_images = []
        if screenshots and self.enable_image_insertion:
            analyzed_images = self.image_analyzer.batch_analyze(screenshots)
            logger.info(f"分析完成: {len(analyzed_images)} 张截图")

            # 显示分类结果
            categories = {}
            for img in analyzed_images:
                cat = img['category']
                categories[cat] = categories.get(cat, 0) + 1
            logger.info(f"分类统计: {categories}")
        else:
            logger.info("跳过截图分析")

        # Step 4: 匹配图片到章节（新增）
        logger.info("\n[4/7] 匹配图片到章节...")
        section_images = {}
        if analyzed_images and self.enable_image_insertion:
            section_images = self.image_matcher.match_to_sections(
                analyzed_images,
                template_schema.get('sections', [])
            )

            # 生成匹配报告
            match_report = self.image_matcher.generate_match_report(
                section_images,
                analyzed_images
            )
            logger.info("\n" + match_report)
        else:
            logger.info("跳过图片匹配")

        # Step 5: 生成图表（新增）
        logger.info("\n[5/7] 生成实验图表...")
        generated_diagrams = {}
        if self.enable_diagram_generation:
            # 判断实验类型
            exp_name = guide_analysis.get('experiment_name', '').lower()
            exp_type = 'buffer_overflow' if '溢出' in exp_name or '栈' in exp_name else 'general'

            generated_diagrams = self.diagram_generator.generate_all_diagrams(
                guide_analysis,
                exp_type
            )

            if generated_diagrams:
                logger.info(f"生成了 {len(generated_diagrams)} 个图表:")
                for diag_type, path in generated_diagrams.items():
                    logger.info(f"  - {diag_type}: {Path(path).name}")

                # 将生成的图表添加到section_images
                for diag_type, path in generated_diagrams.items():
                    diagram_info = {
                        'image_path': path,
                        'file_name': Path(path).name,
                        'category': diag_type,
                        'suggested_caption': self._get_diagram_caption(diag_type),
                        'description': f'自动生成的{diag_type}',
                        'confidence': 1.0,
                        'keywords': []
                    }

                    # 添加到合适的章节
                    target_section = self._find_diagram_section(diag_type, template_schema)
                    if target_section:
                        if target_section not in section_images:
                            section_images[target_section] = []
                        section_images[target_section].append(diagram_info)
            else:
                logger.info("未生成图表")
        else:
            logger.info("跳过图表生成")

        # Step 6: 生成文字内容
        logger.info("\n[6/7] 生成报告文字内容...")

        # 整理素材（包含代码）
        materials = self.material_organizer.organize(code_files, screenshots)

        # 生成内容
        generated_content = self.content_generator.generate(
            template_schema,
            guide_analysis,
            materials
        )
        logger.info(f"生成内容: {len(generated_content)} 个章节")

        # Step 7: 渲染最终报告
        logger.info("\n[7/7] 渲染最终报告...")

        # 先生成基础报告（文字）
        temp_output_path = self.report_renderer.render(
            template_path,
            generated_content,
            output_name
        )
        logger.info(f"文字内容渲染完成")

        # 插入图片
        if section_images and self.enable_image_insertion:
            logger.info("开始插入图片...")

            # 生成插入报告
            insert_report = self.image_inserter.generate_image_insertion_report(section_images)
            logger.info("\n" + insert_report)

            # 打开文档并插入图片
            doc = Document(temp_output_path)
            doc = self.image_inserter.insert_images(
                doc,
                section_images,
                method='direct'  # 使用直接插入方式
            )

            # 保存
            doc.save(temp_output_path)
            logger.info("图片插入完成")

        logger.info(f"\n报告生成完成: {temp_output_path}")
        return temp_output_path

    def _get_diagram_caption(self, diagram_type: str) -> str:
        """获取图表的图注"""
        captions = {
            'flowchart': '图: 实验流程图',
            'stack_layout': '图: 栈内存布局示意图',
            'memory_layout': '图: 内存布局示意图'
        }
        return captions.get(diagram_type, f'图: {diagram_type}')

    def _find_diagram_section(self, diagram_type: str, template_schema: dict) -> Optional[str]:
        """为图表找到合适的章节"""
        sections = template_schema.get('sections', [])

        # 章节映射
        type_section_map = {
            'flowchart': ['流程', '步骤', '过程'],
            'stack_layout': ['栈', '示意图', '原理', '布局'],
            'memory_layout': ['内存', '布局', '结构']
        }

        keywords = type_section_map.get(diagram_type, [])

        for section in sections:
            section_name = section['name']
            if any(kw in section_name for kw in keywords):
                return section_name

        return None

    def generate_from_folder(self, folder_path: str, output_name: str = "实验报告.docx") -> str:
        """从文件夹生成报告（保持向后兼容）"""
        folder = Path(folder_path)

        # 扫描文件
        template_files = list(folder.glob("*.docx"))
        guide_files = list(folder.glob("*.pdf"))
        code_files = list(folder.glob("*.py")) + list(folder.glob("*.c")) + list(folder.glob("*.cpp"))
        screenshots = list(folder.glob("*.png")) + list(folder.glob("*.jpg"))

        if not template_files:
            raise FileNotFoundError("未找到模板文件（.docx）")
        if not guide_files:
            raise FileNotFoundError("未找到指导书文件（.pdf）")

        return self.generate_report(
            str(template_files[0]),
            str(guide_files[0]),
            [str(f) for f in code_files],
            [str(f) for f in screenshots],
            output_name
        )


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="实验报告自动生成系统（增强版 - 含图像处理）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 基本用法
  python main.py --template template.docx --guide guide.pdf --screenshots *.png

  # 禁用图片插入
  python main.py --template template.docx --guide guide.pdf --no-image-insertion

  # 只生成文字，不插入图片和图表
  python main.py --template template.docx --guide guide.pdf --text-only
        """
    )

    # 输入文件
    parser.add_argument("--input-folder", type=str, help="输入文件夹路径（包含所有素材）")
    parser.add_argument("--template", type=str, help="模板文件路径")
    parser.add_argument("--guide", type=str, help="指导书文件路径")
    parser.add_argument("--code", nargs="+", type=str, help="代码文件路径")
    parser.add_argument("--screenshots", nargs="+", type=str, help="截图文件路径")

    # 输出
    parser.add_argument("--output", type=str, default="实验报告.docx", help="输出文件名")

    # API配置
    parser.add_argument("--deepseek-api-key", type=str, help="DeepSeek API Key")
    parser.add_argument("--deepseek-base-url", type=str, help="DeepSeek API Base URL")
    parser.add_argument("--image-api-key", type=str, help="图像API Key")
    parser.add_argument("--image-api-base-url", type=str, help="图像API Base URL")

    # 功能开关
    parser.add_argument("--no-image-insertion", action="store_true", help="禁用图片插入")
    parser.add_argument("--no-diagram-generation", action="store_true", help="禁用图表生成")
    parser.add_argument("--text-only", action="store_true", help="只生成文字（禁用所有图像功能）")

    args = parser.parse_args()

    # 功能控制
    enable_images = not args.no_image_insertion and not args.text_only
    enable_diagrams = not args.no_diagram_generation and not args.text_only

    # 创建Agent
    agent = ReportAgent(
        deepseek_api_key=args.deepseek_api_key,
        deepseek_base_url=args.deepseek_base_url,
        image_api_key=args.image_api_key,
        image_api_base_url=args.image_api_base_url,
        enable_image_insertion=enable_images,
        enable_diagram_generation=enable_diagrams
    )

    try:
        if args.input_folder:
            output_path = agent.generate_from_folder(
                folder_path=args.input_folder,
                output_name=args.output
            )
        elif args.template and args.guide:
            code_files = args.code or []
            screenshots = args.screenshots or []

            output_path = agent.generate_report(
                template_path=args.template,
                guide_path=args.guide,
                code_files=code_files,
                screenshots=screenshots,
                output_name=args.output
            )
        else:
            parser.print_help()
            print("\n错误: 请指定 --input-folder 或 (--template 和 --guide)")
            return 1

        print(f"\n成功！报告已生成: {output_path}")
        return 0

    except Exception as e:
        logger.error(f"生成报告失败: {e}", exc_info=True)
        print(f"\n错误: {e}")
        return 1


if __name__ == "__main__":
    exit(main())
