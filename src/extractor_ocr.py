import requests
import base64
import re
import os
from config import PADDLEOCR_API_URL, PADDLEOCR_API_KEY, PADDLEOCR_MODEL, load_field_variants

class OCRExtractor:
    def __init__(self):
        self.field_variants = load_field_variants()

    def extract(self, file_path, text_content):
        """使用PaddleOCR API提取字段"""
        # 将文件转为base64
        with open(file_path, 'rb') as f:
            file_base64 = base64.b64encode(f.read()).decode('utf-8')

        # 根据文件扩展名设置fileType: 0=PDF, 1=图片
        ext = os.path.splitext(file_path)[1].lower()
        file_type = 0 if ext == '.pdf' else 1

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {PADDLEOCR_API_KEY}"
        }

        payload = {
            "model": PADDLEOCR_MODEL,
            "file": file_base64,
            "fileType": file_type,
            "useChartRecognition": True,
            "useDocUnwarping": True,
            "useLayoutDetection": True,
            "layoutNms": True
        }

        response = requests.post(PADDLEOCR_API_URL, json=payload, headers=headers)

        if response.status_code == 200:
            ocr_result = response.json()
            return self._parse_result(ocr_result, text_content)
        else:
            return [{"error": f"API调用失败: {response.status_code}"}]

    def _parse_result(self, ocr_result, text_content):
        """解析OCR结果并匹配字段，返回列表格式"""
        extracted = {}

        # 解析表格和普通文本
        tables, plain_text = self._get_ocr_data(ocr_result)
        full_text = f"{plain_text}\n{text_content}" if text_content else plain_text

        # 优先从表格中提取字段
        if tables:
            extracted = self._extract_from_tables(tables)

        # 从普通文本中补充提取
        for field, variants in self.field_variants.items():
            if field not in extracted:
                value, confidence, original_field = self._extract_field_value(full_text, field, variants)
                if value:
                    extracted[field] = {
                        "value": value,
                        "confidence": confidence,
                        "original_field": original_field
                    }

        # 统一返回列表格式
        return [extracted] if extracted else []

    def _get_ocr_data(self, ocr_result):
        """从OCR结果中提取表格和普通文本"""
        tables = []
        texts = []
        try:
            if "result" in ocr_result:
                result = ocr_result["result"]
                if isinstance(result, dict) and "layoutParsingResults" in result:
                    for item in result["layoutParsingResults"]:
                        if "prunedResult" in item and "parsing_res_list" in item["prunedResult"]:
                            for block in item["prunedResult"]["parsing_res_list"]:
                                label = block.get("block_label", "")
                                content = block.get("block_content", "")
                                if label == "table":
                                    table = self._parse_table(content)
                                    if table:
                                        tables.append(table)
                                else:
                                    text = self._strip_html(content)
                                    if text:
                                        texts.append(text)
        except:
            pass
        return tables, "\n".join(texts)

    def _get_ocr_text(self, ocr_result):
        """从OCR结果中提取文本"""
        try:
            if "result" in ocr_result:
                result = ocr_result["result"]
                # 处理layoutParsingResults格式
                if isinstance(result, dict) and "layoutParsingResults" in result:
                    return self._extract_from_layout(result["layoutParsingResults"])
                if isinstance(result, str):
                    return result
                if isinstance(result, dict) and "text" in result:
                    return result["text"]
            if "text" in ocr_result:
                return ocr_result["text"]
            return str(ocr_result)
        except:
            return ""

    def _extract_from_layout(self, layout_results):
        """从layoutParsingResults中提取纯文本"""
        texts = []
        for item in layout_results:
            if "prunedResult" in item and "parsing_res_list" in item["prunedResult"]:
                for block in item["prunedResult"]["parsing_res_list"]:
                    content = block.get("block_content", "")
                    # 从HTML中提取纯文本
                    text = self._strip_html(content)
                    if text:
                        texts.append(text)
        return "\n".join(texts)

    def _strip_html(self, html_content):
        """去除HTML标签，提取纯文本"""
        # 移除HTML标签
        text = re.sub(r'<[^>]+>', ' ', html_content)
        # 清理多余空白
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _parse_table(self, html_content):
        """解析HTML表格，返回表头和数据行"""
        # 提取所有单元格
        cells = re.findall(r'<td[^>]*>([^<]*)</td>', html_content)
        if not cells:
            return None

        # 提取行
        rows = re.findall(r'<tr>(.*?)</tr>', html_content, re.DOTALL)
        if not rows:
            return None

        # 第一行是表头
        header_cells = re.findall(r'<td[^>]*>([^<]*)</td>', rows[0])
        if not header_cells:
            return None

        # 数据行
        data_rows = []
        for row in rows[1:]:
            row_cells = re.findall(r'<td[^>]*>([^<]*)</td>', row)
            if row_cells:
                data_rows.append(row_cells)

        return {"headers": header_cells, "rows": data_rows}

    def _extract_from_tables(self, tables):
        """从表格中提取字段"""
        extracted = {}

        for table in tables:
            headers = table.get("headers", [])
            rows = table.get("rows", [])

            # 方式1：从单元格内容中提取键值对（如 "Ref No.: HL-250327"）
            all_cells = headers + [cell for row in rows for cell in row]
            for cell in all_cells:
                for field, variants in self.field_variants.items():
                    if field in extracted:
                        continue
                    value, conf, orig = self._extract_field_value(cell, field, variants)
                    if value:
                        extracted[field] = {
                            "value": value,
                            "confidence": conf,
                            "original_field": orig
                        }

            # 方式2：标准表格格式（表头是字段名，数据行是值）
            if not headers or not rows:
                continue

            header_map = self._map_headers_to_fields(headers)
            if rows:
                first_row = rows[0]
                for field, col_idx in header_map.items():
                    if col_idx < len(first_row) and field not in extracted:
                        value = first_row[col_idx].strip()
                        value = self._clean_value(value, field)
                        if value:
                            extracted[field] = {
                                "value": value,
                                "confidence": 0.9,
                                "original_field": headers[col_idx]
                            }

        return extracted

    def _map_headers_to_fields(self, headers):
        """将表头映射到标准字段"""
        header_map = {}

        for idx, header in enumerate(headers):
            header_lower = header.lower().strip()
            for field, variants in self.field_variants.items():
                if field in header_map:
                    continue
                for variant in variants:
                    if variant.lower() == header_lower:
                        header_map[field] = idx
                        break

        return header_map

    def _extract_field_value(self, text, field, variants):
        """提取单个字段的值"""
        for variant in variants:
            pattern = rf'{re.escape(variant)}[：:\s]*([^\n,，;；]+)'
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = match.group(1).strip()
                value = self._clean_value(value, field)
                if value:
                    return value, 0.8, variant
        return None, 0, None

    def _clean_value(self, value, field):
        """清理提取的值"""
        if not value:
            return None
        # 移除开头的特殊字符
        value = re.sub(r'^[=\s]+', '', value)
        # 移除结尾的特殊字符
        value = re.sub(r'[=\s]+$', '', value)
        # Quantity字段：提取数字部分
        if field == 'Quantity':
            match = re.search(r'[\d,\.]+', value)
            if match:
                value = match.group(0).replace(',', '')
            else:
                return None
        # 如果值只剩特殊字符或为空，返回None
        if not value or value in ['-', '--', 'N/A', 'n/a', '']:
            return None
        return value.strip()
