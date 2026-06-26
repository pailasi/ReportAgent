"""
智能内容匹配器
用于在模板章节和生成内容之间建立准确的匹配关系
"""
from typing import Dict, List, Optional, Tuple, Any
import re


class ContentMatcher:
    """智能内容匹配器"""

    def __init__(self):
        self.keyword_weights = {
            'high': 3.0,    # 高权重关键词
            'medium': 2.0,  # 中权重关键词
            'low': 1.0,     # 低权重关键词
        }

    def match_content(
        self,
        section_name: str,
        generated_content: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        为章节匹配最合适的内容

        Args:
            section_name: 模板章节名称
            generated_content: 生成的所有内容 {章节名: 内容}

        Returns:
            匹配到的内容，如果没有匹配则返回None
        """
        # 1. 精确匹配
        if section_name in generated_content:
            return generated_content[section_name]

        # 2. 清理后匹配
        clean_section = self._clean_section_name(section_name)
        for key, content in generated_content.items():
            clean_key = self._clean_section_name(key)
            if clean_section == clean_key:
                return content

        # 3. 关键词匹配
        best_match = self._keyword_match(section_name, generated_content)
        if best_match:
            return best_match

        # 4. 类型匹配
        type_match = self._type_match(section_name, generated_content)
        if type_match:
            return type_match

        return None

    def _clean_section_name(self, name: str) -> str:
        """
        清理章节名称，去除分数、序号等

        Args:
            name: 原始章节名称

        Returns:
            清理后的名称
        """
        # 去除分数（如 "5分", "10分"）
        name = re.sub(r'\d+\s*分', '', name)

        # 去除章节号（如 "1.1", "2.3"）
        name = re.sub(r'^\d+\.?\d*\s*', '', name)

        # 去除多余空格
        name = re.sub(r'\s+', ' ', name).strip()

        return name

    def _extract_keywords(self, text: str) -> Dict[str, List[str]]:
        """
        提取关键词并分级

        Args:
            text: 文本

        Returns:
            分级的关键词 {级别: [关键词列表]}
        """
        keywords = {
            'high': [],
            'medium': [],
            'low': []
        }

        # 高权重关键词（技术术语、核心概念）
        high_priority = [
            'IDA', 'QEMU', 'qemu', 'Flag', 'flag',
            'shellcode', '提权', '漏洞', 'ARM'
        ]

        # 中权重关键词（操作动词、重要概念）
        medium_priority = [
            '加载', '执行', '模拟', '分析', '逆向',
            '缓冲区', '溢出', '栈', '函数', '地址',
            '截图', '示意图', '原理', '步骤'
        ]

        # 低权重关键词（描述词）
        low_priority = [
            '过程', '方法', '说明', '描述', '测试',
            '获取', '打印', '显示', '查找'
        ]

        text_lower = text.lower()

        for kw in high_priority:
            if kw.lower() in text_lower or kw in text:
                keywords['high'].append(kw)

        for kw in medium_priority:
            if kw in text:
                keywords['medium'].append(kw)

        for kw in low_priority:
            if kw in text:
                keywords['low'].append(kw)

        return keywords

    def _calculate_match_score(
        self,
        section_keywords: Dict[str, List[str]],
        content_key: str
    ) -> float:
        """
        计算匹配分数

        Args:
            section_keywords: 章节的关键词
            content_key: 内容的键名

        Returns:
            匹配分数（0-1）
        """
        score = 0.0
        total_weight = 0.0

        content_lower = content_key.lower()

        for level, keywords in section_keywords.items():
            weight = self.keyword_weights[level]
            for keyword in keywords:
                if keyword.lower() in content_lower or keyword in content_key:
                    score += weight
                total_weight += weight

        # 归一化
        if total_weight > 0:
            return min(score / total_weight, 1.0)
        return 0.0

    def _keyword_match(
        self,
        section_name: str,
        generated_content: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        基于关键词的匹配

        Args:
            section_name: 章节名称
            generated_content: 生成的内容

        Returns:
            最佳匹配的内容
        """
        section_keywords = self._extract_keywords(section_name)

        best_score = 0.0
        best_match = None

        for key, content in generated_content.items():
            score = self._calculate_match_score(section_keywords, key)

            if score > best_score:
                best_score = score
                best_match = content

        # 设置匹配阈值
        if best_score >= 0.3:  # 至少30%匹配度
            return best_match

        return None

    def _type_match(
        self,
        section_name: str,
        generated_content: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        基于类型的匹配

        Args:
            section_name: 章节名称
            generated_content: 生成的内容

        Returns:
            类型匹配的内容
        """
        from src.modules.section_analyzer import SectionAnalyzer

        analyzer = SectionAnalyzer()
        section_type = analyzer.detect_section_type(section_name)

        # 查找相同类型的内容
        for key, content in generated_content.items():
            key_type = analyzer.detect_section_type(key)
            if key_type == section_type and key_type != 'general':
                return content

        return None

    def get_match_confidence(
        self,
        section_name: str,
        matched_content_key: str
    ) -> Tuple[float, str]:
        """
        获取匹配置信度

        Args:
            section_name: 章节名称
            matched_content_key: 匹配到的内容键名

        Returns:
            (置信度分数, 匹配类型)
        """
        # 精确匹配
        if section_name == matched_content_key:
            return (1.0, "exact")

        # 清理后匹配
        if self._clean_section_name(section_name) == self._clean_section_name(matched_content_key):
            return (0.95, "cleaned")

        # 关键词匹配
        section_keywords = self._extract_keywords(section_name)
        score = self._calculate_match_score(section_keywords, matched_content_key)
        if score > 0:
            return (score, "keyword")

        return (0.0, "none")

    def batch_match(
        self,
        section_names: List[str],
        generated_content: Dict[str, Any]
    ) -> Dict[str, Tuple[Optional[Dict], float, str]]:
        """
        批量匹配

        Args:
            section_names: 章节名称列表
            generated_content: 生成的内容

        Returns:
            {章节名: (匹配内容, 置信度, 匹配类型)}
        """
        results = {}

        for section_name in section_names:
            matched = self.match_content(section_name, generated_content)

            if matched:
                # 找到匹配内容对应的键名
                matched_key = None
                for key, content in generated_content.items():
                    if content == matched:
                        matched_key = key
                        break

                confidence, match_type = self.get_match_confidence(
                    section_name,
                    matched_key or section_name
                )
            else:
                confidence = 0.0
                match_type = "none"

            results[section_name] = (matched, confidence, match_type)

        return results

    def suggest_improvements(
        self,
        match_results: Dict[str, Tuple[Optional[Dict], float, str]]
    ) -> List[str]:
        """
        根据匹配结果提供改进建议

        Args:
            match_results: 批量匹配结果

        Returns:
            改进建议列表
        """
        suggestions = []

        low_confidence = []
        no_match = []

        for section_name, (content, confidence, match_type) in match_results.items():
            if content is None:
                no_match.append(section_name)
            elif confidence < 0.5:
                low_confidence.append((section_name, confidence))

        if no_match:
            suggestions.append(
                f"以下 {len(no_match)} 个章节未找到匹配内容，建议生成更多章节内容:\n" +
                "\n".join(f"  - {name}" for name in no_match[:5])
            )

        if low_confidence:
            suggestions.append(
                f"以下 {len(low_confidence)} 个章节匹配置信度较低:\n" +
                "\n".join(f"  - {name} (置信度: {conf:.2f})"
                         for name, conf in low_confidence[:5])
            )

        return suggestions
