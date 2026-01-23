"""
模板存储模块 - 管理客户模板的存储和检索
"""
import json
from pathlib import Path
from datetime import datetime


class TemplateStore:
    def __init__(self, template_file=None):
        if template_file is None:
            template_file = Path(__file__).parent / "company_templates.json"
        self.template_file = Path(template_file)
        self.templates = {}
        self.load()

    def load(self):
        """从JSON文件加载模板库"""
        if self.template_file.exists():
            try:
                with open(self.template_file, 'r', encoding='utf-8') as f:
                    self.templates = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"加载模板文件失败: {e}")
                self.templates = {}
        else:
            self.templates = {}

    def save(self):
        """保存模板库到JSON文件"""
        try:
            with open(self.template_file, 'w', encoding='utf-8') as f:
                json.dump(self.templates, f, ensure_ascii=False, indent=2)
        except IOError as e:
            print(f"保存模板文件失败: {e}")

    def get_template(self, customer_id):
        """获取指定客户的模板"""
        return self.templates.get(str(customer_id))

    def update_template(self, customer_id, customer_name, field_variants, value_patterns):
        """更新客户模板"""
        customer_id = str(customer_id)

        if customer_id not in self.templates:
            # 新建模板
            self.templates[customer_id] = {
                "customer_name": customer_name,
                "field_variants": field_variants,
                "value_patterns": value_patterns,
                "last_updated": datetime.now().isoformat()
            }
        else:
            # 更新现有模板
            existing = self.templates[customer_id]
            existing["customer_name"] = customer_name

            # 确保字段存在
            if "field_variants" not in existing:
                existing["field_variants"] = {}
            if "value_patterns" not in existing:
                existing["value_patterns"] = {}

            # 合并字段变体（保留已有的，添加新的）
            for field, variants in field_variants.items():
                if field not in existing["field_variants"]:
                    existing["field_variants"][field] = variants
                else:
                    # 合并变体列表，去重
                    existing_variants = existing["field_variants"][field]
                    for v in variants:
                        if v not in existing_variants:
                            existing_variants.append(v)

            # 更新值模式（新模式覆盖旧模式）
            existing["value_patterns"].update(value_patterns)
            existing["last_updated"] = datetime.now().isoformat()

        self.save()

    def has_template(self, customer_id):
        """检查是否存在指定客户的模板"""
        return str(customer_id) in self.templates

    def list_customers(self):
        """列出所有有模板的客户"""
        return list(self.templates.keys())
