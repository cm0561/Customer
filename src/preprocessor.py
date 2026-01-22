import re
from pathlib import Path
import openpyxl
from PyPDF2 import PdfReader
from config import load_field_variants

class Preprocessor:
    def __init__(self):
        self.field_variants = load_field_variants()

    def extract_from_folder_name(self, folder_name):
        """从文件夹名提取CustomerID和Customer"""
        match = re.match(r'(\d+)--(.+)', folder_name)
        if match:
            return {
                'CustomerID': match.group(1),
                'Customer': match.group(2)
            }
        return None

    def extract_text(self, file_path):
        """提取文件文本内容"""
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix in ['.xlsx', '.xls']:
            return self._extract_excel(path)
        elif suffix == '.pdf':
            return self._extract_pdf(path)
        elif suffix in ['.jpg', '.jpeg', '.png']:
            return self._extract_image(path)
        else:
            return None

    def _extract_excel(self, path):
        """提取Excel内容为结构化文本"""
        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb.active
        text_lines = []

        for row_idx, row in enumerate(ws.iter_rows(values_only=True), 1):
            for col_idx, cell in enumerate(row, 1):
                if cell:
                    text_lines.append(f"行{row_idx}列{col_idx}：{cell}")

        return "\n".join(text_lines)

    def _extract_pdf(self, path):
        """提取PDF文本内容"""
        reader = PdfReader(path)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
        return text

    def _extract_image(self, path):
        """图片文件返回None，由OCR API直接处理"""
        return None
