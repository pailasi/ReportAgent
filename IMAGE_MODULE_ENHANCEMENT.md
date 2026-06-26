# 图像模块改进方案 - Image Module Enhancement

## 🎯 目标

将图像模块从"截图分析"升级为"完整的图像管理系统"，包括：
1. 理解截图内容
2. 决定插入位置
3. 实际插入截图
4. 生成流程图/示意图
5. 自动添加图注

---

## 📊 当前状况分析

### 现有功能

**MaterialOrganizer** (material_organizer_v3.py):
```python
def organize(code_files, screenshots):
    # ✅ 已实现
    for screenshot in screenshots:
        description = analyze_screenshot(screenshot)  # Vision API分析
        screenshot_info = {
            "file_name": "task1-1.png",
            "description": "IDA Pro界面截图...",
            "image_path": "/path/to/image"
        }
    return {"screenshots": screenshot_data}
```

**问题**:
- ❌ 只分析内容，不决定位置
- ❌ 不插入到报告中
- ❌ 不生成新图片

### 缺失功能

1. **位置决策**: 根据截图内容决定应该插入到哪个章节
2. **图片插入**: 在Word文档中实际插入图片
3. **图注生成**: 自动生成"图1-1: xxx"格式的图注
4. **流程图生成**: 根据实验步骤绘制流程图
5. **示意图生成**: 栈布局图、内存结构图等

---

## 🏗️ 新架构设计

### 模块重组

```
┌─────────────────────────────────────────────┐
│          ImageProcessor (增强版)             │
├─────────────────────────────────────────────┤
│  1. ImageAnalyzer (截图理解)                 │
│     - Vision API分析                         │
│     - 文件名推断                              │
│     - 内容分类                                │
│                                              │
│  2. ImageMatcher (位置决策)                  │
│     - 根据内容匹配章节                        │
│     - 确定插入顺序                            │
│     - 处理多张相关截图                        │
│                                              │
│  3. DiagramGenerator (图表生成)              │
│     - 流程图生成                              │
│     - 示意图生成                              │
│     - 表格生成                                │
│                                              │
│  4. ImageInserter (图片插入)                 │
│     - Word文档插入                            │
│     - 图注生成                                │
│     - 尺寸调整                                │
└─────────────────────────────────────────────┘
```

---

## 💡 详细设计

### 1. ImageAnalyzer - 截图理解（已有，需增强）

**功能**: 理解截图内容并分类

```python
class ImageAnalyzer:
    """截图分析器"""
    
    def analyze(self, image_path: str) -> Dict:
        """
        分析截图
        
        Returns:
            {
                "description": "IDA Pro加载固件的界面...",
                "category": "ida_load",  # 新增：分类
                "confidence": 0.9,       # 新增：置信度
                "keywords": ["IDA", "load", "ARM"],  # 新增：关键词
                "suggested_caption": "图1-1: IDA Pro加载固件"  # 新增：图注建议
            }
        """
        # Vision API分析
        description = self._vision_analyze(image_path)
        
        # 分类
        category = self._classify_screenshot(description)
        
        # 提取关键词
        keywords = self._extract_keywords(description)
        
        # 生成图注建议
        caption = self._generate_caption(category, description)
        
        return {
            "description": description,
            "category": category,
            "confidence": confidence,
            "keywords": keywords,
            "suggested_caption": caption,
            "image_path": image_path
        }
    
    def _classify_screenshot(self, description: str) -> str:
        """
        截图分类
        
        分类:
        - ida_load: IDA加载界面
        - ida_analysis: IDA分析界面
        - buffer_overflow: 缓冲区溢出
        - stack_layout: 栈布局
        - qemu_exec: QEMU执行
        - flag_result: Flag结果
        - terminal: 终端命令
        - code: 代码片段
        """
        # 基于关键词分类
        categories = {
            'ida_load': ['IDA', 'load', 'open', '加载'],
            'ida_analysis': ['IDA', 'function', 'disassembly', '反汇编'],
            'buffer_overflow': ['overflow', 'buffer', 'vuln', '溢出'],
            'stack_layout': ['stack', 'memory', 'layout', '栈'],
            'qemu_exec': ['QEMU', 'qemu', 'execution', '执行'],
            'flag_result': ['flag', 'Flag', 'FLAG', '成功'],
            'terminal': ['terminal', 'command', '终端', '命令'],
            'code': ['code', 'source', '代码']
        }
        
        for category, keywords in categories.items():
            if any(kw in description for kw in keywords):
                return category
        
        return 'general'
```

### 2. ImageMatcher - 位置决策（新增）

**功能**: 决定截图应该插入到哪个章节

