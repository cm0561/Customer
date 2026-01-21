import requests
import base64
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

        # 使用text_content和字段变体字典匹配
        for field, variants in self.field_variants.items():
            for variant in variants:
                if variant in text_content:
                    # 简化提取逻辑
                    extracted[field] = {
                        "value": "",
                        "confidence": 0.8,
                        "original_field": variant
                    }
                    break

        return extracted
