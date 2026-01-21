import openpyxl
from datetime import datetime
from pathlib import Path

class Exporter:
    def __init__(self, output_dir="output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def export_to_excel(self, results):
        """导出验证通过的数据到Excel"""
        # 筛选验证通过的数据
        valid_results = [r for r in results if r.get("status") == "验证通过"]

        if not valid_results:
            return None

        # 创建工作簿
        wb = openpyxl.Workbook()
        ws = wb.active

        # 写入表头
        headers = ["CustomerID", "Customer", "PO", "PN", "Date", "Quantity"]
        ws.append(headers)

        # 写入数据
        for result in valid_results:
            data = result.get("data", {})
            row = [
                data.get("CustomerID", ""),
                data.get("Customer", ""),
                data.get("PO", ""),
                data.get("PN", ""),
                data.get("Date", ""),
                str(int(float(data.get("Quantity", 0)))) if data.get("Quantity") else ""
            ]
            ws.append(row)

        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        filename = f"提取结果_{timestamp}.xlsx"
        filepath = self.output_dir / filename

        wb.save(filepath)
        return str(filepath)

    def export_review_list(self, results):
        """导出需复核的清单"""
        review_results = [r for r in results if r.get("status") in ["需复核", "提取失败"]]

        if not review_results:
            return None

        wb = openpyxl.Workbook()
        ws = wb.active

        headers = ["文件名", "状态", "问题描述"]
        ws.append(headers)

        for result in review_results:
            row = [
                result.get("file_name", ""),
                result.get("status", ""),
                result.get("error", "需人工复核")
            ]
            ws.append(row)

        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        filename = f"复核清单_{timestamp}.xlsx"
        filepath = self.output_dir / filename

        wb.save(filepath)
        return str(filepath)
