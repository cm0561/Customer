import requests
import base64
import re
from config import PADDLEOCR_API_URL, PADDLEOCR_API_KEY, PADDLEOCR_MODEL, load_field_variants

class OCRExtractor:
    def __init__(self):
        self.field_variants = load_field_variants()

    def extract(self, file_path, text_content):
        """使用PaddleOCR API提取字段"""
        # 将文件转为base64
        with open(file_path, 'rb') as f:
            file_base64 = base64.b64encode(f.read()).decode('utf-8')

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {PADDLEOCR_API_KEY}"
        }

        payload = {
            "model": PADDLEOCR_MODEL,
            "file": file_base64,
            "fileType": 0,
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
            return {"error": f"API调用失败: {response.status_code}"}

    def _parse_result(self, ocr_result, text_content):
        """解析OCR结果并匹配字段"""
        extracted = {}

        # 获取OCR识别的文本
        ocr_text = self._get_ocr_text(ocr_result)
        full_text = f"{ocr_text}\n{text_content}" if text_content else ocr_text

        # 提取各字段
        for field, variants in self.field_variants.items():
            value, confidence, original_field = self._extract_field_value(full_text, field, variants)
            if value:
                extracted[field] = {
                    "value": value,
                    "confidence": confidence,
                    "original_field": original_field
                }

        return extracted

    def _get_ocr_text(self, ocr_result):
        """从OCR结果中提取文本"""
        try:
            if "result" in ocr_result:
                result = ocr_result["result"]
                if isinstance(result, str):
                    return result
                if isinstance(result, dict) and "text" in result:
                    return result["text"]
            if "text" in ocr_result:
                return ocr_result["text"]
            return str(ocr_result)
        except:
            return ""

    def _extract_field_value(self, text, field, variants):
        """提取单个字段的值"""
        for variant in variants:
            pattern = rf'{re.escape(variant)}[：:\s]*([^\n,，;；]+)'
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = match.group(1).strip()
                return value, 0.8, variant
        return None, 0, None
