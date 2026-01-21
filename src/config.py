import json
import os

# API配置
DOUBAO_API_URL = "https://ark.cn-beijing.volces.com/api/v3/responses"
DOUBAO_API_KEY = "cc2edbb6-ceec-4702-aaf1-011ca035f3f4"
DOUBAO_MODEL = "doubao-seed-1-8-251228"

PADDLEOCR_API_URL = "https://ark.cn-beijing.volces.com/api/v3/responses"
PADDLEOCR_API_KEY = "bce-v3/ALTAK-Tuwiorke04jRMSI7EPqoj/c35f3529ee16d254824b51cba89d955330d73167"
PADDLEOCR_MODEL = "paddleocr-vl-0.9b"

# 权重配置
WEIGHTS = {
    "path1": {
        "structured": 0.6,  # PO, PN, Quantity
        "date": 0.5,
        "customer": 0.5
    },
    "path2": {
        "structured": 0.4,
        "date": 0.5,
        "customer": 0.5
    }
}

# 字段配置
CORE_FIELDS = ["CustomerID", "Customer", "PO", "PN", "Date", "Quantity"]

def load_field_variants():
    """加载字段变体字典"""
    config_dir = os.path.dirname(os.path.abspath(__file__))
    variants_path = os.path.join(config_dir, "field_variants.json")
    with open(variants_path, "r", encoding="utf-8") as f:
        return json.load(f)
