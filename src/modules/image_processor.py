"""
Module 5: 图像处理器
负责处理截图和生成流程图
"""
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import io

from src.config import TEMP_DIR
from src.utils.logger import setup_logger

logger = setup_logger("ImageProcessor")


class ImageProcessor:
    """图像处理器"""

    def __init__(self):
        self.temp_dir = TEMP_DIR
        self.temp_dir.mkdir(exist_ok=True)

    def process_screenshot(
        self,
        image_path: str,
        crop_area: Optional[Tuple[int, int, int, int]] = None,
        add_caption: bool = True,
        caption_text: str = ""
    ) -> str:
        """
        处理截图

        Args:
            image_path: 原始截图路径
            crop_area: 裁剪区域 (left, top, right, bottom)
            add_caption: 是否添加标注
            caption_text: 标注文字

        Returns:
            处理后的图片路径
        """
        logger.info(f"处理截图: {image_path}")

        try:
            img = Image.open(image_path)

            # 裁剪
            if crop_area:
                img = img.crop(crop_area)

            # 调整大小（如果图片太大）
            max_width = 1200
            if img.width > max_width:
                ratio = max_width / img.width
                new_height = int(img.height * ratio)
                img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

            # 保存处理后的图片
            output_path = self.temp_dir / f"processed_{Path(image_path).name}"
            img.save(output_path, quality=95)

            logger.info(f"截图处理完成: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"截图处理失败: {e}")
            return image_path  # 返回原始路径

    def generate_flowchart(self, steps: List[str], output_name: str = "flowchart.png") -> str:
        """
        根据步骤列表生成流程图

        Args:
            steps: 步骤列表
            output_name: 输出文件名

        Returns:
            流程图图片路径
        """
        logger.info(f"生成流程图，共 {len(steps)} 个步骤")

        if not steps:
            logger.warning("步骤列表为空，无法生成流程图")
            return ""

        try:
            # 使用matplotlib绘制流程图
            fig, ax = plt.subplots(figsize=(8, len(steps) * 1.2 + 1))
            ax.set_xlim(0, 10)
            ax.set_ylim(0, len(steps) + 1)
            ax.axis('off')

            # 绘制每个步骤
            y_position = len(steps)
            box_width = 6
            box_height = 0.8

            for idx, step in enumerate(steps):
                # 绘制方框
                if idx == 0:
                    # 开始节点（圆角矩形）
                    box = FancyBboxPatch(
                        (2, y_position - 0.4),
                        box_width, box_height,
                        boxstyle="round,pad=0.1",
                        edgecolor='black',
                        facecolor='lightgreen',
                        linewidth=2
                    )
                elif idx == len(steps) - 1:
                    # 结束节点（圆角矩形）
                    box = FancyBboxPatch(
                        (2, y_position - 0.4),
                        box_width, box_height,
                        boxstyle="round,pad=0.1",
                        edgecolor='black',
                        facecolor='lightcoral',
                        linewidth=2
                    )
                else:
                    # 普通步骤（矩形）
                    box = FancyBboxPatch(
                        (2, y_position - 0.4),
                        box_width, box_height,
                        boxstyle="round,pad=0.05",
                        edgecolor='black',
                        facecolor='lightblue',
                        linewidth=1.5
                    )

                ax.add_patch(box)

                # 添加步骤文字
                step_text = step if len(step) < 40 else step[:37] + "..."
                ax.text(
                    5, y_position,
                    step_text,
                    ha='center', va='center',
                    fontsize=10,
                    fontproperties='SimHei',  # 使用黑体显示中文
                    wrap=True
                )

                # 绘制箭头（除了最后一个）
                if idx < len(steps) - 1:
                    arrow = FancyArrowPatch(
                        (5, y_position - 0.5),
                        (5, y_position - 1.3),
                        arrowstyle='->,head_width=0.4,head_length=0.4',
                        color='black',
                        linewidth=2
                    )
                    ax.add_patch(arrow)

                y_position -= 1.2

            # 保存图片
            output_path = self.temp_dir / output_name
            plt.tight_layout()
            plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()

            logger.info(f"流程图生成完成: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"流程图生成失败: {e}")
            return ""

    def generate_simple_flowchart(self, steps: List[str], output_name: str = "flowchart.png") -> str:
        """
        生成简单的文本式流程图（降级方案）

        Args:
            steps: 步骤列表
            output_name: 输出文件名

        Returns:
            流程图图片路径
        """
        logger.info("使用简单模式生成流程图")

        try:
            # 创建一个简单的文本流程图
            fig, ax = plt.subplots(figsize=(10, max(6, len(steps) * 0.8)))
            ax.axis('off')

            flowchart_text = "流程图\n\n"
            flowchart_text += "┌─────────────┐\n"
            flowchart_text += "│    开始     │\n"
            flowchart_text += "└─────────────┘\n"
            flowchart_text += "       ↓\n"

            for idx, step in enumerate(steps):
                flowchart_text += "┌─────────────┐\n"
                flowchart_text += f"│ {step[:12]}{'...' if len(step) > 12 else ''} │\n"
                flowchart_text += "└─────────────┘\n"
                if idx < len(steps) - 1:
                    flowchart_text += "       ↓\n"

            flowchart_text += "       ↓\n"
            flowchart_text += "┌─────────────┐\n"
            flowchart_text += "│    结束     │\n"
            flowchart_text += "└─────────────┘\n"

            ax.text(0.5, 0.5, flowchart_text, ha='center', va='center',
                   fontsize=12, family='monospace', transform=ax.transAxes)

            output_path = self.temp_dir / output_name
            plt.savefig(output_path, dpi=100, bbox_inches='tight', facecolor='white')
            plt.close()

            logger.info(f"简单流程图生成完成: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"简单流程图生成失败: {e}")
            return ""

    def resize_image_for_document(
        self,
        image_path: str,
        max_width: int = 600,
        max_height: int = 800
    ) -> str:
        """
        调整图片大小以适应文档

        Args:
            image_path: 图片路径
            max_width: 最大宽度（像素）
            max_height: 最大高度（像素）

        Returns:
            调整后的图片路径
        """
        try:
            img = Image.open(image_path)

            # 计算缩放比例
            width_ratio = max_width / img.width if img.width > max_width else 1
            height_ratio = max_height / img.height if img.height > max_height else 1
            ratio = min(width_ratio, height_ratio)

            if ratio < 1:
                new_width = int(img.width * ratio)
                new_height = int(img.height * ratio)
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

                output_path = self.temp_dir / f"resized_{Path(image_path).name}"
                img.save(output_path, quality=95)
                return str(output_path)

            return image_path

        except Exception as e:
            logger.error(f"图片缩放失败: {e}")
            return image_path

    def create_image_grid(
        self,
        image_paths: List[str],
        grid_cols: int = 2,
        output_name: str = "grid.png"
    ) -> str:
        """
        将多张图片合并为网格（可选功能）

        Args:
            image_paths: 图片路径列表
            grid_cols: 网格列数
            output_name: 输出文件名

        Returns:
            合并后的图片路径
        """
        if not image_paths:
            return ""

        try:
            images = [Image.open(img) for img in image_paths]

            # 计算网格大小
            grid_rows = (len(images) + grid_cols - 1) // grid_cols

            # 找到最大的图片尺寸
            max_width = max(img.width for img in images)
            max_height = max(img.height for img in images)

            # 创建网格画布
            grid_width = max_width * grid_cols
            grid_height = max_height * grid_rows
            grid_image = Image.new('RGB', (grid_width, grid_height), 'white')

            # 粘贴图片
            for idx, img in enumerate(images):
                row = idx // grid_cols
                col = idx % grid_cols
                x = col * max_width
                y = row * max_height
                grid_image.paste(img, (x, y))

            output_path = self.temp_dir / output_name
            grid_image.save(output_path, quality=90)

            logger.info(f"图片网格生成完成: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"图片网格生成失败: {e}")
            return ""
