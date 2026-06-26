# 快速开始指南

## 1. 环境准备

### 安装Python依赖

```bash
pip install -r requirements.txt
```

### 配置API Key（推荐）

本系统使用两个API：

- **Claude API** 👁️ - 用于理解截图内容（Vision）
- **DeepSeek API** ⚡ - 用于理解指导书和生成文本

复制 `.env.example` 为 `.env`，并填入API Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件：
```
# Claude API（用于图像理解）
ANTHROPIC_API_KEY=sk-ant-your_actual_key_here

# DeepSeek API（用于文本生成）
DEEPSEEK_API_KEY=sk-your_actual_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

**API获取地址**：
- Claude: https://console.anthropic.com/
- DeepSeek: https://platform.deepseek.com/

**注意**: 两个API都是可选的：
- 都配置：✅ 完整功能，最佳效果
- 只配置DeepSeek：✅ 基本功能，截图无AI描述
- 都不配置：✅ 规则模式，质量下降但仍可用

详细说明请查看 [API_CONFIG.md](./API_CONFIG.md)

## 2. 准备实验材料

将以下文件放入一个文件夹（例如 `./my_experiment/`）：

```
my_experiment/
├── 实验报告模板.docx          # 必需
├── 实验指导书.pdf              # 必需
├── experiment_code.py          # 你的实验代码
├── screenshot1.png             # 运行结果截图
└── screenshot2.png             # 其他截图
```

## 3. 运行系统

### 方式1：自动识别文件夹

```bash
python main.py --input-folder ./my_experiment
```

系统会自动识别：
- 包含"模板"或"template"的文件 → 模板
- 包含"指导"或"guide"的文件 → 指导书
- 代码文件（.py, .java等） → 代码
- 图片文件（.png, .jpg等） → 截图

### 方式2：手动指定文件

```bash
python main.py \
  --template ./my_experiment/template.docx \
  --guide ./my_experiment/guide.pdf \
  --code ./my_experiment/code.py \
  --screenshots ./my_experiment/screenshot1.png ./my_experiment/screenshot2.png
```

### 指定输出文件名

```bash
python main.py --input-folder ./my_experiment --output 我的实验报告.docx
```

## 4. 查看结果

生成的报告保存在 `output/` 目录下：

```
output/
└── 实验报告.docx  # 或你指定的文件名
```

## 5. 测试各模块功能

运行测试脚本（包含流程图生成测试）：

```bash
python tests/test_modules.py
```

## 工作流程

```
输入材料
  ↓
[1/5] 解析模板结构 (TemplateParser)
  ↓
[2/5] 理解指导书 (GuideAnalyzer)
  ↓
[3/5] 整理代码和截图 (MaterialOrganizer)
  ↓
[4/5] 生成各章节内容 (ContentGenerator)
  ↓
[5/5] 渲染最终报告 (ReportRenderer)
  ↓
输出报告.docx
```

## 常见问题

### Q: 如何处理PDF格式的模板？
A: 系统支持读取PDF模板，但推荐使用docx格式以获得更好的格式保持效果。

### Q: 不配置API Key能用吗？
A: 可以，但功能受限：
- ✓ 仍可提取指导书的基本信息（使用规则）
- ✓ 仍可整理代码和截图
- ✗ 无法智能分析截图内容
- ✗ 无法生成高质量的结果分析和总结

### Q: 必须同时配置两个API吗？
A: 不是必须的。推荐配置方案：
- **完整功能**：Claude + DeepSeek（推荐）
- **成本优化**：只配置DeepSeek（截图无AI描述）
- **测试模式**：都不配置（规则模式）

详见 [API_CONFIG.md](./API_CONFIG.md)

### Q: API调用会不会很贵？
A: 成本很低：
- Claude（图像）：约$0.003/张截图
- DeepSeek（文本）：约$0.001/报告
- **总计**：约$0.02/报告（含5张截图）

### Q: 支持哪些编程语言？
A: 支持常见语言：Python, Java, C++, C, JavaScript, TypeScript, Go, Rust 等。

### Q: 生成的报告需要修改吗？
A: 建议检查以下部分：
- 结果分析（可能需要补充你的主观分析）
- 实验总结（可以添加个人心得）
- 图片位置和说明（根据需要调整）

## 下一步

- 查看 `examples/` 目录了解文件组织方式
- 阅读各模块的文档了解详细功能
- 根据你的模板定制生成逻辑
