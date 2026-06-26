"""
章节类型识别和内容生成辅助模块
"""
from typing import Dict, List, Tuple
import re


class SectionAnalyzer:
    """章节分析器 - 识别章节类型和生成针对性内容"""

    def __init__(self):
        # 章节类型关键词映射
        self.type_keywords = {
            'ida_analysis': ['IDA', 'ida', '加载', '逆向', '反汇编', '测试固件'],
            'buffer_overflow': ['缓冲区', '溢出', 'Flag', 'flag', '函数'],
            'stack_analysis': ['栈', '地址', '原理', '示意图', '数字', 'buffer'],
            'execution': ['模拟', '执行', 'QEMU', 'qemu', '运行'],
            'exploit': ['提权', '漏洞', '利用', 'shellcode', '获取'],
            'screenshot': ['截图', '示意图', '打印', '显示'],
            'principle': ['原理', '理论', '机制'],
            'steps': ['步骤', '过程', '方法'],
            'summary': ['总结', '心得', '体会', '收获'],
        }

    def detect_section_type(self, section_name: str) -> str:
        """
        识别章节类型

        Args:
            section_name: 章节名称

        Returns:
            章节类型标识
        """
        section_lower = section_name.lower()

        # 按优先级匹配（更具体的类型优先）
        for type_name, keywords in self.type_keywords.items():
            if any(kw.lower() in section_lower for kw in keywords):
                return type_name

        return 'general'

    def extract_score(self, section_name: str) -> int:
        """提取章节分数"""
        match = re.search(r'(\d+)\s*分', section_name)
        return int(match.group(1)) if match else 0

    def get_prompt_template(
        self,
        section_type: str,
        section_name: str,
        guide_analysis: Dict
    ) -> str:
        """
        获取针对章节类型的Prompt模板

        Args:
            section_type: 章节类型
            section_name: 章节名称
            guide_analysis: 指导书分析结果

        Returns:
            生成内容的Prompt
        """
        experiment_name = guide_analysis.get('experiment_name', '物联网固件攻防实验')
        objectives = guide_analysis.get('objectives', [])
        steps = guide_analysis.get('steps', [])

        templates = {
            'ida_analysis': f"""
请为实验报告生成以下章节的内容：

【章节】{section_name}

【实验背景】{experiment_name}

【要求生成】
1. 使用IDA Pro打开固件文件的具体步骤
2. 如何选择正确的处理器架构（ARMv7-M/thumb2）
3. 如何设置ROM和RAM段
4. 如何定位main函数和关键函数
5. 使用IDA时的注意事项

【格式要求】
- 以叙述性文字描述，不要分点列举
- 150-250字
- 语言简洁专业，符合实验报告风格
""",

            'buffer_overflow': f"""
请为实验报告生成以下章节的内容：

【章节】{section_name}

【实验目标】{', '.join(objectives[:3])}

【要求生成】
1. 如何在IDA反汇编代码中识别存在缓冲区溢出的函数
2. Flag函数的特征和定位方法（函数名、字符串特征）
3. 函数之间的调用关系分析
4. 需要关注的关键代码段

【格式要求】
- 以叙述性文字描述实验步骤和分析方法
- 150-250字
- 结合实验指导书的要求
""",

            'stack_analysis': f"""
请为实验报告生成以下章节的内容：

【章节】{section_name}

【要求生成】
1. 栈的内存布局结构（高地址到低地址：返回地址、buffer、局部变量）
2. 栈溢出发生的原理和过程
3. 如何通过计算偏移量来覆盖返回地址
4. 栈布局示意图的说明（文字描述）

【格式要求】
- 先解释原理，再说明具体布局
- 150-250字
- 要体现对原理的理解
""",

            'execution': f"""
请为实验报告生成以下章节的内容：

【章节】{section_name}

【实验步骤参考】
{chr(10).join(steps[:4]) if steps else '使用QEMU模拟执行ARM固件'}

【要求生成】
1. QEMU命令及其参数的具体说明
2. 如何构造输入数据（包括偏移量、返回地址、Flag函数地址）
3. 执行后如何验证Flag成功获取
4. 可能遇到的问题和解决方法

【格式要求】
- 描述完整的执行过程
- 150-250字
- 包含命令参数的解释
""",

            'exploit': f"""
请为实验报告生成以下章节的内容：

【章节】{section_name}

【要求生成】
1. 如何查找和确定具有提权功能的函数
2. 函数的地址和名称的获取方法
3. 在构造shellcode时如何使用这些信息
4. 提权函数在漏洞利用中的作用

【格式要求】
- 清晰说明查找和利用步骤
- 150-200字
""",

            'screenshot': f"""
请为实验报告生成以下章节的内容：

【章节】{section_name}

【要求生成】
1. 截图应该展示什么内容（界面、数据、结果等）
2. 如何拍摄/获取这些截图
3. 截图中的关键信息点
4. 截图在实验验证中的作用

【格式要求】
- 说明截图的目的和内容
- 100-150字
- 提示用户实际截图应包含的内容
""",

            'principle': f"""
请为实验报告生成以下章节的内容：

【章节】{section_name}

【实验背景】{experiment_name}

【要求生成】
1. 相关技术的基本原理
2. 在本实验中的应用
3. 原理与实践的结合
4. 理解该原理对完成实验的帮助

【格式要求】
- 从原理到实践的逻辑
- 150-200字
""",

            'steps': f"""
请为实验报告生成以下章节的内容：

【章节】{section_name}

【参考步骤】
{chr(10).join(steps[:5]) if steps else '按照实验指导书完成相关操作'}

【要求生成】
1. 主要操作步骤的概述
2. 每个步骤的目的
3. 步骤之间的逻辑关系
4. 完成后应该达到的效果

【格式要求】
- 以连贯的段落描述，不要简单列举
- 150-250字
""",

            'summary': f"""
请为实验报告生成以下章节的内容：

【章节】{section_name}

【实验名称】{experiment_name}

【实验目标】
{chr(10).join([f'{i+1}. {obj}' for i, obj in enumerate(objectives)])}

【要求生成】
1. 通过本次实验掌握的知识和技能
2. 实验过程中的主要收获
3. 遇到的困难和解决方法
4. 对实验内容的认识和理解

【格式要求】
- 真实反映实验体会
- 200-300字
- 语言符合学生口吻
- 最后留一句"（可补充个人心得体会）"
""",

            'general': f"""
请为实验报告生成以下章节的内容：

【章节】{section_name}

【实验】{experiment_name}

【要求】
根据章节名称，推测该部分应该包含的内容，生成相应的实验描述或说明。
包括：
1. 该环节的目的
2. 主要操作或分析内容
3. 需要注意的要点
4. 预期结果

【格式要求】
- 根据章节名称灵活生成
- 150-200字
- 提示用户根据实际情况补充细节
"""
        }

        return templates.get(section_type, templates['general'])

    def should_generate_content(self, section_name: str) -> bool:
        """判断是否应该为该章节生成内容"""
        # 跳过目录相关章节
        skip_keywords = ['目录', 'toc', '封面', '签名']
        section_lower = section_name.lower()

        return not any(kw in section_lower for kw in skip_keywords)

    def parse_section_hierarchy(self, sections: List[Dict]) -> Dict[str, List[str]]:
        """
        解析章节层级关系

        Returns:
            {parent_section: [child_sections]}
        """
        hierarchy = {}
        current_parent = None

        for section in sections:
            level = section.get('level', 1)
            name = section.get('name', '')

            if level == 1:
                current_parent = name
                hierarchy[current_parent] = []
            elif level == 2 and current_parent:
                hierarchy[current_parent].append(name)

        return hierarchy