```python
class ImageMatcher:
    """图片位置匹配器"""
    
    def match_to_sections(
        self, 
        analyzed_images: List[Dict], 
        template_sections: List[Dict]
    ) -> Dict[str, List[Dict]]:
        """
        将图片匹配到章节
        
        Args:
            analyzed_images: 分析后的图片列表
            template_sections: 模板章节列表
            
        Returns:
            {
                "IDA加载过程": [image1, image2],
                "缓冲区溢出分析": [image3],
                ...
            }
        """
        section_images = {}
        
        # 章节-图片类型映射
        section_category_map = {
            'IDA加载过程': ['ida_load'],
            '缓冲区溢出函数': ['ida_analysis', 'buffer_overflow'],
            '栈布局': ['stack_layout'],
            'QEMU执行': ['qemu_exec'],
            'Flag结果': ['flag_result'],
        }
        
        for section in template_sections:
            section_name = section['name']
            matched_images = []
            
            # 查找匹配的图片
            for img in analyzed_images:
                if self._is_match(section_name, img, section_category_map):
                    matched_images.append(img)
            
            if matched_images:
                section_images[section_name] = matched_images
        
        return section_images
    
    def _is_match(self, section_name: str, image: Dict, mapping: Dict) -> bool:
        """判断图片是否匹配章节"""
        # 1. 类型匹配
        for section_pattern, categories in mapping.items():
            if section_pattern in section_name:
                if image['category'] in categories:
                    return True
        
        # 2. 关键词匹配
        section_keywords = self._extract_section_keywords(section_name)
        image_keywords = image['keywords']
        
        overlap = set(section_keywords) & set(image_keywords)
        if len(overlap) >= 2:  # 至少2个关键词重合
            return True
        
        return False
```

### 3. DiagramGenerator - 图表生成（新增）

**功能**: 根据实验内容生成流程图、示意图

```python
class DiagramGenerator:
    """图表生成器"""
    
    def generate_flowchart(self, steps: List[str]) -> str:
        """
        生成流程图
        
        Args:
            steps: 实验步骤列表
            
        Returns:
            生成的图片路径
        """
        # 使用graphviz或matplotlib生成流程图
        import graphviz
        
        dot = graphviz.Digraph(comment='实验流程')
        dot.attr(rankdir='TB')
        
        # 添加节点
        for i, step in enumerate(steps):
            dot.node(f'step{i}', step)
        
        # 添加边
        for i in range(len(steps) - 1):
            dot.edge(f'step{i}', f'step{i+1}')
        
        # 渲染并保存
        output_path = f'temp/flowchart_{time.time()}.png'
        dot.render(output_path, format='png', cleanup=True)
        
        return output_path
    
    def generate_stack_diagram(self, buffer_size: int, return_address: str) -> str:
        """
        生成栈布局示意图
        
        Args:
            buffer_size: 缓冲区大小
            return_address: 返回地址
            
        Returns:
            生成的图片路径
        """
        import matplotlib.pyplot as plt
        import matplotlib.patches as patches
        
        fig, ax = plt.subplots(figsize=(6, 8))
        
        # 绘制栈结构
        stack_items = [
            ('Return Address', return_address, 'red'),
            ('Saved EBP', '0x...', 'orange'),
            (f'Buffer [{buffer_size} bytes]', '...', 'yellow'),
            ('Local Variables', '...', 'green'),
        ]
        
        y = 0
        for name, value, color in stack_items:
            height = 1 if 'Buffer' not in name else 2
            rect = patches.Rectangle((0, y), 4, height, 
                                     linewidth=2, edgecolor='black', 
                                     facecolor=color, alpha=0.5)
            ax.add_patch(rect)
            ax.text(2, y + height/2, f'{name}\n{value}', 
                   ha='center', va='center', fontsize=10)
            y += height
        
        ax.set_xlim(-0.5, 4.5)
        ax.set_ylim(-0.5, y + 0.5)
        ax.axis('off')
        ax.set_title('栈内存布局', fontsize=14, fontweight='bold')
        
        # 保存
        output_path = f'temp/stack_layout_{time.time()}.png'
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        return output_path
    
    def generate_memory_layout(self, layout_data: Dict) -> str:
        """
        生成内存布局图
        
        Args:
            layout_data: 内存布局数据
            {
                "segments": [
                    {"name": "Code", "start": "0x08000000", "size": "32KB"},
                    {"name": "Data", "start": "0x20000000", "size": "8KB"},
                    ...
                ]
            }
            
        Returns:
            生成的图片路径
        """
        # 使用matplotlib绘制内存布局
        # 实现类似上面的逻辑
        pass
```

### 4. ImageInserter - 图片插入（新增）

**功能**: 在Word文档中插入图片

