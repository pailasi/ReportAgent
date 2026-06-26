"""
主入口文件
整合所有模块，提供完整的报告生成流程
"""
import argparse
from pathlib import Path
from typing import List, Optional

from src.modules import (
    TemplateParser,
    GuideAnalyzer,
    MaterialOrganizer,
    ContentGenerator,
    ImageProcessor,
    ReportRenderer
)
from src.utils import scan_folder, setup_logger
from src.config import ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

logger = setup_logger("Main")


class ReportAgent:
    """实验报告生成Agent（Claude用于图像，DeepSeek用于文本）"""

    def __init__(
        self,
        claude_api_key: Optional[str] = None,
        claude_base_url: Optional[str] = None,
        deepseek_api_key: Optional[str] = None,
        deepseek_base_url: Optional[str] = None
    ):
        self.claude_api_key = claude_api_key or ANTHROPIC_API_KEY
        self.claude_base_url = claude_base_url or ANTHROPIC_BASE_URL
        self.deepseek_api_key = deepseek_api_key or DEEPSEEK_API_KEY
        self.deepseek_base_url = deepseek_base_url or DEEPSEEK_BASE_URL

        # 初始化所有模块
        self.template_parser = TemplateParser()
        self.guide_analyzer = GuideAnalyzer(self.deepseek_api_key, self.deepseek_base_url)
        self.material_organizer = MaterialOrganizer(self.claude_api_key, self.claude_base_url)  # 使用Claude Vision
        self.content_generator = ContentGenerator(self.deepseek_api_key, self.deepseek_base_url)
        self.image_processor = ImageProcessor()
        self.report_renderer = ReportRenderer()

    def generate_report(
        self,
        template_path: str,
        guide_path: str,
        code_files: List[str],
        screenshots: List[str],
        output_name: str = "实验报告.docx"
    ) -> str:
        """
        生成实验报告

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
        logger.info("开始生成实验报告")
        logger.info("=" * 60)

        # Step 1: 解析模板
        logger.info("\n[1/5] 解析实验报告模板...")
        template_schema = self.template_parser.parse(template_path)
        logger.info(f"✓ 识别到 {len(template_schema.get('sections', []))} 个章节")

        # Step 2: 理解指导书
        logger.info("\n[2/5] 分析实验指导书...")
        guide_analysis = self.guide_analyzer.analyze(guide_path)
        logger.info(f"✓ 实验名称: {guide_analysis.get('experiment_name', '未知')}")
        logger.info(f"✓ 实验目的: {len(guide_analysis.get('objectives', []))} 项")
        logger.info(f"✓ 实验步骤: {len(guide_analysis.get('steps', []))} 个")

        # Step 3: 整理素材
        logger.info("\n[3/5] 整理实验素材...")
        materials = self.material_organizer.organize(code_files, screenshots)
        logger.info(f"✓ 代码文件: {len(materials.get('codes', []))} 个")
        logger.info(f"✓ 实验截图: {len(materials.get('screenshots', []))} 张")

        # Step 4: 生成内容
        logger.info("\n[4/5] 生成报告内容...")
        generated_content = self.content_generator.generate(
            template_schema,
            guide_analysis,
            materials
        )
        logger.info(f"✓ 生成内容: {len(generated_content)} 个章节")

        # Step 5: 渲染报告
        logger.info("\n[5/5] 渲染最终报告...")
        output_path = self.report_renderer.render(
            template_schema,
            generated_content,
            output_name
        )
        logger.info(f"✓ 报告生成完成: {output_path}")

        logger.info("\n" + "=" * 60)
        logger.info("实验报告生成成功！")
        logger.info("=" * 60)

        return output_path

    def generate_from_folder(self, folder_path: str, output_name: str = "实验报告.docx") -> str:
        """
        从文件夹自动识别文件并生成报告

        Args:
            folder_path: 包含所有材料的文件夹
            output_name: 输出文件名

        Returns:
            生成的报告文件路径
        """
        logger.info(f"扫描文件夹: {folder_path}")

        # 自动分类文件
        files = scan_folder(folder_path)

        # 验证必要文件
        if not files["templates"]:
            raise ValueError("未找到模板文件（文件名应包含'模板'或'template'）")

        if not files["guides"]:
            raise ValueError("未找到指导书文件（文件名应包含'指导'或'guide'）")

        logger.info(f"识别到文件:")
        logger.info(f"  模板: {len(files['templates'])} 个")
        logger.info(f"  指导书: {len(files['guides'])} 个")
        logger.info(f"  代码: {len(files['codes'])} 个")
        logger.info(f"  截图: {len(files['screenshots'])} 张")

        # 使用第一个模板和指导书
        template_path = files["templates"][0]
        guide_path = files["guides"][0]

        return self.generate_report(
            template_path=template_path,
            guide_path=guide_path,
            code_files=files["codes"],
            screenshots=files["screenshots"],
            output_name=output_name
        )


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description="实验报告自动生成系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 方式1: 指定文件夹（自动识别文件）
  python main.py --input-folder ./experiment_materials

  # 方式2: 分别指定文件
  python main.py \\
    --template ./template.docx \\
    --guide ./guide.pdf \\
    --code ./code.py \\
    --screenshots ./screenshot1.png ./screenshot2.png

  # 指定输出文件名
  python main.py --input-folder ./materials --output 我的报告.docx
        """
    )

    # 输入方式1: 文件夹
    parser.add_argument(
        "--input-folder",
        type=str,
        help="包含所有实验材料的文件夹路径"
    )

    # 输入方式2: 分别指定
    parser.add_argument("--template", type=str, help="实验报告模板文件路径")
    parser.add_argument("--guide", type=str, help="实验指导书文件路径")
    parser.add_argument("--code", type=str, nargs="+", help="实验代码文件路径（可多个）")
    parser.add_argument("--screenshots", type=str, nargs="+", help="实验截图文件路径（可多个）")

    # 输出选项
    parser.add_argument(
        "--output",
        type=str,
        default="实验报告.docx",
        help="输出文件名（默认: 实验报告.docx）"
    )

    # API配置
    parser.add_argument("--claude-api-key", type=str, help="Claude API Key（用于图像理解，可选）")
    parser.add_argument("--claude-base-url", type=str, help="Claude API Base URL（支持中转API，可选）")
    parser.add_argument("--deepseek-api-key", type=str, help="DeepSeek API Key（用于文本生成，可选）")
    parser.add_argument("--deepseek-base-url", type=str, help="DeepSeek API Base URL（可选）")

    args = parser.parse_args()

    # 创建Agent
    agent = ReportAgent(
        claude_api_key=args.claude_api_key,
        claude_base_url=args.claude_base_url,
        deepseek_api_key=args.deepseek_api_key,
        deepseek_base_url=args.deepseek_base_url
    )

    try:
        if args.input_folder:
            # 方式1: 从文件夹生成
            output_path = agent.generate_from_folder(
                folder_path=args.input_folder,
                output_name=args.output
            )
        elif args.template and args.guide:
            # 方式2: 分别指定文件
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

        print(f"\n✓ 成功！报告已生成: {output_path}")
        return 0

    except Exception as e:
        logger.error(f"生成报告失败: {e}", exc_info=True)
        print(f"\n✗ 错误: {e}")
        return 1


if __name__ == "__main__":
    exit(main())
