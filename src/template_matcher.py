"""
模板匹配提取模块 - 使用已学习的模板进行数据提取
"""
import re


class TemplateMatcher:
    def __init__(self):
        pass

    def extract_with_template(self, template, raw_text):
        """使用模板提取数据"""
        if not template or not raw_text:
            return None

        field_variants = template.get("field_variants", {})
        value_patterns = template.get("value_patterns", {})

        result = {}

        for field in ["PO", "PN", "Date", "Quantity"]:
            variants = field_variants.get(field, [])
            pattern = value_patterns.get(field)

            value = self._find_field_value(raw_text, variants, pattern)
            result[field] = value if value else ""

        # 检查是否提取到足够的字段
        filled_count = sum(1 for v in result.values() if v)
        if filled_count < 2:
            return None

        return result

    def _find_field_value(self, text, variants, pattern):
        """查找单个字段的值"""
        if not variants and not pattern:
            return None

        # 方法1: 使用字段变体定位
        for variant in variants:
            value = self._extract_after_variant(text, variant, pattern)
            if value:
                return value

        # 方法2: 仅使用模式在全文搜索
        if pattern:
            value = self._extract_by_pattern(text, pattern)
            if value:
                return value

        return None

    def _extract_after_variant(self, text, variant, pattern):
        """在字段变体后提取值"""
        # 查找变体位置
        variant_pos = text.find(variant)
        if variant_pos == -1:
            # 尝试不区分大小写
            lower_text = text.lower()
            lower_variant = variant.lower()
            variant_pos = lower_text.find(lower_variant)
            if variant_pos == -1:
                return None

        # 在变体后的文本中查找值
        search_start = variant_pos + len(variant)
        search_text = text[search_start:search_start + 100]

        if pattern:
            return self._extract_by_pattern(search_text, pattern)

        # 无模式时，提取第一个非空白词
        match = re.search(r'[:\s]*(\S+)', search_text)
        if match:
            return match.group(1).strip()

        return None

    def _extract_by_pattern(self, text, pattern):
        """使用正则提取值"""
        try:
            # 移除锚点以便在文本中搜索
            search_pattern = pattern.strip("^$")
            match = re.search(search_pattern, text)
            if match:
                return match.group(0)
        except re.error:
            pass

        return None

    def calculate_match_confidence(self, template, extracted_result):
        """计算模板匹配的置信度"""
        if not extracted_result:
            return 0.0

        value_patterns = template.get("value_patterns", {})
        total_fields = 0
        matched_fields = 0

        for field, pattern in value_patterns.items():
            value = extracted_result.get(field)
            if not value:
                continue

            total_fields += 1
            try:
                if re.match(pattern, value):
                    matched_fields += 1
            except re.error:
                pass

        if total_fields == 0:
            return 0.0

        return matched_fields / total_fields
