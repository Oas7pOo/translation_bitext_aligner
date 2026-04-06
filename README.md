# translation_bitext_aligner

跨语言文本对齐工具，用于将英文文本与中文翻译进行智能对齐。

## 功能特性

- **跨语言文本对齐**：使用多语言NLP模型和动态时间规整(DTW)算法实现精准对齐
- **智能合并**：支持多个JSON文件的合并，自动去重并保留不同的翻译版本
- **用户友好界面**：基于tkinter的图形界面，操作简单直观
- **批量处理**：支持处理大量文本数据

## 技术栈

- Python 3.10+
- NumPy
- scikit-learn
- sentence-transformers
- python-docx
- tkinter

## 安装依赖

```bash
pip install numpy python-docx sentence-transformers scikit-learn torch
```

## 使用方法

### 方法1：使用图形界面

```bash
python ui.py
```

1. 在"文本对齐"标签页中：
   - 选择包含原始英文文本的JSON文件
   - 选择包含中文翻译的DOCX文件
   - 指定输出文件路径
   - 点击"开始对齐"按钮

2. 在"JSON合并"标签页中：
   - 添加多个要合并的JSON文件
   - 指定输出文件路径
   - 点击"开始合并"按钮

### 方法2：命令行使用

```bash
python flow.py <json_file> <docx_file> <output_file>
```

## 输入格式

### JSON文件格式

```json
[
  {
    "key": "unique_key",
    "original": "English text",
    "translation": "",
    "context": ""
  }
]
```

### DOCX文件

- 普通的Word文档，包含中文翻译文本
- 系统会自动处理文档格式，按标点符号分割文本

## 输出格式

```json
[
  {
    "key": "unique_key",
    "original": "English text",
    "translation": "中文翻译",
    "context": ""
  }
]
```

## 算法说明

1. **深度文本打散**：将文本按标点符号分割，确保对齐精度
2. **跨语言语义向量化**：使用多语言模型将中英文文本转换为语义向量
3. **余弦相似度计算**：计算中英文文本之间的语义相似度
4. **动态时间规整(DTW)**：寻找最优对齐路径
5. **智能合并**：按key和original分组，合并不同的翻译版本

## 注意事项

- 首次运行会自动下载约400MB的多语言模型文件
- 处理时间取决于文件大小，较大的文件可能需要更长时间
- 确保输入文件格式正确，JSON文件应包含"original"字段

## 版本历史

- v1.0：初始版本，包含基本的文本对齐和JSON合并功能

## 许可证

MIT License