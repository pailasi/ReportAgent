"""
图像匹配器
负责决定截图应该插入到哪个章节
"""
from typing import Dict, List, Any
from src.utils.logger import setup_logger

logger = setup_logger("ImageMatcher")


class ImageMatcher:
    """图像位置匹配器"""

    def __init__(self):
        # 章节-图片类型映射
        self.section_category_map = {
            'IDA加载': ['ida_load'],
            'IDA.*过程': ['ida_load'],
            '测试固件': ['ida_load'],

            '缓冲区': ['ida_analysis', 'buffer_overflow'],
            'Flag.*函数': ['ida_analysis', 'buffer_overflow', 'flag_result'],
            '溢出': ['buffer_overflow'],

            '栈': ['stack_layout'],
            '示意图': ['stack_layout', 'general'],
            '原理': ['stack_layout', 'general'],

            'QEMU': ['qemu_exec'],
            '模拟': ['qemu_exec'],
            '执行': ['qemu_exec'],

            'Flag': ['flag_result'],
            '获取.*flag': ['flag_result'],
            '打印': ['flag_result', 'terminal'],

            '提权': ['terminal', 'code'],
            '命令': ['terminal'],

            '代码': ['code'],
            '源码': ['code'],
        }

    def match_to_sections(
        self,
        analyzed_images: List[Dict],
        template_sections: List[Dict]
    ) -> Dict[str, List[Dict]]:
        """
        将图片匹配到章节

        Args:
            analyzed_images: 分析后的图片列表
            template_sections: 模板章节列表

        Returns:
            {
                "IDA加载过程测试固件的过程": [image1, image2],
                "缓冲区溢出函数和Flag函数": [image3],
                ...
            }
        """
        logger.info(f"开始匹配 {len(analyzed_images)} 张图片到章节")

        section_images = {}

        for section in template_sections:
            section_name = section['name']
            section_level = section.get('level', 1)

            # 只处理二级标题（实际内容章节）
            if section_level != 2:
                continue

            matched_images = []

            for img in analyzed_images:
                if self._is_match(section_name, img):
                    matched_images.append(img)

            if matched_images:
                # 按置信度排序
                matched_images.sort(key=lambda x: x['confidence'], reverse=True)
                section_images[section_name] = matched_images
                logger.info(f"  {section_name}: {len(matched_images)}张图片")

        # 处理未匹配的图片
        unmatched = self._find_unmatched(analyzed_images, section_images)
        if unmatched:
            logger.warning(f"  {len(unmatched)}张图片未匹配到章节")
            for img in unmatched:
                logger.warning(f"    - {img['file_name']} ({img['category']})")

        return section_images

    def _is_match(self, section_name: str, image: Dict) -> bool:
        """判断图片是否匹配章节"""
        import re

        # 1. 类型匹配
        image_category = image['category']

        for pattern, categories in self.section_category_map.items():
            if re.search(pattern, section_name, re.IGNORECASE):
                if image_category in categories:
                    return True

        # 2. 关键词匹配
        section_keywords = self._extract_section_keywords(section_name)
        image_keywords = [kw.lower() for kw in image['keywords']]

        # 计算重叠
        overlap = set(section_keywords) & set(image_keywords)

        # 至少2个关键词重合，或1个高权重关键词
        if len(overlap) >= 2:
            return True

        high_priority_keywords = ['ida', 'qemu', 'flag', 'stack']
        if any(kw in overlap for kw in high_priority_keywords):
            return True

        # 3. 描述匹配
        description = image['description'].lower()
        if any(kw in description for kw in section_keywords):
            return True

        return False

    def _extract_section_keywords(self, section_name: str) -> List[str]:
        """从章节名称提取关键词"""
        # 移除标点和数字
        import re
        clean_name = re.sub(r'[^\w\s]', ' ', section_name)
        clean_name = re.sub(r'\d+分', '', clean_name)
        clean_name = re.sub(r'^\d+\.?\d*\s*', '', clean_name)

        # 分词
        words = clean_name.split()

        # 过滤停用词
        stop_words = ['的', '和', '与', '或', '以及', '等', '个', '张']
        keywords = [w.lower() for w in words if w and w not in stop_words]

        return keywords

    def _find_unmatched(
        self,
        analyzed_images: List[Dict],
        section_images: Dict[str, List[Dict]]
    ) -> List[Dict]:
        """找出未匹配的图片"""
        matched_set = set()

        for images in section_images.values():
            for img in images:
                matched_set.add(img['file_name'])

        unmatched = []
        for img in analyzed_images:
            if img['file_name'] not in matched_set:
                unmatched.append(img)

        return unmatched

    def suggest_sections_for_unmatched(
        self,
        unmatched_images: List[Dict],
        template_sections: List[Dict]
    ) -> Dict[str, str]:
        """
        为未匹配的图片建议可能的章节

        Returns:
            {image_file_name: suggested_section_name}
        """
        suggestions = {}

        for img in unmatched_images:
            best_section = None
            best_score = 0

            for section in template_sections:
                if section.get('level') != 2:
                    continue

                score = self._calculate_match_score(section['name'], img)

                if score > best_score:
                    best_score = score
                    best_section = section['name']

            if best_section and best_score > 0.3:
                suggestions[img['file_name']] = best_section

        return suggestions

    def _calculate_match_score(self, section_name: str, image: Dict) -> float:
        """计算匹配分数（0-1）"""
        score = 0.0

        # 类型匹配（0.5分）
        import re
        for pattern, categories in self.section_category_map.items():
            if re.search(pattern, section_name, re.IGNORECASE):
                if image['category'] in categories:
                    score += 0.5
                    break

        # 关键词匹配（0.5分）
        section_keywords = set(self._extract_section_keywords(section_name))
        image_keywords = set([kw.lower() for kw in image['keywords']])

        overlap = section_keywords & image_keywords
        if section_keywords:
            score += 0.5 * (len(overlap) / len(section_keywords))

        return min(score, 1.0)

    def generate_match_report(
        self,
        section_images: Dict[str, List[Dict]],
        analyzed_images: List[Dict]
    ) -> str:
        """
        生成匹配报告

        Returns:
            匹配报告文本
        """
        report = []
        report.append("=" * 60)
        report.append("图片匹配报告")
        report.append("=" * 60)
        report.append("")

        # 统计
        total_images = len(analyzed_images)
        matched_count = sum(len(imgs) for imgs in section_images.values())
        unmatched_count = total_images - matched_count

        report.append(f"总图片数: {total_images}")
        report.append(f"已匹配: {matched_count}")
        report.append(f"未匹配: {unmatched_count}")
        report.append("")

        # 详细信息
        report.append("匹配详情:")
        report.append("-" * 60)

        for section_name, images in section_images.items():
            report.append(f"\n【{section_name}】")
            for img in images:
                report.append(f"  ✓ {img['file_name']}")
                report.append(f"    类型: {img['category']} (置信度: {img['confidence']:.2f})")
                report.append(f"    说明: {img['description'][:60]}...")

        # 未匹配的图片
        if unmatched_count > 0:
            unmatched = self._find_unmatched(analyzed_images, section_images)
            report.append(f"\n未匹配图片:")
            report.append("-" * 60)

            suggestions = self.suggest_sections_for_unmatched(unmatched, [])

            for img in unmatched:
                report.append(f"  ✗ {img['file_name']}")
                report.append(f"    类型: {img['category']}")

                if img['file_name'] in suggestions:
                    report.append(f"    建议: {suggestions[img['file_name']]}")

        report.append("")
        report.append("=" * 60)

        return "\n".join(report)
