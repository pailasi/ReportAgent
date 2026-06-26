# API 配置说明

## 双API架构

本系统采用**双API架构**，充分发挥不同AI模型的优势：

- **Claude API** - 专门用于图像理解（Vision API）
- **DeepSeek API** - 用于文本理解和生成

## 为什么这样设计？

### Claude的优势
- ✅ **强大的Vision能力** - 准确理解截图内容
- ✅ **图像信息提取** - 识别界面、数据、代码运行结果
- ✅ **图片说明生成** - 自动生成恰当的图片标题

### DeepSeek的优势
- ✅ **文本理解准确** - 理解实验指导书内容
- ✅ **中文处理优秀** - 生成自然的中文分析和总结
- ✅ **成本效益好** - 文本处理性价比高

## API使用分工

```
┌─────────────────────────────────────────────┐
│           实验报告生成系统                    │
├─────────────────────────────────────────────┤
│                                             │
│  [1] TemplateParser      - 无需API          │
│                                             │
│  [2] GuideAnalyzer       - DeepSeek API ⚡  │
│       └─ 理解指导书文本内容                   │
│                                             │
│  [3] MaterialOrganizer   - Claude API 👁️    │
│       └─ Vision API理解截图                  │
│                                             │
│  [4] ContentGenerator    - DeepSeek API ⚡  │
│       └─ 生成分析和总结文本                   │
│                                             │
│  [5] ImageProcessor      - 无需API          │
│       └─ 本地生成流程图                       │
│                                             │
│  [6] ReportRenderer      - 无需API          │
│       └─ 渲染docx文档                        │
│                                             │
└─────────────────────────────────────────────┘
```

## 配置方式

### 方式1：环境变量（推荐）

编辑 `.env` 文件：

```bash
# Claude API（用于图像理解）
ANTHROPIC_API_KEY=sk-ant-xxxxx

# DeepSeek API（用于文本生成）
DEEPSEEK_API_KEY=sk-xxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

### 方式2：命令行参数

```bash
python main.py \
  --input-folder ./materials \
  --claude-api-key sk-ant-xxxxx \
  --deepseek-api-key sk-xxxxx \
  --deepseek-base-url https://api.deepseek.com
```

## 获取API Key

### Claude API Key

1. 访问 [Anthropic Console](https://console.anthropic.com/)
2. 注册/登录账号
3. 创建API Key
4. 复制到 `.env` 文件的 `ANTHROPIC_API_KEY`

### DeepSeek API Key

1. 访问 [DeepSeek开放平台](https://platform.deepseek.com/)
2. 注册/登录账号
3. 创建API Key
4. 复制到 `.env` 文件的 `DEEPSEEK_API_KEY`

## 降级方案

系统支持部分API缺失时的降级运行：

### 只配置DeepSeek API
- ✅ 指导书理解（规则模式）
- ✅ 代码整理
- ❌ 截图智能分析（仅保存截图，无描述）
- ✅ 内容生成
- ✅ 流程图生成

**适合场景**：截图较少，主要依赖代码和指导书

### 只配置Claude API
- ❌ 指导书理解（规则模式，质量下降）
- ✅ 截图智能分析
- ❌ 结果分析和总结（模板模式）
- ✅ 流程图生成

**适合场景**：截图很多，需要准确理解图片内容

### 都不配置（完全规则模式）
- ❌ 指导书理解（规则提取，质量较低）
- ❌ 截图分析（无描述）
- ❌ 智能内容生成（模板填充）
- ✅ 代码整理
- ✅ 流程图生成（基于指导书步骤）

**适合场景**：快速测试，不需要AI辅助

## 推荐配置

### 完整功能（推荐）✨
```bash
ANTHROPIC_API_KEY=sk-ant-xxxxx
DEEPSEEK_API_KEY=sk-xxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

**效果**：
- ✅ 截图内容智能理解
- ✅ 指导书准确分析
- ✅ 高质量结果分析和总结
- ✅ 自动生成流程图

### 成本优化配置
```bash
# 只配置DeepSeek
DEEPSEEK_API_KEY=sk-xxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

**效果**：
- ✅ 基本功能可用
- ✅ 文本处理质量高
- ⚠️ 截图无AI描述（手动补充）

## API调用次数估算

单次报告生成的API调用：

### Claude API（Vision）
- 截图分析：**N次**（N = 截图数量）
- 平均tokens：约1000 tokens/张
- 成本：约 $0.003/张（Sonnet 4）

**示例**：5张截图 ≈ $0.015

### DeepSeek API（Text）
- 指导书分析：**1次**（~4000 tokens）
- 结果分析：**1次**（~1500 tokens）
- 实验总结：**1次**（~1200 tokens）
- 成本：约 $0.0001/1K tokens

**示例**：单次报告 ≈ $0.0007

### 总成本估算

**完整配置**：约 $0.02/报告（5张截图）
**仅DeepSeek**：约 $0.001/报告

## API配置测试

测试API是否配置正确：

```bash
# 测试DeepSeek API
python -c "from openai import OpenAI; import os; \
client = OpenAI(api_key=os.getenv('DEEPSEEK_API_KEY'), base_url=os.getenv('DEEPSEEK_BASE_URL')); \
response = client.chat.completions.create(model='deepseek-chat', messages=[{'role': 'user', 'content': '你好'}]); \
print('DeepSeek API: OK')"

# 测试Claude API
python -c "from anthropic import Anthropic; import os; \
client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY')); \
response = client.messages.create(model='claude-sonnet-4-6', max_tokens=10, messages=[{'role': 'user', 'content': '你好'}]); \
print('Claude API: OK')"
```

## 常见问题

### Q: 必须同时配置两个API吗？
A: 不是必须的，但推荐同时配置以获得最佳效果。

### Q: 可以只用Claude或只用DeepSeek吗？
A: 可以，系统会自动降级。但只用一个API会影响部分功能质量。

### Q: DeepSeek可以用其他OpenAI兼容的API吗？
A: 可以，只需修改 `DEEPSEEK_BASE_URL` 为其他兼容API的地址。

### Q: Claude API调用会不会很贵？
A: Claude主要用于图像理解，调用次数=截图数量，单次成本约$0.003。如果截图少（1-5张），总成本很低。

### Q: 不配置API能用吗？
A: 能用，但会使用规则模式，质量会下降。适合快速测试。

## 总结

这种双API架构的优势：

1. **专业分工** - 各取所长，Claude处理图像，DeepSeek处理文本
2. **成本优化** - 文本用便宜的DeepSeek，图像才用Claude
3. **质量保证** - 两个都是专业领域的佼佼者
4. **灵活降级** - 可以单独使用，也可以不用AI

推荐配置：**两个API都配置**，获得最佳效果！
