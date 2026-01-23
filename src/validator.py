from config import WEIGHTS, CORE_FIELDS
from utils import format_date

class Validator:
    def __init__(self):
        self.weights = WEIGHTS

    def validate(self, path1_results, path2_results, folder_info):
        """双路径交叉验证，支持多条记录"""
        # 确保输入是列表格式
        if not isinstance(path1_results, list):
            path1_results = [path1_results] if path1_results else []
        if not isinstance(path2_results, list):
            path2_results = [path2_results] if path2_results else []

        # 检查是否有错误
        path1_has_error = any("error" in r for r in path1_results)
        path2_has_error = any("error" in r for r in path2_results)

        # 如果LLM返回多条记录，以LLM为主
        if len(path2_results) > 1 and not path2_has_error:
            return self._process_multi_records(path2_results, folder_info)

        # 如果OCR返回多条记录，以OCR为主
        if len(path1_results) > 1 and not path1_has_error:
            return self._process_multi_records_ocr(path1_results, folder_info)

        # 单条记录的双路径验证
        path1 = path1_results[0] if path1_results else {}
        path2 = path2_results[0] if path2_results else {}

        return [self._validate_single(path1, path2, folder_info)]

    def _process_multi_records(self, records, folder_info):
        """处理LLM返回的多条记录"""
        results = []
        for record in records:
            data = self._apply_folder_info_simple(record, folder_info)
            # 格式化日期
            if data.get("Date"):
                data["Date"] = format_date(data["Date"])
            results.append({"status": "验证通过", "data": data})
        return results

    def _process_multi_records_ocr(self, records, folder_info):
        """处理OCR返回的多条记录"""
        results = []
        for record in records:
            data = self._apply_folder_info(record, folder_info)
            # 格式化日期
            if data.get("Date"):
                data["Date"] = format_date(data["Date"])
            results.append({"status": "需复核", "data": data})
        return results

    def _validate_single(self, path1_result, path2_result, folder_info):
        """单条记录的双路径验证"""
        path1_missing = self._count_missing_fields(path1_result)
        path2_missing = self._count_missing_fields(path2_result)

        if path1_missing <= 2 and path2_missing <= 2:
            return self._cross_validate(path1_result, path2_result, folder_info)
        elif path1_missing <= 2 or path2_missing <= 2:
            result = path1_result if path1_missing <= path2_missing else path2_result
            data = self._apply_folder_info(result, folder_info)
            return {"status": "需复核", "data": data}
        else:
            data = self._apply_folder_info({}, folder_info)
            return {"status": "提取失败", "data": data}

    def _count_missing_fields(self, result):
        """统计缺失字段数（排除CustomerID和Customer，因为它们从文件夹名提取）"""
        if not result or "error" in result:
            return len(CORE_FIELDS) - 2  # 排除CustomerID和Customer
        # 只检查PO, PN, Date, Quantity
        check_fields = ["PO", "PN", "Date", "Quantity"]
        missing = sum(1 for field in check_fields if not result.get(field))
        return missing

    def _cross_validate(self, path1_result, path2_result, folder_info):
        """交叉验证逻辑"""
        final_result = {}

        for field in CORE_FIELDS:
            val1 = path1_result.get(field, {})
            if isinstance(val1, dict):
                val1 = val1.get("value", "")
            val2 = path2_result.get(field, "")

            # CustomerID和Customer优先使用文件夹名
            if field in ["CustomerID", "Customer"]:
                folder_val = folder_info.get(field, "") if folder_info else ""
                final_result[field] = folder_val if folder_val else (val1 or val2)
            elif val1 == val2:
                final_result[field] = val1
            else:
                weight1 = self._get_weight(field, "path1")
                weight2 = self._get_weight(field, "path2")
                final_result[field] = val1 if weight1 > weight2 else val2

        if final_result.get("Date"):
            final_result["Date"] = format_date(final_result["Date"])

        return {"status": "验证通过", "data": final_result}

    def _get_weight(self, field, path):
        """获取字段权重"""
        if field in ["PO", "PN", "Quantity"]:
            return self.weights[path]["structured"]
        elif field == "Date":
            return self.weights[path]["date"]
        else:
            return self.weights[path]["customer"]

    def _apply_folder_info(self, result, folder_info):
        """应用文件夹信息（OCR格式）"""
        data = {}
        for field in CORE_FIELDS:
            field_data = result.get(field, {})
            if isinstance(field_data, dict):
                extracted_val = field_data.get("value", "")
            else:
                extracted_val = str(field_data) if field_data else ""

            if field in ["CustomerID", "Customer"]:
                folder_val = folder_info.get(field, "") if folder_info else ""
                data[field] = folder_val if folder_val else extracted_val
            else:
                data[field] = extracted_val
        return data

    def _apply_folder_info_simple(self, result, folder_info):
        """应用文件夹信息（LLM格式）"""
        data = {}
        for field in CORE_FIELDS:
            extracted_val = result.get(field, "")
            if isinstance(extracted_val, (int, float)):
                extracted_val = str(int(extracted_val))
            elif extracted_val is None:
                extracted_val = ""

            if field in ["CustomerID", "Customer"]:
                folder_val = folder_info.get(field, "") if folder_info else ""
                data[field] = folder_val if folder_val else str(extracted_val)
            else:
                data[field] = str(extracted_val) if extracted_val else ""
        return data

    def process_template_result(self, template_result, folder_info):
        """处理模板匹配的提取结果"""
        data = self._apply_folder_info_simple(template_result, folder_info)
        if data.get("Date"):
            data["Date"] = format_date(data["Date"])
        return {"status": "需复核", "data": data, "source": "template_match"}
