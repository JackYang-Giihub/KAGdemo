# PDF转JSON转换工具

基于KAG项目的PDF Reader实现的独立PDF转JSON转换工具。

## 功能特性

- ✅ **智能大纲提取**: 自动识别PDF大纲结构，按章节分割内容
- ✅ **页面模式**: 支持按页面提取，适用于无大纲的PDF
- ✅ **模糊匹配**: 智能标题定位，处理格式不规范的PDF
- ✅ **元数据丰富**: 保留页码、层级、位置等详细信息
- ✅ **命令行友好**: 支持命令行参数和Python API两种使用方式

## 安装依赖

```bash
pip install -r requirements_converter.txt
```

## 快速开始

### 命令行使用

```bash
# 基本用法 (大纲模式)
python pdf_to_json_converter.py input.pdf output.json

# 页面模式
python pdf_to_json_converter.py input.pdf output.json --mode page

# 自定义大纲深度
python pdf_to_json_converter.py input.pdf output.json --mode outline --cut_depth 3

# 紧凑JSON输出
python pdf_to_json_converter.py input.pdf output.json --no-pretty
```

### Python API使用

```python
from pdf_to_json_converter import PDFToJSONConverter

# 创建转换器
converter = PDFToJSONConverter(outline_flag=True, cut_depth=3)

# 转换PDF为JSON
result = converter.convert_to_json("input.pdf", "output.json")

# 或者只获取文档块
chunks = converter.convert_pdf_to_chunks("input.pdf")
for chunk in chunks:
    print(f"标题: {chunk.name}")
    print(f"内容: {chunk.content[:100]}...")
    print(f"元数据: {chunk.metadata}")
```

## 输出JSON结构

```json
{
  "document_info": {
    "source_file": "example.pdf",
    "basename": "example",
    "total_chunks": 10,
    "extraction_mode": "outline",
    "created_at": "2024-01-01T12:00:00"
  },
  "chunks": [
    {
      "id": "unique_hash_id",
      "name": "document_section_title",
      "content": "文档内容文本...",
      "metadata": {
        "source": "example.pdf",
        "title": "章节标题",
        "level": 0,
        "extraction_mode": "outline",
        "start_pos": 0,
        "end_pos": 1500,
        "total_pages": 20
      }
    }
  ]
}
```

## 参数说明

### 命令行参数

- `input_pdf`: 输入PDF文件路径
- `output_json`: 输出JSON文件路径
- `--mode`: 提取模式
  - `outline`: 按大纲提取 (默认)
  - `page`: 按页面提取
- `--cut_depth`: 大纲切分深度 (默认: 3)
- `--no-pretty`: 不格式化JSON输出

### API参数

- `outline_flag`: 是否启用大纲提取 (默认: True)
- `cut_depth`: 大纲切分深度 (默认: 3)

## 使用场景

### 1. 学术论文处理
```bash
python pdf_to_json_converter.py paper.pdf paper_data.json --mode outline --cut_depth 4
```

### 2. 技术文档转换
```bash
python pdf_to_json_converter.py manual.pdf manual_data.json --mode outline
```

### 3. 扫描文档处理
```bash
python pdf_to_json_converter.py scanned_doc.pdf doc_data.json --mode page
```

## 与KAG集成

转换后的JSON可以直接用于KAG知识库构建：

```yaml
# kag_config.yaml
kag_builder_pipeline:
  scanner:
    type: json_scanner
  reader:
    type: dict_reader
    id_col: "id"
    name_col: "name" 
    content_col: "content"
```

```python
# 集成示例
from kag.builder.component.scanner.json_scanner import JSONScanner
from kag.builder.component.reader.dict_reader import DictReader

# 扫描JSON数据
scanner = JSONScanner()
data = scanner.load_data("output.json")

# 读取为文档块
reader = DictReader()
chunks = []
for item in data["chunks"]:
    chunk = reader._invoke(item)
    chunks.extend(chunk)
```

## 错误处理

常见问题及解决方案：

1. **PDF无法打开**: 检查文件是否损坏或加密
2. **大纲提取失败**: 使用 `--mode page` 按页面提取
3. **内容乱码**: PDF可能包含图像文字，考虑使用OCR工具
4. **内存不足**: 处理大文件时分批处理

## 高级定制

可以继承 `PDFToJSONConverter` 类来实现自定义功能：

```python
class CustomPDFConverter(PDFToJSONConverter):
    def normalize_text(self, text: str) -> str:
        # 自定义文本标准化
        text = super().normalize_text(text)
        # 添加特定处理逻辑
        return text
    
    def _extract_by_pages(self, pdf_path: str, basename: str):
        # 自定义页面提取逻辑
        chunks = super()._extract_by_pages(pdf_path, basename)
        # 添加后处理
        return chunks
```

## 性能优化

- 大文件处理建议使用页面模式
- 减少 `cut_depth` 可提高处理速度
- 对于重复处理，可缓存大纲信息

## 许可证

基于KAG项目的Apache 2.0许可证。 