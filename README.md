# 实验报告自动生成系统

## 功能
将实验报告模板、实验指导书、实验代码、实验截图自动整合生成符合格式要求的实验报告。

## 核心特性

- 🤖 **双AI架构** - Claude处理图像，DeepSeek处理文本，各取所长
- 📝 **忠实呈现** - 整理用户实际内容，不编造实验数据
- 🎯 **指导书驱动** - 通过指导书理解实验，无需深度分析代码
- 📐 **格式严格** - 模板克隆技术，完美保持原有样式
- 🔄 **模块化设计** - 6个独立模块，职责清晰易扩展
- 🖼️ **智能图像** - Vision API理解截图，自动生成流程图

## 系统架构

```
输入（文件夹或分开输入）
  ├── 实验报告模板 (docx/pdf)
  ├── 实验指导书 (docx/pdf) ──→ DeepSeek分析 ⚡
  ├── 实验代码 (py/java/cpp等)
  └── 实验截图 (png/jpg) ──→ Claude Vision理解 👁️
       ↓
  [6个模块处理]
       ↓
输出：完整的实验报告.docx
```

## 模块说明

1. **Template Parser**: 解析模板结构和格式要求
2. **Guide Analyzer**: 理解实验指导书内容（DeepSeek）⭐ 核心
3. **Material Organizer**: 整理代码和截图素材（Claude Vision for 截图）
4. **Content Generator**: 生成各章节内容（DeepSeek）
5. **Image Processor**: 处理图片和生成流程图
6. **Report Renderer**: 渲染最终报告文档

## API配置

本系统采用**双API架构**：

- **Claude API** 👁️ - 专门用于图像理解（Vision API）
- **DeepSeek API** ⚡ - 用于文本理解和生成

### 配置步骤

1. 复制配置文件模板：
```bash
cp .env.example .env
```

2. 编辑 `.env` 文件，填入API密钥：
```bash
# Claude API（用于图像理解）
ANTHROPIC_API_KEY=sk-ant-xxxxx

# DeepSeek API（用于文本生成）
DEEPSEEK_API_KEY=sk-xxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

3. API获取地址：
   - Claude: https://console.anthropic.com/
   - DeepSeek: https://platform.deepseek.com/

**注意**：两个API都是可选的，但推荐同时配置以获得最佳效果。详见 [API_CONFIG.md](./API_CONFIG.md)。

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 方式1：文件夹输入
```python
python main.py --input-folder ./experiment_materials
```

### 方式2：分开输入
```python
python main.py \
  --template ./template.docx \
  --guide ./guide.pdf \
  --code ./code.py \
  --screenshots ./screenshots/*.png
```

## 输出
生成的报告保存在 `output/` 目录下。
