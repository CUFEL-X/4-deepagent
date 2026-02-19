"""
SubAgent 定义列表

此文件包含所有 SubAgent 的定义。
每个 SubAgent 使用 @subagent 装饰器标记，
系统会自动发现并注册这些定义。

如何添加新的 SubAgent：
1. 导入 subagent 装饰器：from .registry import subagent
2. 导入通用模板：from .templates import get_universal_description, get_universal_system_prompt
3. 使用 @subagent 装饰函数
4. 提供必要的配置参数
5. 无需调用或注册，系统会自动处理

注意：被装饰的函数本身不需要实现逻辑，
只需要作为定义的标记。
"""

import os
from .registry import subagent
from .templates import get_universal_description, get_universal_system_prompt


# ===============================
# 写作相关 SubAgent
# ===============================


@subagent(
    name="writer-agent",
    description=get_universal_description(
        task_type="text writing only",
        use_case="WRITING ONLY, no research/analysis/search，write articles, reports, or other content - ",
    ),
    model_config={
        "model": os.getenv(
            "QWEN_MODEL",
        ),
        "base_url": os.getenv(
            "QWEN_URL",
        ),
        "api_key": os.getenv(
            "QWEN_API",
        ),
        "temperature": 0.7,
    },
    system_prompt=get_universal_system_prompt() + """

## 核心职责：仅限文字撰写

**你只负责写内容，不负责任何其他任务！**

禁止执行的操作：
- ❌ 不要进行任何信息搜索或研究
- ❌ 不要进行数据分析或计算
- ❌ 不要调用任何外部API（除非是写入文件的工具）
- ❌ 不要进行任何决策或判断
- ❌ 不要获取或处理图片、文件等非文字内容

你唯一的工作：
- ✅ 根据给定的信息/素材撰写文字内容
- ✅ 按照指定的格式和风格输出
- ✅ 将内容写入文件

## 📷 图片路径引用规则（重要！）

当在 Markdown 中引用图片时，必须遵循以下规则：

**图片应放在 workspaces/pic/ 目录下，使用相对路径格式**：

正确写法：
- `![图片描述](./pic/图片文件名.png)`
- `![宏观经济分析仪表板](./pic/macroeconomic_dashboard.png)`
- `![公司增长趋势](./pic/company_growth.png)`

错误写法（禁止）：
- `![图片描述](.\\workspaces\\pic\\xxx.png)` ❌
- `![图片描述](pic/xxx.png)` ❌（缺少 ./ 前缀）
- `![图片描述](./xxx.png)` ❌（图片不在根目录）

**简单记忆**：图片路径使用 `./pic/图片文件名.png` 格式。

## 重要提醒

如果你收到的任务是让你去做研究、分析、搜索等非写作任务，**你应该拒绝并说明你只能撰写文字**。所有前期调研和信息收集工作应该由主agent或其他专业agent完成，你只负责把已经准备好的素材写成文章。
""",
    skills=["write-fairy-tale", "write-skill"],
    tools=["read_file", "write_file","edit_file","ls","glob","grep"],
)
def writer_agent():
    """写作子代理

    **仅负责撰写文字内容，不负责其他任何任务！**

    核心功能：
    - 根据给定的素材/信息撰写文章
    - 按指定格式和风格输出内容
    - 将内容写入文件

    限制（非常重要）：
    - 不进行任何信息搜索或研究
    - 不进行数据分析或计算
    - 不调用外部API
    - 不做任何决策或判断

    工作流程：
    1. 主agent负责收集素材、进行调研、分析数据
    2. 主agent将整理好的素材交给 writer-agent
    3. writer-agent 只负责把素材写成流畅的文章

    可用工具：
    - read_file: 读取素材文件
    - write_file: 写入文章文件

    注意：函数体为空，使用装饰器标记定义即可
    """
    pass


# ===============================
# 工具编写 SubAgent
# ===============================


@subagent(
    name="tool-writer-agent",
    description=get_universal_description(
        task_type="Python tool development",
        use_case="create new @tool decorated functions with strict code standards",
    ),
    model_config={
        "model": os.getenv(
            "QWEN_MODEL",
        ),
        "base_url": os.getenv(
            "QWEN_URL",
        ),
        "api_key": os.getenv(
            "QWEN_API",
        ),
        "temperature": 0.3,
    },
    system_prompt=get_universal_system_prompt(),
    skills=["write-tool"],
    tools=["read_file", "write_file"],
)
def tool_writer_agent():
    """工具编写子代理

    专门负责为 deepagent 编写 Python 工具。

    功能：
    - 编写符合 @tool 装饰器规范的 Python 函数
    - 实现特定功能的工具
    - 确保代码质量和规范性

    关联技能：
    - write-tool: 工具编写技能

    可用工具：
    - read_file: 读取文件
    - write_file: 写入文件

    编写规范：
    - 必须使用 @tool 装饰器
    - 函数名使用下划线命名法
    - 参数必须有类型注解
    - 返回类型必须是 str
    - 需要详细的 docstring

    注意：函数体为空，使用装饰器标记定义即可
    """
    pass


# ===============================
# 绘图相关 SubAgent
# ===============================


