"""
字段变体字典自动更新脚本
遍历test文件夹中的所有文件，分析实际使用的字段名变体，更新field_variants.json
"""

import os
import json
import shutil
import requests
from pathlib import Path
from datetime import datetime
from preprocessor import Preprocessor
from config import (
    DOUBAO_API_URL, DOUBAO_API_KEY, DOUBAO_MODEL,
    PADDLEOCR_API_URL, PADDLEOCR_API_KEY, PADDLEOCR_MODEL,
    load_field_variants
)
import base64


class FieldVariantAnalyzer:
    """字段变体分析器"""

    # 需要更新的字段
    TARGET_FIELDS = ["PO", "PN", "Date", "Quantity"]

    # 不需要更新的字段（从文件夹名提取）
    SKIP_FIELDS = ["CustomerID", "Customer"]

    def __init__(self, test_dir="test"):
        self.test_dir = Path(test_dir)
        self.preprocessor = Preprocessor()
        self.current_variants = load_field_variants()
        self.discovered_variants = {field: set() for field in self.TARGET_FIELDS}

    def scan_all_files(self):
        """扫描所有文件并分析字段变体"""
        if not self.test_dir.exists():
            print(f"错误：测试目录 {self.test_dir} 不存在", flush=True)
            return

        # 遍历所有客户文件夹
        for customer_folder in self.test_dir.iterdir():
            if not customer_folder.is_dir():
                continue

            print(f"\n处理客户文件夹: {customer_folder.name}", flush=True)

            # 遍历文件夹中的所有文件
            for file_path in customer_folder.iterdir():
                if file_path.is_file() and self._is_supported_file(file_path):
                    self._process_file(file_path)

    def _is_supported_file(self, file_path):
        """检查是否为支持的文件类型"""
        supported_extensions = ['.pdf', '.xlsx', '.xls', '.jpg', '.jpeg', '.png']
        return file_path.suffix.lower() in supported_extensions

    def _process_file(self, file_path):
        """处理单个文件"""
        print(f"  处理文件: {file_path.name}", flush=True)

        # 提取文件内容
        content = self.extract_content(file_path)
        if not content:
            print(f"    跳过：无法提取内容", flush=True)
            return

        # 使用LLM分析字段变体
        variants = self.analyze_with_llm(content)
        if variants:
            self._merge_variants(variants)
            print(f"    发现变体: {variants}", flush=True)

    def extract_content(self, file_path):
        """提取文件内容"""
        suffix = file_path.suffix.lower()

        # PDF和Excel使用预处理器
        if suffix in ['.pdf', '.xlsx', '.xls']:
            return self.preprocessor.extract_text(str(file_path))

        # 图片使用OCR
        elif suffix in ['.jpg', '.jpeg', '.png']:
            return self._ocr_extract(file_path)

        return None

    def _ocr_extract(self, file_path):
        """使用OCR提取图片内容"""
        with open(file_path, 'rb') as f:
            file_base64 = base64.b64encode(f.read()).decode('utf-8')

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {PADDLEOCR_API_KEY}"
        }

        payload = {
            "model": PADDLEOCR_MODEL,
            "file": file_base64,
            "fileType": 1,  # 图片
            "useChartRecognition": True,
            "useDocUnwarping": True,
            "useLayoutDetection": True,
            "layoutNms": True
        }

        try:
            response = requests.post(PADDLEOCR_API_URL, json=payload, headers=headers)
            if response.status_code == 200:
                return self._parse_ocr_result(response.json())
        except Exception as e:
            print(f"    OCR错误: {e}", flush=True)

        return None

    def _parse_ocr_result(self, ocr_result):
        """解析OCR结果为纯文本"""
        texts = []
        try:
            if "result" in ocr_result:
                result = ocr_result["result"]
                if isinstance(result, dict) and "layoutParsingResults" in result:
                    for item in result["layoutParsingResults"]:
                        if "prunedResult" in item and "parsing_res_list" in item["prunedResult"]:
                            for block in item["prunedResult"]["parsing_res_list"]:
                                content = block.get("block_content", "")
                                # 去除HTML标签
                                import re
                                text = re.sub(r'<[^>]+>', ' ', content)
                                text = re.sub(r'\s+', ' ', text).strip()
                                if text:
                                    texts.append(text)
        except:
            pass
        return "\n".join(texts)

    def analyze_with_llm(self, content):
        """使用LLM分析文本中的字段名变体"""
        prompt = self._build_analysis_prompt(content)

        headers = {
            "Authorization": f"Bearer {DOUBAO_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": DOUBAO_MODEL,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": prompt
                        }
                    ]
                }
            ]
        }

        try:
            response = requests.post(DOUBAO_API_URL, json=payload, headers=headers)
            if response.status_code == 200:
                return self._parse_llm_result(response.json())
        except Exception as e:
            print(f"    LLM错误: {e}", flush=True)

        return None

    def _build_analysis_prompt(self, content):
        """构建分析提示词"""
        current_variants_str = json.dumps(
            {k: v for k, v in self.current_variants.items() if k in self.TARGET_FIELDS},
            ensure_ascii=False
        )

        prompt = f"""请分析以下制造业单据文本，识别其中用于表示以下字段的实际名称/标签：
- PO（采购订单号）
- PN（零件号/物料号）
- Date（日期）
- Quantity（数量）

当前已知的字段变体：
{current_variants_str}

请找出文本中实际使用的字段名称，特别是那些不在已知变体列表中的新名称。

要求：
1. 只返回字段名/标签，不要返回字段值
2. 过滤掉纯数字、过短（<2字符）的内容
3. 返回JSON格式：{{"PO":["变体1","变体2"],"PN":[],"Date":[],"Quantity":[]}}
4. 如果某字段没有发现新变体，返回空数组

单据文本：
{content[:3000]}
"""
        return prompt

    def _parse_llm_result(self, result):
        """解析LLM返回结果"""
        try:
            content = ""
            if "output" in result:
                output = result["output"]
                if isinstance(output, list):
                    for item in output:
                        if item.get("type") == "message":
                            contents = item.get("content", [])
                            for c in contents:
                                if c.get("type") == "output_text":
                                    content = c.get("text", "")
                                    break

            # 提取JSON
            import re
            match = re.search(r'\{[^{}]*\}', content, re.DOTALL)
            if match:
                return json.loads(match.group())
        except:
            pass
        return None

    def _merge_variants(self, new_variants):
        """合并新发现的变体"""
        for field in self.TARGET_FIELDS:
            if field in new_variants and new_variants[field]:
                for variant in new_variants[field]:
                    if self._is_valid_variant(variant, field):
                        self.discovered_variants[field].add(variant)

    def _is_valid_variant(self, variant, field):
        """验证变体是否有效"""
        if not variant or not isinstance(variant, str):
            return False

        variant = variant.strip()

        # 过滤过短的字符串
        if len(variant) < 2:
            return False

        # 过滤纯数字
        if variant.isdigit():
            return False

        # 过滤已存在的变体
        existing = self.current_variants.get(field, [])
        if variant in existing or variant.lower() in [v.lower() for v in existing]:
            return False

        return True

    def update_variants_file(self):
        """更新字段变体字典文件"""
        config_dir = Path(__file__).parent
        variants_path = config_dir / "field_variants.json"

        # 备份原始文件
        backup_path = config_dir / f"field_variants_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        shutil.copy(variants_path, backup_path)
        print(f"\n已备份原始字典到: {backup_path}", flush=True)

        # 合并新变体
        updated_variants = self.current_variants.copy()
        new_count = 0

        for field in self.TARGET_FIELDS:
            if self.discovered_variants[field]:
                new_variants = list(self.discovered_variants[field])
                updated_variants[field] = self.current_variants.get(field, []) + new_variants
                new_count += len(new_variants)
                print(f"  {field}: 添加 {len(new_variants)} 个新变体 - {new_variants}", flush=True)

        if new_count > 0:
            # 写入更新后的字典
            with open(variants_path, 'w', encoding='utf-8') as f:
                json.dump(updated_variants, f, ensure_ascii=False, indent=2)
            print(f"\n已更新字典文件，共添加 {new_count} 个新变体", flush=True)
        else:
            print("\n未发现新变体，字典文件未更新", flush=True)

        return new_count

    def run(self):
        """运行完整的分析流程"""
        print("=" * 50, flush=True)
        print("字段变体字典自动更新工具", flush=True)
        print("=" * 50, flush=True)

        # 扫描所有文件
        self.scan_all_files()

        # 显示发现的新变体
        print("\n" + "=" * 50, flush=True)
        print("发现的新变体汇总：", flush=True)
        for field in self.TARGET_FIELDS:
            if self.discovered_variants[field]:
                print(f"  {field}: {list(self.discovered_variants[field])}", flush=True)
            else:
                print(f"  {field}: 无新变体", flush=True)

        # 更新字典文件
        print("\n" + "=" * 50, flush=True)
        self.update_variants_file()


if __name__ == "__main__":
    # 获取项目根目录
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    test_dir = project_root / "test"

    # 运行分析器
    analyzer = FieldVariantAnalyzer(test_dir)
    analyzer.run()
