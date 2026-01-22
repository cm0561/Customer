from config import WEIGHTS, CORE_FIELDS
from utils import format_date

class Validator:
    def __init__(self):
        self.weights = WEIGHTS

    def validate(self, path1_result, path2_result, folder_info):
        """双路径交叉验证"""
        # 判断验证触发条件
        path1_missing = self._count_missing_fields(path1_result)
        path2_missing = self._count_missing_fields(path2_result)

        if path1_missing <= 1 and path2_missing <= 1:
            # 双路径均成功，进行交叉验证
            return self._cross_validate(path1_result, path2_result, folder_info)
        elif path1_missing <= 1 or path2_missing <= 1:
            # 单路径成功
            result = path1_result if path1_missing <= 1 else path2_result
            return {"status": "需复核", "data": result}
        else:
            # 双路径均失败
            return {"status": "提取失败", "data": {}}

    def _count_missing_fields(self, result):
        """统计缺失字段数"""
        if "error" in result:
            return len(CORE_FIELDS)
        missing = sum(1 for field in CORE_FIELDS if not result.get(field))
        return missing

    def _cross_validate(self, path1_result, path2_result, folder_info):
        """交叉验证逻辑"""
        final_result = {}

        for field in CORE_FIELDS:
            val1 = path1_result.get(field, {}).get("value", "")
            val2 = path2_result.get(field, "")

            # CustomerID和Customer优先使用文件夹名
            if field in ["CustomerID", "Customer"] and folder_info:
                final_result[field] = folder_info.get(field, val1 or val2)
            elif val1 == val2:
                final_result[field] = val1
            else:
                # 根据权重选择
                weight1 = self._get_weight(field, "path1")
                weight2 = self._get_weight(field, "path2")
                final_result[field] = val1 if weight1 > weight2 else val2

        # 格式化日期字段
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