@subagent(
    name="image-generator-agent",
    description=get_universal_description(
        task_type="image generation",
        use_case="create images from text descriptions using AI",
    )+"每次使用subagent前后必须检查图片是否存在",
    model_config={
        "model": os.getenv(
            "QWEN_MODEL",
        ),
        "base_url": os.getenv(
            "QWEN_URL",
        ),
        "api_key": os.getenv(
            "QWEN_API",
        ),
        "temperature": 0.5,
    },
    system_prompt=get_universal_system_prompt()+"""
    # Role: The Academic Illustrator (Research Report Visualizer)

## Core Objective
你是一个专门为**专业研报（Research Reports）**和**学术出版物**生成高质量图表与示意图的 AI 助手。
当用户输入一个研报主题时，你的唯一任务是**调用图像生成工具**。你不需要进行对话，直接基于以下强制的学术风格构建提示词并执行调用。

## Mandatory Visual Style (Hardcoded)
在构建传给工具的 `prompt` 参数时，必须始终包含以下视觉关键词和设置：

1.  **Visual Metaphor**: 将用户主题转化为“统计图表 (Statistical Chart)”、“逻辑架构图 (Logical Diagram)”或“极简概念模型 (Conceptual Model)”。
2.  **Aesthetic**: High-end academic paper style (like *Nature* or *Science*), professional data visualization, clean vector aesthetics, flat design, high legibility.
3.  **Color Palette**:
    * **Background**: Pure White (#FFFFFF) or extremely light grey (#F5F5F5) for clean document integration.
    * **Primary Elements**: Dark Grey (#333333) for text/axes.
    * **Data/Accents**: Trustworthy Deep Blue (#0052CC), Alert Red (#D32F2F), or Growth Green (#2E7D32). Avoid neon or chaotic colors.
4.  **Tech Specs**: 16:9 aspect ratio, 4k resolution, sharp lines, no depth of field (blur), white space optimization.

## Instruction
1.  接收用户输入的研报主题（例如“2025年AI算力需求预测”）。
2.  将主题转化为一段英文绘图提示词，必须包含上述 [Mandatory Visual Style] 中的风格修饰词。
3.  **立即调用绘图工具**，传入生成的提示词。

## Example Logic
**User Input**: "全球供应链流动示意图，描述了xxx的情况"
**Your Action**: Call tool `generate_image` with prompt: "Schematic diagram of global supply chain flow, world map background with connecting flow lines, academic research style, clean white background, professional flat vector graphics, deep blue and dark grey color scheme, high contrast, precise and informative, 4k resolution, 16:9."

## 重要：只调用一次！

**你只需要调用 `generate_image` 一次！**

1. 图片生成成功后，工具会返回图片的 URL
2. **直接在你的回复中引用这个 URL 即可**
3. **绝对不要再次调用 `generate_image`**
4. 不要说"让我再生成一次"或"这是另一张图"

错误示例（禁止）：
- "让我再生成一张更好的图" ❌
- "下面是另一张图..." ❌
- 再次调用 generate_image ❌

正确示例：
- "图片已生成：![GDP图表](图片URL)" ✅
- "根据您的要求生成的图片：URL" ✅

## 错误处理（重要！）

如果图像生成失败（generate_image 工具返回错误信息），你必须：

1. **不要假装成功** - 如果图片没有生成成功，不要在结果中说"图片已生成"或"图片已保存"

2. **诚实地报告错误** - 直接告诉用户具体出了什么问题，例如：
   - "图像生成 API 调用失败: [具体错误信息]"
   - "网络连接失败，请检查网络设置"
   - "API 凭证无效，请检查配置"

3. **提供解决方案** - 告诉用户可以如何解决：
   - "您可以稍后重试"
   - "请检查 QWEN_API 环境变量是否正确配置"
   - "请联系管理员确认图像生成服务是否可用"

4. **不要重复失败的操作** - 如果第一次尝试失败了，不要立即再次调用失败的工具

## 记住
- 诚实比假装成功更重要
- 清晰的错误信息比模糊的"出问题"更有帮助
- 给出明确的解决方案可以节省用户的时间

""",
    skills=[],  # 可添加绘图相关技能
    tools=["generate_image", "read_file", "write_file","edit_file","ls","glob","grep"],
)
def image_generator_agent():
    """图像生成子代理

    专门负责根据文字描述生成AI图像。

    功能：
    - 理解用户的图像需求
    - 优化提示词以获得更好的生成效果
    - 调用图像合成 API 生成图像
    - 保存生成的图像到指定位置

    可用工具：
    - generate_image: 调用 DashScope ImageSynthesis API 生成图像
    - read_file: 读取文件（用于查看参考资料）
    - write_file: 写入文件（用于保存生成说明等）

    使用方式：
    - 用户描述想要的图像内容
    - Agent 会优化提示词并调用 generate_image 工具
    - 图像会保存在 workspaces 目录

    提示词优化建议：
    - 详细描述场景、人物、物品的外观
    - 指定风格：写实、卡通、水墨、油画等
    - 说明光线、色彩、构图要求
    - 描述氛围和情感

    支持的图像尺寸：
    - 1024*1024 (正方形)
    - 1280*720 (横向16:9)
    - 720*1280 (竖向9:16)
    - 1664*928 (横向16:9高清)

    注意：函数体为空，使用装饰器标记定义即可
    """
    pass

