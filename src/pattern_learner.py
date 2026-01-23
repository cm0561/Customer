"""
格式模式学习模块 - 从成功提取的数据中学习模式
"""
import re


class PatternLearner:
    def __init__(self):
        # 常见字段名变体
        self.known_variants = {
            "PO": ["PO", "P.O.", "PO No.", "PO Number", "Purchase Order",
                   "Ref No.", "Reference No.", "Order No.", "订单号"],
            "PN": ["PN", "P/N", "Part No.", "Part Number", "Item No.",
                   "Material No.", "零件号", "物料号"],
            "Date": ["Date", "Delivery Date", "Ship Date", "Required Date",
                     "Due Date", "交货日期", "日期"],
            "Quantity": ["Qty", "Quantity", "QTY", "Order Qty", "数量"]
        }

    def infer_pattern(self, field, value):
        """从提取的值推断正则模式"""
        if not value:
            return None

        value = str(value).strip()

        if field == "PO":
            return self._infer_po_pattern(value)
        elif field == "PN":
            return self._infer_pn_pattern(value)
        elif field == "Date":
            return self._infer_date_pattern(value)
        elif field == "Quantity":
            return self._infer_quantity_pattern(value)

        return None

    def _infer_po_pattern(self, value):
        """推断PO号模式"""
        # 分析字母数字组合模式，使用灵活匹配
        # 例如: HL-250327 → ^[A-Za-z]+-\d+$
        pattern_parts = []
        i = 0
        while i < len(value):
            if value[i].isalpha():
                # 连续字母 - 使用+匹配一个或多个
                while i < len(value) and value[i].isalpha():
                    i += 1
                pattern_parts.append("[A-Za-z]+")
            elif value[i].isdigit():
                # 连续数字 - 使用+匹配一个或多个
                while i < len(value) and value[i].isdigit():
                    i += 1
                pattern_parts.append("\\d+")
            else:
                # 特殊字符（转义）
                pattern_parts.append(re.escape(value[i]))
                i += 1

        return "^" + "".join(pattern_parts) + "$"

    def _infer_pn_pattern(self, value):
        """推断零件号模式"""
        # 类似PO的处理方式
        return self._infer_po_pattern(value)

    def _infer_date_pattern(self, value):
        """推断日期格式模式"""
        # 常见日期格式
        date_patterns = [
            (r"^\d{4}-\d{2}-\d{2}$", "^\\d{4}-\\d{2}-\\d{2}$"),
            (r"^\d{4}/\d{2}/\d{2}$", "^\\d{4}/\\d{2}/\\d{2}$"),
            (r"^\d{2}-\d{2}-\d{4}$", "^\\d{2}-\\d{2}-\\d{4}$"),
            (r"^\d{2}/\d{2}/\d{4}$", "^\\d{2}/\\d{2}/\\d{4}$"),
            (r"^\d{8}$", "^\\d{8}$"),
        ]

        for regex, pattern in date_patterns:
            if re.match(regex, value):
                return pattern

        # 默认使用通用推断
        return self._infer_po_pattern(value)

    def _infer_quantity_pattern(self, value):
        """推断数量模式"""
        # 移除逗号等分隔符
        clean_value = value.replace(",", "").replace(" ", "")

        if clean_value.isdigit():
            return "^\\d+$"
        elif re.match(r"^\d+\.\d+$", clean_value):
            return "^\\d+\\.\\d+$"

        return "^\\d+$"

    def detect_field_variant(self, raw_text, field, value):
        """检测文档中使用的字段变体名"""
        if not raw_text or not value:
            return None

        value = str(value).strip()
        variants = self.known_variants.get(field, [])

        # 在原始文本中搜索值的位置
        value_pos = raw_text.find(value)
        if value_pos == -1:
            return None

        # 向前查找最近的字段名变体（在值前200字符内）
        search_start = max(0, value_pos - 200)
        search_text = raw_text[search_start:value_pos]

        best_variant = None
        best_pos = -1

        for variant in variants:
            pos = search_text.rfind(variant)
            if pos > best_pos:
                best_pos = pos
                best_variant = variant

        return best_variant

    def learn_from_extraction(self, raw_text, extracted_data):
        """从成功提取的数据中学习字段变体和值模式"""
        field_variants = {}
        value_patterns = {}

        for field in ["PO", "PN", "Date", "Quantity"]:
            value = extracted_data.get(field)
            if not value:
                continue

            # 推断值模式
            pattern = self.infer_pattern(field, value)
            if pattern:
                value_patterns[field] = pattern

            # 检测字段变体
            variant = self.detect_field_variant(raw_text, field, value)
            if variant:
                field_variants[field] = [variant]

        return field_variants, value_patterns
