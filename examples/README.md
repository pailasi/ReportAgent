# 将此文件放入 examples/ 目录作为示例

此目录用于存放示例文件，用于测试系统功能。

## 需要的示例文件

1. **实验报告模板** (template.docx 或 template.pdf)
   - 包含标准的实验报告章节结构
   - 如：实验目的、实验原理、实验步骤、实验代码、运行结果、结果分析、实验总结

2. **实验指导书** (guide.docx 或 guide.pdf)
   - 详细说明实验的目的、原理、步骤和要求
   - 这是系统理解"实验是什么"的核心来源

3. **实验代码** (code.py, code.java 等)
   - 你实际编写的实验代码
   - 支持多种编程语言

4. **实验截图** (screenshot1.png, screenshot2.png 等)
   - 程序运行结果截图
   - 实验过程截图
   - 支持 png, jpg, jpeg 等格式

## 使用示例

将上述文件放入此目录后，运行：

```bash
# 从项目根目录运行
python main.py --input-folder ./examples

# 或者指定输出文件名
python main.py --input-folder ./examples --output 我的实验报告.docx
```

## 文件命名建议

为了让系统更准确地识别文件类型，建议：
- 模板文件名包含"模板"或"template"
- 指导书文件名包含"指导"、"guide"或"实验"
- 代码文件使用标准的扩展名 (.py, .java, .cpp 等)
- 截图文件使用图片格式 (.png, .jpg 等)
