"""
图表生成器
负责生成流程图、栈布局图等示意图
"""
from typing import Dict, List, Any, Optional
from pathlib import Path
import time

from src.config import TEMP_DIR
from src.utils.logger import setup_logger

logger = setup_logger("DiagramGenerator")


class DiagramGenerator:
    """图表生成器"""

    def __init__(self):
        self.output_dir = TEMP_DIR / "diagrams"
        self.output_dir.mkdir(exist_ok=True)

    def generate_flowchart(self, steps: List[str], title: str = "实验流程图") -> str:
        """
        生成流程图

        Args:
            steps: 步骤列表
            title: 图表标题

        Returns:
            生成的图片路径
        """
        try:
            import graphviz
        except ImportError:
            logger.warning("graphviz未安装，跳过流程图生成")
            return None

        logger.info(f"生成流程图: {len(steps)}个步骤")

        try:
            # 创建有向图
            dot = graphviz.Digraph(comment=title)
            dot.attr(rankdir='TB')  # 从上到下
            dot.attr('node', shape='box', style='rounded,filled', fillcolor='lightblue')

            # 添加节点
            for i, step in enumerate(steps[:10]):  # 最多10个步骤
                # 简化步骤文本
                step_text = self._simplify_text(step, max_length=30)
                dot.node(f'step{i}', step_text)

            # 添加边
            for i in range(len(steps[:10]) - 1):
                dot.edge(f'step{i}', f'step{i+1}')

            # 输出文件
            timestamp = int(time.time())
            output_path = str(self.output_dir / f"flowchart_{timestamp}")

            dot.render(output_path, format='png', cleanup=True)

            result_path = f"{output_path}.png"
            logger.info(f"  流程图已生成: {result_path}")

            return result_path

        except Exception as e:
            logger.error(f"流程图生成失败: {e}")
            return None

    def generate_stack_diagram(
        self,
        buffer_size: int = 64,
        return_address: str = "0x08001234",
        title: str = "栈内存布局示意图"
    ) -> str:
        """
        生成栈布局示意图

        Args:
            buffer_size: 缓冲区大小（字节）
            return_address: 返回地址
            title: 图表标题

        Returns:
            生成的图片路径
        """
        try:
            import matplotlib
            matplotlib.use('Agg')  # 无GUI后端
            import matplotlib.pyplot as plt
            import matplotlib.patches as patches
            from matplotlib import font_manager
        except ImportError:
            logger.warning("matplotlib未安装，跳过栈布局图生成")
            return None

        logger.info("生成栈布局示意图")

        try:
            # 设置中文字体
            plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial']
            plt.rcParams['axes.unicode_minus'] = False

            fig, ax = plt.subplots(figsize=(8, 10))

            # 栈结构（从高地址到低地址）
            stack_items = [
                {
                    'name': '参数区',
                    'value': 'argv, argc',
                    'color': 'lightgray',
                    'height': 0.8
                },
                {
                    'name': '返回地址',
                    'value': return_address,
                    'color': '#ff6b6b',
                    'height': 0.6,
                    'important': True
                },
                {
                    'name': '保存的EBP',
                    'value': '0x...',
                    'color': '#feca57',
                    'height': 0.6
                },
                {
                    'name': f'缓冲区 [{buffer_size} bytes]',
                    'value': 'char buffer[64]',
                    'color': '#48dbfb',
                    'height': 2.0,
                    'overflow': True
                },
                {
                    'name': '局部变量',
                    'value': 'int i, int j',
                    'color': '#1dd1a1',
                    'height': 0.8
                },
            ]

            y = 0
            max_width = 5

            # 绘制栈
            for item in stack_items:
                height = item['height']
                color = item['color']

                # 绘制矩形
                rect = patches.Rectangle(
                    (0, y), max_width, height,
                    linewidth=2,
                    edgecolor='black',
                    facecolor=color,
                    alpha=0.7
                )
                ax.add_patch(rect)

                # 添加文字
                name_text = item['name']
                value_text = item['value']

                # 名称（粗体）
                ax.text(
                    max_width / 2, y + height * 0.6,
                    name_text,
                    ha='center', va='center',
                    fontsize=11,
                    fontweight='bold'
                )

                # 值
                ax.text(
                    max_width / 2, y + height * 0.3,
                    value_text,
                    ha='center', va='center',
                    fontsize=9,
                    color='#333'
                )

                # 重要标记
                if item.get('important'):
                    # 添加箭头和说明
                    ax.annotate(
                        '覆盖目标',
                        xy=(max_width, y + height/2),
                        xytext=(max_width + 1.5, y + height/2),
                        arrowprops=dict(arrowstyle='->', color='red', lw=2),
                        fontsize=10,
                        color='red',
                        fontweight='bold'
                    )

                # 溢出标记
                if item.get('overflow'):
                    ax.annotate(
                        '溢出源',
                        xy=(0, y + height/2),
                        xytext=(-1.5, y + height/2),
                        arrowprops=dict(arrowstyle='->', color='blue', lw=2),
                        fontsize=10,
                        color='blue',
                        fontweight='bold'
                    )

                y += height

            # 地址标注（右侧）
            ax.text(max_width + 0.3, y - 0.2, '低地址', fontsize=9, va='top')
            ax.text(max_width + 0.3, 0.2, '高地址', fontsize=9, va='bottom')

            # 箭头（地址增长方向）
            ax.annotate(
                '',
                xy=(max_width + 0.2, 0.5),
                xytext=(max_width + 0.2, y - 0.5),
                arrowprops=dict(arrowstyle='<-', color='gray', lw=1.5)
            )

            # 设置坐标轴
            ax.set_xlim(-2, max_width + 2.5)
            ax.set_ylim(-0.5, y + 0.5)
            ax.axis('off')

            # 标题
            ax.set_title(title, fontsize=16, fontweight='bold', pad=20)

            # 保存
            timestamp = int(time.time())
            output_path = str(self.output_dir / f"stack_layout_{timestamp}.png")
            plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()

            logger.info(f"  栈布局图已生成: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"栈布局图生成失败: {e}")
            return None

    def generate_memory_layout(
        self,
        segments: List[Dict[str, str]],
        title: str = "内存布局示意图"
    ) -> str:
        """
        生成内存布局示意图

        Args:
            segments: 内存段列表
                [
                    {"name": "Code", "start": "0x08000000", "size": "32KB"},
                    {"name": "Data", "start": "0x20000000", "size": "8KB"},
                    ...
                ]
            title: 图表标题

        Returns:
            生成的图片路径
        """
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            import matplotlib.patches as patches
        except ImportError:
            logger.warning("matplotlib未安装，跳过内存布局图生成")
            return None

        logger.info("生成内存布局示意图")

        try:
            plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial']
            plt.rcParams['axes.unicode_minus'] = False

            fig, ax = plt.subplots(figsize=(8, len(segments) * 1.5))

            colors = ['#3498db', '#2ecc71', '#f39c12', '#e74c3c', '#9b59b6']
            y = 0

            for i, segment in enumerate(segments):
                name = segment['name']
                start = segment['start']
                size = segment['size']
                height = 1.0

                color = colors[i % len(colors)]

                # 绘制段
                rect = patches.Rectangle(
                    (0, y), 6, height,
                    linewidth=2,
                    edgecolor='black',
                    facecolor=color,
                    alpha=0.6
                )
                ax.add_patch(rect)

                # 文字
                ax.text(3, y + height * 0.5, name, ha='center', va='center',
                       fontsize=12, fontweight='bold', color='white')
                ax.text(3, y + height * 0.25, f"{start} | {size}",
                       ha='center', va='center', fontsize=9, color='white')

                y += height

            ax.set_xlim(-1, 7)
            ax.set_ylim(-0.5, y + 0.5)
            ax.axis('off')
            ax.set_title(title, fontsize=16, fontweight='bold', pad=20)

            timestamp = int(time.time())
            output_path = str(self.output_dir / f"memory_layout_{timestamp}.png")
            plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()

            logger.info(f"  内存布局图已生成: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"内存布局图生成失败: {e}")
            return None

    def _simplify_text(self, text: str, max_length: int = 30) -> str:
        """简化文本（用于图表显示）"""
        # 移除序号
        import re
        text = re.sub(r'^\d+[\.、]\s*', '', text)

        # 截断
        if len(text) > max_length:
            text = text[:max_length-3] + '...'

        return text

    def generate_all_diagrams(
        self,
        guide_analysis: Dict[str, Any],
        experiment_type: str = 'buffer_overflow'
    ) -> Dict[str, str]:
        """
        根据实验类型生成所有需要的图表

        Args:
            guide_analysis: 指导书分析结果
            experiment_type: 实验类型

        Returns:
            {图表类型: 图片路径}
        """
        diagrams = {}

        # 流程图（如果有步骤）
        steps = guide_analysis.get('steps', [])
        if steps:
            flowchart_path = self.generate_flowchart(steps)
            if flowchart_path:
                diagrams['flowchart'] = flowchart_path

        # 根据实验类型生成特定图表
        if experiment_type in ['buffer_overflow', 'stack_overflow', '栈溢出']:
            stack_diagram = self.generate_stack_diagram()
            if stack_diagram:
                diagrams['stack_layout'] = stack_diagram

        logger.info(f"共生成 {len(diagrams)} 个图表")
        return diagrams
