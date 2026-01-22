import requests
import json
import re
from config import DOUBAO_API_URL, DOUBAO_API_KEY, DOUBAO_MODEL, load_field_variants

class LLMExtractor:
    def __init__(self):
        self.field_variants = load_field_variants()

    def extract(self, text_content):
        """使用豆包多模态API提取字段"""
        prompt = self._build_prompt(text_content)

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

        response = requests.post(DOUBAO_API_URL, json=payload, headers=headers)

        if response.status_code == 200:
            result = response.json()
            return self._parse_result(result)
        else:
            return {"error": f"API调用失败: {response.status_code}"}

    def _build_prompt(self, text_content):
        """构建提示词"""
        variants_str = json.dumps(self.field_variants, ensure_ascii=False)

        prompt = f"""请从以下制造业单据文本中识别目标字段，要求如下：
1. 目标字段及对应变体名词：{variants_str}
2. 提取后按核心字段名归一化
3. Quantity需转为整数（舍去小数部分）
4. Date需识别原始粒度（年月日/年月/仅月/仅年），按规则转为对应英文格式且不补充日
5. 输出JSON结构：{{"CustomerID":"","Customer":"","PO":"","PN":"","Date":"","Quantity":""}}

单据文本：
{text_content}
"""
        return prompt

    def _parse_result(self, result):
        """解析API返回结果"""
        try:
            content = ""
            if "output" in result:
                output = result["output"]
                # 豆包API返回列表格式
                if isinstance(output, list):
                    for item in output:
                        if item.get("type") == "message":
                            contents = item.get("content", [])
                            for c in contents:
                                if c.get("type") == "output_text":
                                    content = c.get("text", "")
                                    break
                elif isinstance(output, dict):
                    content = output.get("text", "")
                elif isinstance(output, str):
                    content = output
            return self._extract_json(content)
        except:
            return {}

    def _extract_json(self, text):
        """从文本中提取JSON，统一返回列表格式"""
        result = None

        # 尝试直接解析
        try:
            result = json.loads(text)
        except:
            # 尝试提取JSON数组
            match = re.search(r'\[[\s\S]*\]', text)
            if match:
                try:
                    result = json.loads(match.group())
                except:
                    pass

            # 尝试提取JSON对象
            if result is None:
                match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
                if match:
                    try:
                        result = json.loads(match.group())
                    except:
                        pass

        # 统一返回列表格式
        if result is None:
            return []
        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            return [result]
        return []
