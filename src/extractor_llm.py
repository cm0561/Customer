import requests
import json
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
            # 从API响应中提取JSON
            content = result.get("output", {}).get("text", "")
            extracted = json.loads(content)
            return extracted
        except:
            return {}
