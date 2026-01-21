# 制造业单据信息提取与双路径验证系统

## 项目简介

本系统实现制造业订单单据的自动信息提取，支持Excel、PDF、图片格式，采用双路径验证机制确保提取准确性。

## 项目结构

```
Costumer/
├── src/
│   ├── config.py              # 配置文件（API密钥、权重配置）
│   ├── field_variants.json    # 字段变体字典
│   ├── file_input.py          # 文件输入模块
│   ├── preprocessor.py        # 预处理模块
│   ├── extractor_ocr.py       # 路径一：PaddleOCR提取
│   ├── extractor_llm.py       # 路径二：豆包多模态提取
│   ├── validator.py           # 双路径交叉验证
│   ├── exporter.py            # Excel导出模块
│   └── main.py                # 主程序入口
├── test/                      # 测试单据文件夹
├── output/                    # 输出结果目录（自动创建）
├── requirements.txt           # 依赖包
└── README.md                  # 本文档
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 配置API密钥

在使用前，需要在 `src/config.py` 中配置API密钥：

1. **豆包API密钥**：修改 `DOUBAO_API_KEY`
2. **百度千帆PaddleOCR API密钥**：修改 `PADDLEOCR_API_KEY`

## 使用方法

```bash
cd src
python main.py <文件夹路径>
```

示例：
```bash
python main.py ../test/1049939--索密克
```

## 文件夹命名规范

输入文件夹名称应遵循格式：`CustomerID--Customer`

例如：`1049939--索密克`

## 核心功能

### 1. 双路径提取
- **路径一**：百度千帆PaddleOCR API（适合结构化表格数据）
- **路径二**：豆包多模态大模型（适合上下文理解）

### 2. 交叉验证
- 双路径成功：进行交叉验证，根据权重选择最优结果
- 单路径成功：采用成功路径结果，标记为"需复核"
- 双路径失败：标记为"提取失败"

### 3. 字段提取
提取6个核心字段：
- CustomerID（客户ID）
- Customer（客户名称）
- PO（采购订单号）
- PN（零件号）
- Date（日期）
- Quantity（数量）

### 4. 输出结果
- **提取结果_{timestamp}.xlsx**：验证通过的数据
- **复核清单_{timestamp}.xlsx**：需人工复核的数据

## 注意事项

1. 支持的文件格式：.xlsx, .xls, .pdf, .jpg, .jpeg, .png
2. 单个文件大小限制：≤10MB
3. API调用需要网络连接
4. 处理时间：单份单据约60秒

## 后续优化

- [ ] 添加文件上传到云存储功能（API需要图片URL）
- [ ] 优化OCR和LLM的结果解析逻辑
- [ ] 添加日期格式转换功能
- [ ] 添加批量并发处理