```python
class ImageInserter:
    """图片插入器"""
    
    def insert_images(
        self, 
        doc: Document, 
        section_images: Dict[str, List[Dict]]
    ) -> Document:
        """
        在文档中插入图片
        
        Args:
            doc: Word文档对象
            section_images: {章节名: [图片列表]}
            
        Returns:
            修改后的文档
        """
        for section_name, images in section_images.items():
            # 找到章节位置
            section_para = self._find_section_paragraph(doc, section_name)
            if not section_para:
                continue
            
            # 在章节后插入图片
            insert_position = self._get_insert_position(doc, section_para)
            
            for i, image in enumerate(images):
                # 插入图片
                self._insert_image(
                    doc, 
                    insert_position + i*2,  # 每张图+图注占2段
                    image['image_path'],
                    image['suggested_caption']
                )
        
        return doc
    
    def _insert_image(
        self, 
        doc: Document, 
        position: int, 
        image_path: str, 
        caption: str
    ):
        """
        插入单张图片
        
        Args:
            doc: 文档对象
            position: 插入位置（段落索引）
            image_path: 图片路径
            caption: 图注
        """
        # 插入图片
        paragraph = doc.paragraphs[position]
        run = paragraph.add_run()
        
        # 调整图片尺寸
        from docx.shared import Inches
        run.add_picture(image_path, width=Inches(5))
        
        # 居中对齐
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # 插入图注
        caption_para = doc.add_paragraph(caption)
        caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption_para.style = 'Caption'  # 使用图注样式
    
    def _find_section_paragraph(self, doc: Document, section_name: str):
        """查找章节段落"""
        for para in doc.paragraphs:
            if section_name in para.text and para.style.name in ['Heading 1', 'Heading 2']:
                return para
        return None
    
    def _get_insert_position(self, doc: Document, section_para) -> int:
        """获取插入位置（章节后的第一个位置）"""
        section_index = doc.paragraphs.index(section_para)
        # 在标题后、内容段落前插入
        return section_index + 1
```

---

## 🔄 新的工作流程

### 整体流程

```python
# main.py 中的新流程

def generate_report(...):
    # ... 前面步骤不变 ...
    
    # Step 3: 整理素材（增强）
    logger.info("[3/6] 整理实验素材...")
    
    # 3.1 分析截图
    image_analyzer = ImageAnalyzer()
    analyzed_images = []
    for screenshot in screenshots:
        analyzed = image_analyzer.analyze(screenshot)
        analyzed_images.append(analyzed)
    
    # 3.2 匹配到章节
    image_matcher = ImageMatcher()
    section_images = image_matcher.match_to_sections(
        analyzed_images, 
        template_schema['sections']
    )
    
    # 3.3 生成必要的图表
    diagram_generator = DiagramGenerator()
    
    # 根据实验步骤生成流程图
    if guide_analysis.get('steps'):
        flowchart_path = diagram_generator.generate_flowchart(
            guide_analysis['steps']
        )
        # 添加到合适章节
        section_images['实验流程'] = [{
            'image_path': flowchart_path,
            'suggested_caption': '图: 实验流程图',
            'category': 'flowchart'
        }]
    
    # 如果是栈溢出实验，生成栈布局图
    if '栈' in guide_analysis.get('experiment_name', ''):
        stack_diagram = diagram_generator.generate_stack_diagram(
            buffer_size=64,
            return_address='0x08001234'
        )
        section_images['栈原始数字和栈示意图'] = [{
            'image_path': stack_diagram,
            'suggested_caption': '图: 栈内存布局示意图',
            'category': 'diagram'
        }]
    
    # Step 4: 生成内容
    logger.info("[4/6] 生成报告内容...")
    generated_content = content_generator.generate(...)
    
    # Step 5: 渲染报告
    logger.info("[5/6] 渲染最终报告...")
    temp_report = report_renderer.render(...)
    
    # Step 6: 插入图片（新增步骤）
    logger.info("[6/6] 插入图片和图表...")
    image_inserter = ImageInserter()
    final_doc = image_inserter.insert_images(
        Document(temp_report),
        section_images
    )
    final_doc.save(output_path)
    
    return output_path
```

### 方案A: 占位符方式（推荐）

```python
# ContentGenerator 中生成占位符
def generate_section_with_images(section_name, images):
    content = generate_text_content(section_name)
    
    # 如果该章节有图片，添加占位符
    if images:
        for img in images:
            content += f"\n\n[IMAGE_PLACEHOLDER: {img['suggested_caption']}]\n\n"
    
    return content

# ImageInserter 查找并替换占位符
def insert_images_by_placeholder(doc, section_images):
    for para in doc.paragraphs:
        if '[IMAGE_PLACEHOLDER:' in para.text:
            # 解析占位符
            caption = extract_caption(para.text)
            image = find_image_by_caption(caption, section_images)
            
            # 替换为实际图片
            replace_with_image(para, image)
```

