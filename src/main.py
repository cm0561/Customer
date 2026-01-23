from pathlib import Path
from file_input import FileInput
from preprocessor import Preprocessor
from extractor_ocr import OCRExtractor
from extractor_llm import LLMExtractor
from validator import Validator
from exporter import Exporter
from template_store import TemplateStore
from pattern_learner import PatternLearner
from template_matcher import TemplateMatcher

class DocumentProcessor:
    def __init__(self):
        self.preprocessor = Preprocessor()
        self.ocr_extractor = OCRExtractor()
        self.llm_extractor = LLMExtractor()
        self.validator = Validator()
        # output文件夹在项目根目录
        output_dir = Path(__file__).parent.parent / "output"
        self.exporter = Exporter(output_dir)
        # 模板学习系统
        self.template_store = TemplateStore()
        self.pattern_learner = PatternLearner()
        self.template_matcher = TemplateMatcher()

    def process_folder(self, folder_path):
        """处理文件夹中的所有单据"""
        print(f"开始处理文件夹: {folder_path}")

        # 1. 文件输入
        file_input = FileInput(folder_path)
        files = file_input.scan_files()
        print(f"扫描到 {len(files)} 个文件")

        # 2. 提取文件夹名信息
        folder_name = Path(folder_path).name
        folder_info = self.preprocessor.extract_from_folder_name(folder_name)

        results = []

        # 3. 处理每个文件
        for file_info in files:
            if file_info['status'] != 'valid':
                print(f"跳过无效文件: {file_info['name']}")
                continue

            print(f"处理文件: {file_info['name']}")
            file_results = self._process_single_file(file_info, folder_info)

            # 处理多条记录
            if isinstance(file_results, list):
                for r in file_results:
                    r['file_name'] = file_info['name']
                    results.append(r)
                print(f"  提取到 {len(file_results)} 条记录")
            else:
                file_results['file_name'] = file_info['name']
                results.append(file_results)

        # 4. 导出结果
        print("\n导出结果...")
        excel_path = self.exporter.export_to_excel(results)
        review_path = self.exporter.export_review_list(results)

        # 5. 输出统计
        self._print_summary(results, excel_path, review_path)

        return {
            "results": results,
            "excel_path": excel_path,
            "review_path": review_path
        }

    def _process_single_file(self, file_info, folder_info):
        """处理单个文件"""
        try:
            # 预处理：提取文本
            text_content = self.preprocessor.extract_text(file_info['path'])

            # 路径一：OCR提取（带重试）
            path1_result = self._extract_with_retry(
                self.ocr_extractor.extract,
                file_info['path'], text_content
            )

            # 路径二：LLM提取（带重试）
            path2_result = self._extract_with_retry(
                self.llm_extractor.extract,
                text_content
            )

            # 双路径验证
            result = self.validator.validate(path1_result, path2_result, folder_info)

            # 处理结果（可能是列表）
            results = result if isinstance(result, list) else [result]
            customer_id = folder_info.get("CustomerID") if folder_info else None

            for r in results:
                status = r.get("status")

                # 提取成功时学习模板
                if status == "验证通过" and customer_id:
                    self._learn_template(customer_id, folder_info, r.get("data", {}), text_content)

                # 提取失败时尝试模板匹配
                elif status == "提取失败" and customer_id:
                    template_result = self._try_template_match(customer_id, text_content, folder_info)
                    if template_result:
                        r.update(template_result)

            return result

        except Exception as e:
            print(f"  错误: {str(e)}")
            return {"status": "提取失败", "error": str(e)}

    def _extract_with_retry(self, func, *args, max_retries=2):
        """带重试的提取方法"""
        import time
        for i in range(max_retries):
            try:
                result = func(*args)
                # 检查列表中是否有错误
                if isinstance(result, list):
                    if not any("error" in r for r in result if isinstance(r, dict)):
                        return result
                elif "error" not in result:
                    return result
                if i < max_retries - 1:
                    time.sleep(1)
            except Exception as e:
                if i < max_retries - 1:
                    time.sleep(1)
                else:
                    return {"error": str(e)}
        return result

    def _learn_template(self, customer_id, folder_info, extracted_data, raw_text):
        """从成功提取的数据中学习模板"""
        try:
            customer_name = folder_info.get("Customer", "") if folder_info else ""
            field_variants, value_patterns = self.pattern_learner.learn_from_extraction(
                raw_text, extracted_data
            )
            if field_variants or value_patterns:
                self.template_store.update_template(
                    customer_id, customer_name, field_variants, value_patterns
                )
                print(f"  已更新客户 {customer_id} 的模板")
        except Exception as e:
            print(f"  模板学习失败: {e}")

    def _try_template_match(self, customer_id, raw_text, folder_info):
        """尝试使用模板匹配提取"""
        template = self.template_store.get_template(customer_id)
        if not template:
            return None

        try:
            extracted = self.template_matcher.extract_with_template(template, raw_text)
            if extracted:
                result = self.validator.process_template_result(extracted, folder_info)
                print(f"  使用模板匹配提取成功")
                return result
        except Exception as e:
            print(f"  模板匹配失败: {e}")

        return None

    def _print_summary(self, results, excel_path, review_path):
        """打印处理摘要"""
        total = len(results)
        passed = sum(1 for r in results if r.get('status') == '验证通过')
        review = sum(1 for r in results if r.get('status') == '需复核')
        failed = sum(1 for r in results if r.get('status') == '提取失败')

        print(f"\n{'='*50}")
        print(f"处理完成！")
        print(f"总计: {total} 份单据")
        print(f"验证通过: {passed} 份")
        print(f"需复核: {review} 份")
        print(f"提取失败: {failed} 份")

        if excel_path:
            print(f"\n结果文件: {excel_path}")
        if review_path:
            print(f"复核清单: {review_path}")
        print(f"{'='*50}")

def main():
    import sys

    if len(sys.argv) < 2:
        print("使用方法: python main.py <文件夹路径>")
        print("示例: python main.py ../test/1049939--索密克")
        sys.exit(1)

    folder_path = sys.argv[1]
    processor = DocumentProcessor()
    processor.process_folder(folder_path)

if __name__ == "__main__":
    main()