### 方案B: 直接插入方式

```python
# ReportRenderer 渲染时直接插入
def render_with_images(template, content, images):
    doc = Document(template)
    
    # 替换文字内容
    replace_placeholders(doc, content)
    
    # 插入图片
    for section_name, imgs in images.items():
        section_para = find_section(doc, section_name)
        insert_after_section(doc, section_para, imgs)
    
    return doc
```

---

## 📈 预期效果

### 改进前

```
用户截图: task1-1.png, task1-2.png, ...
         ↓
系统分析: "IDA界面", "缓冲区溢出", ...
         ↓
报告结果: 只有文字描述，需要用户手动插入图片 ❌
```

### 改进后

```
用户截图: task1-1.png, task1-2.png, ...
         ↓
系统分析: "IDA界面", "缓冲区溢出", ...
         ↓
位置决策: task1-1 → "IDA加载过程"章节
         task1-2 → "缓冲区溢出"章节
         ↓
生成图表: 流程图、栈布局图
         ↓
自动插入: 在正确位置插入图片+图注
         ↓
报告结果: 完整的图文报告 ✅
```

---

## 🎯 实施计划

### Phase 1: 增强分析（1-2天）

- [ ] ImageAnalyzer添加分类功能
- [ ] ImageAnalyzer添加关键词提取
- [ ] ImageAnalyzer生成图注建议

### Phase 2: 位置匹配（1-2天）

- [ ] 实现ImageMatcher
- [ ] 章节-图片类型映射
- [ ] 关键词匹配算法

### Phase 3: 图表生成（2-3天）

- [ ] 流程图生成（graphviz）
- [ ] 栈布局图生成（matplotlib）
- [ ] 内存布局图生成

### Phase 4: 图片插入（2-3天）

- [ ] 实现ImageInserter
- [ ] Word文档图片插入
- [ ] 图注格式化
- [ ] 占位符替换

### Phase 5: 集成测试（1-2天）

- [ ] 端到端测试
- [ ] 多种场景测试
- [ ] 文档更新

**总计**: 7-12天

---

## 💡 技术选型

### 图片插入

**python-docx**: ✅ 推荐
```python
from docx import Document
from docx.shared import Inches

doc = Document()
doc.add_picture('image.png', width=Inches(5))
```

### 流程图生成

**graphviz**: ✅ 推荐
- 简单易用
- 输出质量高
- 支持多种格式

**替代**: mermaid (需要外部渲染)

### 示意图生成

**matplotlib**: ✅ 推荐
- 灵活强大
- 中文支持好
- 可以绘制各种图表

**替代**: PIL/Pillow (更底层)

---

## 🚀 快速原型

### 最小可行产品（MVP）

**目标**: 实现基础的图片插入功能

**功能**:
1. ✅ 分析截图并分类
2. ✅ 简单的位置匹配（基于文件名）
3. ✅ 在指定章节插入图片
4. ✅ 生成简单图注

**代码量**: ~300行

**时间**: 2-3天

---

## 📝 用户界面

### 命令行增强

```bash
python main.py \
  --template "./template.docx" \
  --guide "./guide.pdf" \
  --screenshots ./images/*.png \
  --auto-insert-images \       # 新增：自动插入图片
  --generate-diagrams \        # 新增：生成图表
  --output "report.docx"
```

### 配置文件

```yaml
# image_config.yaml
image_insertion:
  enabled: true
  max_width: 5.0  # inches
  caption_style: "Caption"
  
diagram_generation:
  flowchart: true
  stack_layout: true
  memory_layout: false
  
image_matching:
  confidence_threshold: 0.6
  fallback_to_manual: true
```

---

## 🎉 总结

### 核心价值

**改进前**:
- 用户需要手动插入7张截图
- 需要手动绘制流程图、示意图
- 需要手动编号和添加图注
- **额外工作量**: 30-60分钟

**改进后**:
- 系统自动插入所有图片
- 系统自动生成必要图表
- 系统自动添加图注
- **额外工作量**: 0-5分钟（检查）

**时间节省**: 再减少30-60分钟

### 建议实施

**推荐**: 先实施Phase 1-2（分析+匹配），再决定是否需要Phase 3-4（生成+插入）

**原因**:
1. Phase 1-2提供核心价值（知道图片该放哪）
2. Phase 3-4可以根据用户反馈决定
3. 分阶段降低风险

---

**这个方案符合你的期望吗？需要我开始实施吗？**
