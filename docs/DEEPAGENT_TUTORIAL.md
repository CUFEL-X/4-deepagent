# DeepAgent 教学指南

## 前言

欢迎来到 DeepAgent 教学项目！

🤖**本课程背景**：上一讲我们学习了 Agent 基础 FunctionCall——从普通 LLM 进阶到能够调用函数的 Agent。这是 AI 应用的重要里程碑，Agent 开始具备了"行动能力"。

📖**本讲内容**：在 FunctionCall 的基础上，我们将进一步学习 DeepAgent——一个具备**自动规划能力**、**长期记忆**、**专业子代理**、**外部服务连接**和**技能**的完整 Agent 系统。

🚩 **本课终极挑战：** **如何从 0 到 1 搭建 “AI 宏观投资助手”？**——打造一个能够自主阅读网页（Fetch\WebSearch）、查询全球国家经济指标（WorldBank）、管理股票账户（StockAccount），并能自动撰写深度分析报告（Writer）的Deep Agent。


> **DeepAgent = FunctionCall Agent + Planning 规划能力 + Memory 记忆系统 + Subagent 子代理 + Backend 后端 + Skills 技能**

---

## 过渡：从 FunctionCall 到 DeepAgent

### 1.1 FunctionCall 的局限

在上一讲的 FunctionCall 阶段，我们学会了让 LLM 调用工具：

```python
from langchain.tools import tool

@tool
def get_weather(city: str) -> str:
    """获取城市天气"""
    return f"{city}的天气是晴天"

# LLM 收到用户问题后，决定调用这个函数
```

> **💡 关键思考：类型提示 (Type Hinting) 的重要性**
> 你可能注意到了 `def get_weather(city: str)` 中的 `: str`。这不仅仅是注释，而是给 Agent 的"硬性约束"。
> - **现状**：在 DeepAgent 中，我们只用简单的 Python 基本类型（str, int）。
> - **预告**：但在处理复杂的金融数据时（比如要求输出严格的 JSON 格式），光靠 `str` 是不够的。在**下一讲（NLP 自然语言处理）**中，我们将引入 **Pydantic** 库，它能像"模具"一样，强迫 Agent 输出精准的结构化数据，而不是随意的自然语言。

但 FunctionCall 存在明显局限：

| 问题 | 描述 |
|------|------|
| **单步执行** | 只能执行单个工具调用，无法处理复杂任务 |
| **无记忆能力** | 每次对话都是全新的，无法记住用户偏好 |
| **缺乏规划** | 不会主动分解任务、制定步骤 |
| **工具固定** | 新增工具需要修改代码，灵活性差 |

### 1.2 DeepAgent 的解决方案

DeepAgent 在 FunctionCall 的基础上，引入了五大核心能力，形成一个完整的 Agent 系统：

![从FunctionCall到DeepAgent](pics/从functioncall到deepagent.png)

**核心能力说明：**

1. **Planning（规划能力）**：Agent 能够自动分解复杂任务为多个步骤，制定执行计划

2. **Memory（记忆系统）**：跨会话持久化存储，记住用户偏好和上下文

3. **SubAgent（子代理）**：支持专业化的子代理，处理特定领域任务

4. **Backend（后端）**：提供文件系统访问能力，支持工具读取、写入和搜索文件

5. **Skills（技能）**：通过类似目录一样的渐进式披露，传入指定的工作流程并减少上下文开销

这五种能力建立在 FunctionCall Agent 的基础之上，使 DeepAgent 从"被动回答问题"升级为"主动完成任务"的智能代理。

---

## 第一部分：DeepAgent 极简入门

从最少的代码开始，逐步理解 DeepAgent 的核心概念。


在开始使用 DeepAgent 之前，需要配置运行环境。本框架依赖 **uv**（Python 包管理器）和 **Node.js**（MCP 服务运行器）。

1. 安装 Node.js 和 uv


| 系统 | 安装命令 |
|------|----------|
| **Windows** | `powershell -ExecutionPolicy Bypass -c "irm https://gitee.com/wangnov/uv-custom/releases/download/0.10.2/uv-installer-custom.ps1 \| iex"` |
| **macOS** | `curl -LsSf https://gitee.com/wangnov/uv-custom/releases/download/0.10.2/uv-installer-custom.sh \| sh` |
| **Linux** | `curl -LsSf https://gitee.com/wangnov/uv-custom/releases/download/0.10.2/uv-installer-custom.sh \| sh` |

> 以上为国内镜像版，规避网络问题

**验证安装**：
```bash
# 检查 uv 版本
uv --version

# 检查 node 版本
node --version
```

2.  配置 LLM 凭证

在项目根目录创建 `.env` 文件，配置 LLM API 凭证：

```bash
# LLM 配置（必需）
IMAGE_MODEL="qwen-image-plus"  # 图像生成模型名称
QWEN_MODEL="qwen-plus" # 语言模型名称
QWEN_API="你的API密钥" # 需要在阿里百炼大模型平台注册免费领取额度
QWEN_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
BOCHA_API_KEY="你的Bocha搜索API密钥" # 需要在https://open.bochaai.com/ 注册免费领取额度
```
3. 安装 Python 依赖

```bash
# 在项目目录内运行安装项目依赖
uv sync
```

### 1.1 构建 DeepAgent并添加Tool

Tool 是 Agent 的"手"，让它能够执行具体操作：
<details>
<summary>点击展开：完整代码示例</summary>

```python
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
from langchain.tools import tool
from dotenv import load_dotenv
import os

load_dotenv()

QWEN_MODEL = os.getenv("QWEN_MODEL")
QWEN_API = os.getenv("QWEN_API")
QWEN_URL = os.getenv("QWEN_URL")

# 1. 定义工具（模拟查询公司信息）
@tool
def get_company_profile(company_name: str) -> str:
    """获取公司基础信息（名称、成立时间、创始人、核心业务等）"""
    # 实际项目中，这里会调用数据库或 API
    return f"{company_name}成立于2019年，是一家专注于人工智能技术的创新公司..."

# 2. 创建模型
model = ChatOpenAI(
    model=QWEN_MODEL,
    api_key=QWEN_API,
    base_url=QWEN_URL,
    temperature=0,
)

# 3. 创建 Agent
agent = create_deep_agent(
    model=model,
    tools=[get_company_profile]  # ← 添加工具
)

# 4. 调用 Agent（Agent 会自动调用 tool）
result = agent.invoke({"messages": [("user", "请查询深空智能公司的信息")]})
print(result["messages"][-1].content)
```

</details>

### 1.2 添加 backend 和 store
**为什么需要 backend 和 store？**

| 组件 | 作用 | 类比 |
|------|------|------|
| `backend` | 提供文件操作能力，Skill 通过它读取 `skills/` 目录 | 像"文件系统"，让 Agent 能读取 Skill 文件 |
| `store` | 提供记忆，让 Agent 能够记住和学习 Skill | 像"大脑"，存储 Skill 知识 |

如果要使用 **Skill**，必须配置 `backend` 和 `store`！

<details>
<summary>点击展开：完整代码示例</summary>

```python
# 重新创建 Agent，添加 backend 和 store
from deepagents.backends import CompositeBackend, FilesystemBackend
from langgraph.store.memory import InMemoryStore
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
from langchain.tools import tool

from pathlib import Path
from dotenv import load_dotenv , find_dotenv
import os


load_dotenv()

QWEN_MODEL = os.getenv("QWEN_MODEL")
QWEN_API = os.getenv("QWEN_API")
QWEN_URL = os.getenv("QWEN_URL")

# 定义项目路径
root = Path(find_dotenv()).parent
print(" 项目根目录是："+str(root))

MEMORY_DIR = (root / "memories").as_posix()
SKILLS_DIR = (root / "skills").as_posix()
WORKSPACE_DIR = (root / "workspaces").as_posix()

USER_PREFER_DIR= "/memory/user_preferences.md"

print(" Memory 目录是："+MEMORY_DIR)
print(" Skill 目录是："+SKILLS_DIR)
print(" Workspace 目录是："+WORKSPACE_DIR)
print(" 用户偏好保存在："+USER_PREFER_DIR)


# 1. 定义工具
@tool
def get_company_profile(company_name: str) -> str:
    """获取公司基础信息"""
    return f"{company_name}成立于2019年，是一家专注于AI技术的创新公司..."

# 2. 创建模型
model = ChatOpenAI(
    model=QWEN_MODEL,
    api_key=QWEN_API,
    base_url=QWEN_URL,
    temperature=0,
)

# 3. 创建复合 Backend（支持多目录）
composite_backend = CompositeBackend(
    default=FilesystemBackend(root_dir=root, virtual_mode=True),
    routes={
        "/memories/": FilesystemBackend(root_dir=MEMORY_DIR, virtual_mode=True),
        "/skills/": FilesystemBackend(root_dir=SKILLS_DIR, virtual_mode=True),
        "/workplace/": FilesystemBackend(root_dir=WORKSPACE_DIR, virtual_mode=True)
    },
)
store = InMemoryStore()

# 4. 创建 Agent
agent = create_deep_agent(
    model=model,
    tools=[get_company_profile],
    memory=["/memory/user_preferences.md"],
    backend=composite_backend,
    store=store,
)

# 普通输出方法（非实时更新）
# result = agent.invoke({"messages": [("user", "请问你之前的memory中用户有什么偏好")]})
# print(result["messages"][-1].content)


#流式输出方法（实时更新）
inputs = {"messages": [("user", "请问你之前的memory中用户有什么偏好")]}

for msg, metadata in agent.stream(inputs, stream_mode="messages"):
    if msg.content and not isinstance(msg.content, list):
        print(msg.content, end="", flush=True)
```

</details>

**与 FunctionCall 的区别**：在 DeepAgent 中，工具的注册和使用方式更自动化，Agent 会自动决定何时调用工具。

### 1.3 添加 Skill

Skill 是 Agent 的"大脑"，告诉它遇到某类任务该怎么做。

> **Skill vs Tool**：
> - **Tool**：做具体操作（查询公司信息、写入文件）
> - **Skill**：提供操作指南（"当需要分析公司时，按以下步骤..."）

**Skill 的结构**：

一个完整的 Skill 由以下部分组成：

1. **必需文件**：SKILL.md —— 告诉 Agent 遇到这类任务该怎么做
2. **可选目录**：references/ —— 存放参考资料，如使用指南、模板文档等

**创建 Skill 目录**：

```bash
mkdir -p skills/analyze-company/references
touch skills/analyze-company/SKILL.md
```

**SKILL.md 示例**：

```markdown
---
name: analyze-company
description: 分析公司的基础信息。当用户需要了解某家公司时使用。
---

# 公司分析技能

当需要分析公司时，请按以下步骤进行：

1. 使用 `get_company_profile` 工具获取公司信息
2. 分析公司业务和发展状况
3. 给出总结建议
```

**创建带 Skill 的 Agent**：

<details>
<summary>点击展开：完整代码示例</summary>

```python
from deepagents.backends import CompositeBackend, FilesystemBackend
from langgraph.store.memory import InMemoryStore
from pathlib import Path
from dotenv import load_dotenv , find_dotenv

from pathlib import Path
import os
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
from langchain.tools import tool

load_dotenv()

QWEN_MODEL = os.getenv("QWEN_MODEL")
QWEN_API = os.getenv("QWEN_API")
QWEN_URL = os.getenv("QWEN_URL")

# 0. 定义项目路径
root = Path(find_dotenv()).parent
print(" 项目根目录是："+str(root))

MEMORY_DIR = (root / "memories").as_posix()
SKILLS_DIR = (root / "skills").as_posix()
WORKSPACE_DIR = (root / "workspaces").as_posix()

USER_PREFER_DIR= "/memory/user_preferences.md"

print(" Memory 目录是："+MEMORY_DIR)
print(" Skill 目录是："+SKILLS_DIR)
print(" Workspace 目录是："+WORKSPACE_DIR)
print(" 用户偏好保存在："+USER_PREFER_DIR)


# 1. 定义工具
@tool
def get_company_profile(company_name: str) -> str:
    """获取公司基础信息"""
    return f"{company_name}成立于2019年，是一家专注于AI技术的创新公司..."

# 2. 创建模型
model = ChatOpenAI(
    model=QWEN_MODEL,
    api_key=QWEN_API,
    base_url=QWEN_URL,
    temperature=0,
)

# 3. 创建复合 Backend（支持多目录）
composite_backend = CompositeBackend(
    default=FilesystemBackend(root_dir=root, virtual_mode=True),
    routes={
        "/memories/": FilesystemBackend(root_dir=MEMORY_DIR, virtual_mode=True),
        "/skills/": FilesystemBackend(root_dir=SKILLS_DIR, virtual_mode=True),
        "/workplace/": FilesystemBackend(root_dir=WORKSPACE_DIR, virtual_mode=True)
    },
)
store = InMemoryStore()

# 4. 创建 Agent（传入 Skill 文件路径）
agent = create_deep_agent(
    model=model,
    tools=[get_company_profile],
    skills=["/skills/analyze-company/SKILL.md"],  # ← Skill 文件路径
    memory=["/memories/user_preferences.md"],
    backend=composite_backend,
    store=store,
)

# 5. 调用 Agent
inputs = {"messages": [("user", "请读取一下你的analyze-company的SKILL")]}

for msg, metadata in agent.stream(inputs, stream_mode="messages"):
    if msg.content and not isinstance(msg.content, list):
        print(msg.content, end="", flush=True)
```

</details>

### 1.4 添加 SubAgent

SubAgent 是专业化的子代理，处理特定任务：

```python
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
from dotenv import load_dotenv
import os

load_dotenv()

QWEN_MODEL = os.getenv("QWEN_MODEL")
QWEN_API = os.getenv("QWEN_API")
QWEN_URL = os.getenv("QWEN_URL")

# 创建模型
model = ChatOpenAI(
    model=QWEN_MODEL,
    api_key=QWEN_API,
    base_url=QWEN_URL,
    temperature=0,
)

# 1. 创建子 Agent（专业写手）
writer_agent = {
    "model": model,
    "name": "writer-agent",
    "description": "用于撰写文字",
    "system_prompt": "你是一个专业作家，负责根据材料撰写报告"
}

# 2. 创建主 Agent（包含子 Agent）
agent = create_deep_agent(
    model=model,
    subagents=[writer_agent],  # ← 传入子 Agent 列表
)

# 3. 调用 Agent（会自动分派任务给子 Agent）
result = agent.invoke({"messages": [("user", "直接回答我，不要调用任何工具,你有什么subagent？")]})
print(result["messages"][-1].content)

```

**SubAgent 的优势**：
- **专业化**：每个 SubAgent 专注特定领域
- **隔离性**：复杂任务不会污染主 Agent 的上下文
- **可复用**：SubAgent 可以被多次调用

---


## 第二部分：Cufel-DeepAgent 快速使用


### 2.1 cufel-deepagent 简介

**cufel-deepagent** 是基于 LangChain DeepAgent 深度定制的框架，在其基础上集成了：

| 模块 | 作用 |
|------|------|
| **Skill 系统** | 轻量化的知识包，即插即用 |
| **MCP 适配器** | 支持 Model Context Protocol 自动解析 |
| **CLI** | 命令行交互界面 |
| **REPL** | 交互式对话模式（Read-Eval-Print Loop） |
| **HITL** | Human in the Loop，工具调用审核机制 |
| **会话管理** | 会话隔离和持久化管理 |

![CUFEL-DEEPAGENT介绍.png](pics/CUFEL-DEEPAGENT介绍.png)


>**看不懂? 没关系! 我们会在第三部分详细讲解，现在只需要保证项目能够运行**

> **为什么用 cufel-deepagent 教学？**
> 它提供了开箱即用的体验，类似于 Claude Desktop 的 MCP Host 级别便捷性，同时保持了高度可扩展性。
> 不需要额外撰写langchain-mcp-adapter对mcp tools，resource和propmt进行解析
> 保留了最简洁的tool、subagent、skill和mcp的接入方式
> 添加了适配deepagent的系统提示词和Few-Shot样例，省去繁琐的调试流程

### 2.2 环境配置

在开始使用 DeepAgent 之前，需要配置运行环境。以防万一，我们再复习一遍。本框架依赖 **uv**（Python 包管理器）和 **Node.js**（MCP 服务运行器）。

#### 2.2.1 安装 Node.js 和 uv



| 系统 | 安装命令 |
|------|----------|
| **Windows** | `irm https://astral.sh/uv/install.ps1 \| iex` |
| **macOS** | `brew install uv && brew install node` |
| **Linux** | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

**验证安装**：
```bash
# 检查 uv 版本
uv --version

# 检查 node 版本
node --version
```

> 💡 **提示**：uvx 是 uv 工具集中的一个命令，用于直接运行 Python 包而无需安装（类似 Node.js 的 npx）。



#### 2.2.2 配置 LLM 凭证

在项目根目录创建 `.env` 文件，配置 LLM API 凭证：

```bash
# LLM 配置（必需）
QWEN_MODEL="qwen-plus"
QWEN_API="你的API密钥"
QWEN_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"

# 可选配置
# BOCHA_API_KEY="你的Bocha搜索API密钥"
```

> ⚠️ **必需凭证**：`QWEN_MODEL`、`QWEN_API`、`QWEN_URL`
>
> 本框架默认使用阿里云 Qwen 模型，如需使用其他模型请参考第 7 部分进阶内容。

#### 2.2.3 安装 Python 依赖

```bash
# 安装项目依赖,在项目目录内运行
uv sync
```

**环境准备完成！现在可以运行 Agent 了。**

### 2.3 三种使用方式对比

| 方式 | 命令 | 适用场景 |
|-----|------|---------|
| 默认单轮 | `uv run main.py --run "你有什么能力？"` | 快速测试 |
| 自定义问题 | `uv run main.py --run "问题"` | 集成到其他系统 |
| 交互模式 | `uv run main.py --interactive` | 多轮对话、实时调试 |
|交互模式（指定对话记录）|`uv run  main.py -i -c "对话名称"`  |多轮对话、对话记录彼此隔离|

> ❗️交互模式中，对话记录保存在`memories\conversation_history.json`

> 📖 **示例对话体验**：项目提供了一个完整的示例对话，展示 Agent 的多轮交互能力：
> ```bash
> # 进入示例对话（会自动加载预置的对话历史）
> uv run main.py -i -c "example"
> ```
> **示例内容**：中美宏观经济分析报告撰写（含配图）、股票/黄金账户管理、深空智能公司分析报告
>
> 💡 **提示**：使用 `-c example` 会加载 `memories/conversation_history_example.json` 作为初始对话，你可以从中途继续对话。

---

## 第三部分：理解核心概念

### 3.1 Tool、MCP、Skill —— 一句话理解

| 概念 | 一句话理解 | 类比 | 本质 |
|-----|-----------|------|------|
| **Tool** | 执行具体操作 | "**工具箱**" | 原子函数 |
| **MCP** | 连接外部世界 | "**感官**" | 外部服务协议 |
| **Skill** | 知道怎么做 | "**帮助手册**" | 知识包 |

![工具技能MCP区别和联系](pics/工具技能mcp区别和联系.png)


### 3.2 Skill 的设计原则

**为什么需要 Skill？**

在 FunctionCall 阶段，Agent 只能执行简单的工具调用。但复杂任务需要**步骤化**的指导：

```
用户: "帮我写一篇技术博客"

FunctionCall 阶段：
  Agent: "好的，我调用 write_file 工具"
  结果: 生成一篇空白的博客...

DeepAgent + Skill 阶段：
  Agent: "我有一个 industry-research-with-image 技能，让我读取它的指南"

  Skill 告诉 Agent:
 1. 先确定博客主题和目标读者
  2. 收集相关资料和数据
  3. 设计文章结构
  4. 撰写内容
  5. 添加配图
  6. 校对和修改

  结果: 一篇完整的技术博客
```

#### 3.2.1 Skill 的渐进式披露设计

Skill 采用三层设计来管理上下文：

<details>
<summary>点击展开：渐进式披露三层架构图</summary>

```
┌─────────────────────────────────────────────────────┐
│  Layer 1: Metadata (元数据)                         │
│  - name: 技能名称                                    │
│  - description: 触发条件和用途                       │
│  始终加载 (~100 words)                              │
└─────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────┐
│  Layer 2: SKILL.md Body (正文)                     │
│  - 核心工作流程                                     │
│  - 关键步骤说明                                     │
│  仅在技能触发时加载 (<5k words)                     │
└─────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────┐
│  Layer 3: Bundled Resources (捆绑资源)              │
│  - scripts/: 可执行脚本                             │
│  - references/: 参考文档                            │
│  - assets/: 素材文件                                │
│  按需加载 (无限)                                    │
└─────────────────────────────────────────────────────┘
```

</details>

> **🤔 深度思考：如果我有 10,000 个 Skill 怎么办？**
> 目前我们依靠 Agent 阅读存放有 skill 的目录来决定用哪个。但如果目录或知识文档成千上万，Agent 的"大脑容量"（Context Window）装不下怎么办？
> - **现有方案**：DeepAgent 目前依靠简单的文本匹配，也就是 Agent 根据文字进行主观判断。
> - **未来方案**：在**第六讲（RAG 检索增强生成）**中，我们将学习**"向量化（Embedding）"**技术。它能将文字转化为"数字坐标"，让 Agent 像在图书馆查索引一样，瞬间在海量数据中通过"语义相似度"找到答案，而不需要通读全文。

#### 3.2.3 如何配置Skill
将skill文件放置在项目根目录下的`skills`文件夹内即可

```
#skill文件示例结构如下
skill-name/
├── SKILL.md                 # 必需：元数据 + 操作指南
├── scripts/                 # 可选：可执行脚本
│   └── process.py
├── references/             # 可选：参考文档
│   └── guide.md
└── assets/                 # 可选：素材文件
    └── template.docx
```



### 3.3 什么是 MCP？

**MCP（Model Context Protocol）** 是连接外部服务的标准化协议，让 Agent 能够与外部信息进行交互。

> **类比**：如果 Tool 是 Agent 的"手"，MCP 就是 Agent 的"眼睛"——它让 Agent 能够"看见"和"接入"外部世界。

MCP 有 **三大组件**：

| 组件 | 作用 | 装饰器 |
|-----|------|-------|
| **Tools** | Agent 可以调用的操作 | `@mcp.tool()` |
| **Resources** | Agent 可以读取的数据 | `@mcp.resource()` |
| **Prompts** | Agent 可以使用的提示模板 | `@mcp.prompt()` |



---
#### MCP Server 和 MCP Client 的区别与联系

MCP 采用**客户端-服务器架构**，两个角色相互配合：

| 角色 | 说明 | 类比 |
|-----|------|------|
| **MCP Server** | 提供具体服务的端，封装了外部能力 | 像"餐厅后厨"，实际做菜 |
| **MCP Client** | 消费服务的端，连接并使用 Server | 像"顾客/服务员"，点餐并接收菜品 |

**本项目中的角色**：
- **DeepAgent 是 MCP Client**：负责连接和管理多个 MCP Server
- **fetch、worldbank 等是 MCP Server**：提供网页抓取、经济数据等具体服务

**关系特点**：
- **一对多**：一个 Client 可以同时连接多个 Server
- **标准化**：通过统一协议通信，Server 可以被任何 Client 使用
- **解耦**：Server 独立运行，Client 按需连接

#### Transport 传输方式：stdio 与其他方式

MCP 支持多种通信方式（transport）：

| 方式 | 全称 | 适用场景 | 特点 |
|-----|------|---------|------|
| **stdio** | Standard Input/Output | 本地进程通信 | 简单、无需网络、本项目默认 |
| **sse** | Server-Sent Events | 远程服务 | 单向推送，适合实时数据 |
| **websocket** | WebSocket | 双向实时通信 | 低延迟，适合高频交互 |

**为什么本项目使用 stdio？**
1. **简单易用**：本地运行，无需配置网络端口
2. **隔离性好**：每个 MCP Server 是独立进程，崩溃不影响主程序
3. **即开即用**：通过 `uvx`/`npx` 直接运行，零配置
4. **教学友好**：学生无需理解网络编程概念

stdio 方式的工作流程：
```
DeepAgent (Client)          MCP Server (如 worldbank)
        |                              |
        |--- 启动子进程 -------------->|
        |      (command: npx)          |
        |                              |
        |<-- 通过 stdin/stdout 通信 -->|
        |      (JSON-RPC 格式)         |
        |                              |
        |--- 发送工具调用请求 -------->|
        |<-- 返回执行结果 --------------|
```

---

### 3.3.1 何时使用 MCP，何时写 Python 代码？

这是一个常见的架构决策问题。核心矛盾是：**标准化带来的通用性** vs **协议层带来的性能损耗**。

#### 一句话理解

| 方式 | 隐喻 | 特点 |
|-----|------|------|
| **Python Tool** | 连通器 | 同进程，数据直接传递，零开销 |
| **MCP** | 传送带 | 跨进程，JSON 序列化传输，有延迟 |

#### 决策对比表

| 场景 | 推荐方式 | 原因 |
|-----|---------|------|
| **异构语言**（Python 调用 Go/Rust 工具） | MCP | 跨语言通信 |
| **需要复用**（多个项目/用户共用） | MCP | 一次编写，到处运行 |
| **安全隔离**（高危操作需要沙箱） | MCP | 独立进程，权限可控 |
| **高频计算**（循环调用上千次） | Python Tool | MCP 序列化开销无法接受 |
| **复杂对象**（DataFrame/大文件） | Python Tool | JSON 传输效率太低 |
| **快速原型**（50 行代码验证） | Python Tool | MCP 配置太重 |

#### 本项目实例

| 组件 | 类型 | 原因 |
|-----|------|------|
| web_search | Python Tool | 简单函数，快速实现 |
| fetch MCP | MCP | 复用社区工具，标准化接口 |
| 股票行情 MCP | MCP | 外部 I/O，需要网络和隔离 |

#### 决策流程

```
新功能 → 需要给其他项目用？ → 是 → MCP
         ↓否
       复杂度高？ → 是 → MCP
         ↓否
       高频/大数据？ → 是 → Python Tool
         ↓否
       → Python Tool
```

---

### 3.3.2 如何配置 MCP 服务？

#### 配置格式解析

MCP 服务器在 `src/cufel_deepagent/mcp/mcp.py` 中配置：

**文件路径**：`src/cufel_deepagent/mcp/mcp.py`

<details>
<summary>点击展开 fetch MCP 配置详解</summary>

```python
# MCP_SERVERS_CONFIG 字典定义了所有可用的 MCP 服务器
# 框架启动时会自动连接这些服务器并获取其工具/资源/提示词
MCP_SERVERS_CONFIG = {
    "fetch": {
        # command: 运行 MCP 服务器的命令
        # "uvx" 是 Python 包运行器，类似 Node.js 的 npx
        # 作用：自动下载并运行 PyPI 包，无需预先 pip install
        "command": "uvx",

        # args: 传递给命令的参数列表
        # "mcp-server-fetch" 是 PyPI 上的包名
        # 这会运行：uvx mcp-server-fetch
        "args": ["mcp-server-fetch"],

        # transport: 通信协议
        # "stdio" 表示使用标准输入输出进行本地进程通信
        # 可选值："stdio" | "sse" | "websocket"
        "transport": "stdio",
    }
}
```

</details>

#### 其中的uvx、npx 是什么意思？

| 命令 | 来源 | 作用 | 使用场景 |
|-----|------|------|---------|
| **uvx** | Python (uv 工具) | 运行 PyPI 包而无需安装 | Python MCP 服务器 |
| **npx** | Node.js (npm) | 运行 npm 包而无需全局安装 | Node.js MCP 服务器 |
| **python** | Python 解释器 | 直接运行本地 Python 脚本 | 自定义 MCP 服务器 |

**为什么要用 uvx/npx？**
- **零安装体验**：无需 `pip install` 或 `npm install`，自动下载运行
- **环境隔离**：每个包独立运行，无版本冲突
- **教学友好**：学生无需管理依赖，配置即可使用

#### 添加新的 MCP 服务器步骤

以添加 fetch MCP 为例：

**步骤 1**：在 `MCP_SERVERS_CONFIG` 字典中添加新条目

```python
MCP_SERVERS_CONFIG = {
    # ... 其他服务器
    "fetch": {
        "command": "uvx",              # 使用 Python 包运行器
        "args": ["mcp-server-fetch"],  # PyPI 包名
        "transport": "stdio",
    },
}
```

**步骤 2**：确保本地环境有对应运行器
- Python 包：`pip install uv` 或 `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Node.js 包：`npm install -g npx`（通常随 Node.js 安装）

**步骤 3**：重启 Agent，框架会自动连接新 MCP 服务器

#### MCP 信息自动注入系统提示词

cufel-deepagent 框架会自动将所有 MCP 服务器的信息注入到 Agent 的系统提示词中，包括：

| 信息类型 | 内容 |
|---------|------|
| **服务器列表** | 已配置的 MCP 服务器名称和启动命令 |
| **可用工具** | 所有 MCP 工具及其描述 |
| **可用资源** | MCP Resource 的 URI 和描述 |
| **可用提示词** | MCP Prompt 的名称和内容 |

**文件**：`src/cufel_deepagent/mcp/mcp_resources_prompts.py`

```python
# 系统启动时会自动调用这些函数，将 MCP 信息注入提示词
from cufel_deepagent.mcp import get_mcp_all_info_for_prompt

# 生成完整的 MCP 信息描述
mcp_info = get_mcp_all_info_for_prompt()
# 返回格式：
# ## MCP 服务器总览
# ### 已配置的服务器
# - fetch: `uvx mcp-server-fetch`
# - worldbank: `npx worldbank-mcp`
#
# ### 可用的 MCP 工具
# fetch:
#   - `fetch`: 获取网页内容
#   - `parse_pdf`: 解析 PDF 文档
# worldbank:
#   - `get-countries`: 获取国家列表
#   - `get-indicator`: 获取经济指标
#
# ### 可用的 MCP 资源 (Resources)
# - `resource://name`: 描述
#
# ### MCP 提示词 (Prompts)
# - `name`: 描述
#   内容预览...
```

这种设计让 Agent 能够：
1. **知道有哪些 MCP 服务可用**
2. **了解每个工具的功能和用法**
3. **正确选择和使用 MCP 资源/提示词**
4. **无需阅读代码即可掌握 MCP 能力**

---





### 3.4 三者如何协作？

```
用户请求："分析中国和美国的经济对比"
         ↓
    Agent 理解意图（调用 Skill）
         ↓
    Skill 指导："使用 worldbank MCP 获取 GDP 数据"
         ↓
    MCP 连接世界银行（获取数据）
         ↓
    Tool 执行具体操作（处理数据）
         ↓
    返回结果给用户
```

---

### 3.5 综合示例：撰写公司研究报告

为了更好地理解 Tool、MCP、Skill、SubAgent 如何协同工作，我们来看一个完整的示例：使用各种组件协同完成'带图公司研究报告'的撰写。

#### 3.5.1 场景描述

我们刚刚搭建好了 DeepAgent，但它目前还只是一个"空壳"——什么也不会。

作为一名金融实习生，我需要经常撰写"公司研究报告"。具体来说，我希望 DeepAgent 能帮我：

1. **【基础信息整理】** 获取公司的基本面信息和财务数据
   > 💡 注：目前使用的是框架内置的虚构示例数据（analyze-company），仅供格式参考，不是真实上市公司数据

2. **【补充外部信息】** 搜索真实的行业动态、市场趋势、相关政策
   > 💡 虽然公司是虚构的，但所处行业是真实的，可以通过网络搜索获取真实行业背景

3. **【增强可读性】** 为报告配上简单的业务示意图或概念图，让报告看起来更专业

但问题是：DeepAgent 现在"手无寸铁"，我们需要一步步教它：
- 使用 **analyze-company** skill 中配置的 `get_company_info` 等工具获取公司内部数据（虚构示例数据）
- 使用 **web_search Tool** 搜索真实的外部行业信息
- 使用 **image-generator-agent SubAgent** 生成配图
- 最后用 **industry-research-with-image Skill** 将整个流程编排起来

> 💡 **Skill vs Tool 的关系**：Skill 是"指导手册"，告诉 Agent 应该按什么步骤执行任务；Tool 是"具体工具"，实际执行数据获取等操作。例如 analyze-company skill 会指导 Agent 调用 `get_company_info`、`get_financial_data` 等工具来获取数据。

这正是本示例要解决的问题：如何让 DeepAgent 从"零基础"成长为会写"带图公司研究报告"的小助手。

#### 3.5.2 MCP：fetch MCP（网页内容获取）

**功能**：获取网页内容，读取互联网上的公开资料和行业信息

**文件路径**：`src/cufel_deepagent/mcp/mcp.py`

<details>
<summary>点击展开 fetch MCP 配置代码</summary>

```python
MCP_SERVERS_CONFIG = {
    # 其他服务器配置...

    "fetch": {
        # 使用 uvx 运行 Python 包
        # 功能：将任意网页 URL 的内容转换为 Markdown 格式
        # 提供工具：获取网页正文、标题、链接等内容
        "command": "uvx",
        "args": ["mcp-server-fetch"],
        "transport": "stdio",
    },
}
```

</details>

**关键说明**：
- `fetch` MCP 提供网页内容抓取能力
- 可将任意网页 URL 转换为 Markdown 格式的文本
- 用于获取行业网站、新闻页面、公司官网等公开信息
- 注意❗️：部分网站包括反爬虫机制，此时fetch会失败
- 用法示例：Agent 会自动调用 `fetch` 工具获取指定 URL 的内容

> **⚠️ 注意：Fetch 的局限性**
> `fetch` 工具适合抓取单个网页。但如果你需要分析**几百份** PDF 格式的上市公司年报，或者网页内容超过了模型的 Token 限制，直接 fetch 会导致报错或遗忘。
> **解决方案**：处理海量、超长文档是 **RAG（检索增强生成）** 的强项，我们将在后续**第六讲**中详细拆解如何把"书"切成"片"喂给 AI。

#### 3.5.3 Tool：web_search（网络搜索）

**功能**：搜索真实的行业新闻、政策动态、市场评价，补充虚构公司所处行业的真实背景

**文件路径**：`src/cufel_deepagent/tools/tools.py`

<details>
<summary>点击展开 web_search 工具配置代码</summary>

```python
from langchain.tools import tool

# 使用 @tool 装饰器标记为 Agent 可用的工具
@tool
def web_search(query: str) -> str:
    """搜索网络公开信息

    Args:
        query: 搜索关键词（自然语言描述）

    Returns:
        搜索结果的摘要文本
    """
    # 实际实现会调用搜索 API
    pass
```

</details>

**关键说明**：
- `@tool` 装饰器是 LangChain 的标准用法，自动注册工具
- 必须写详细的 docstring，Agent 靠此理解何时调用该工具
- 参数类型注解（`query: str`）是必需的，用于生成工具 Schema

#### 3.5.4 SubAgent：writer-agent 和 image-generator-agent

**功能**：专业化分工，writer-agent 负责撰写文字内容，image-generator-agent 负责生成配图

**文件路径**：`src/cufel_deepagent/subagents/subagents.py`

<details>
<summary>点击展开 SubAgent 配置代码</summary>

```python
from cufel_deepagent.subagents.registry import subagent

# 使用 @subagent 装饰器定义子代理
@subagent(
    name="writer-agent",
    description="专业金融文档撰写专家，负责撰写分析报告"
)
def writer_agent():
    """writer-agent 配置"""
    return {
        # SubAgent 的系统提示词
        "system_prompt": "你是一位资深金融分析师，擅长撰写公司研究报告...",
        # 允许调用的工具
        "tools": ["web_search"],
    }

@subagent(
    name="image-generator-agent",
    description="AI 图像生成专家，根据描述生成配图"
)
def image_generator_agent():
    """image-generator-agent 配置"""
    return {
        "system_prompt": "你是一位专业插画师，擅长生成商业配图...",
        "tools": ["generate_image"],
    }
```

</details>

**关键说明**：
- `@subagent` 装饰器是 DeepAgent 框架提供的便捷方式
- `name` 参数是全局唯一标识，Skill 中通过此名称调用
- `description` 很重要，帮助主 Agent 决定何时调用该 SubAgent
- 每个 SubAgent 有独立上下文，避免复杂任务污染主 Agent 的对话历史
- 需要主 Agent 进行 planning 以免出现异步问题

#### 3.5.5 Skill：industry-research-with-image（行业研究报告）

**功能**：编排完整工作流程，协调 SubAgent、Tool、MCP 完成"行业研究报告"

**文件路径**：`skills/industry-research-with-image/SKILL.md`

<details>
<summary>点击展开 Skill 文件内容</summary>

```markdown
---
name: industry-research-with-image
description: |
  撰写行业研究报告（含配图）。当用户需要撰写包含图片的行业分析报告时使用。
  会协调 writer-agent 撰写内容，image-generator-agent 生成配图。
---

## 工作流程

当接收到"撰写带图报告"任务时，请按以下步骤执行：

### 首先调用你的 planning\todo 工具进行规划

### 步骤 1：数据收集
1. 根据 analyze-company Skill 指导，调用 `get_company_info`、`get_financial_data` 等工具获取公司数据
2. 使用 web_search Tool 搜索该公司所处行业的最新动态

### 步骤 2：内容撰写
1. 调用 writer-agent SubAgent，传入收集到的所有数据
2. 要求撰写包含以下模块的报告：公司概览、财务分析、行业背景、投资建议
3. 获取 Markdown 格式报告

### 步骤 3：配图生成
1. 分析报告内容，确定需要哪些配图
2. 调用 image-generator-agent SubAgent 生成图片
3. 保存图片到 workspaces/pic/ 目录

### 步骤 4：整合输出
1. 在 Markdown 报告中插入图片引用
2. 保存最终报告到 workspaces/ 目录
3. 返回给用户完整报告路径

## 注意事项

- 公司内部数据为示例格式，行业数据来自公开网络
- AI 生成图片需注明"AI 生成示意图"
```

</details>

**关键说明**：
- Skill 采用"渐进式披露"设计，框架自动读取 YAML 元数据中的 name 和 description
- 当用户请求匹配 description 描述时，Agent 会加载完整的 SKILL.md 内容
- Skill 不直接执行操作，而是指导 Agent 如何编排工具和 SubAgent
- 这种"指导手册"式的编排，是 DeepAgent 处理复杂任务的核心机制

#### 3.5.6 四大组件协作流程

<details>
<summary>点击展开：完整流程图（共26行）</summary>

```
用户请求："撰写带图公司研究报告"
         ↓
    Skill "industry-research-with-image" 被触发
         ↓
    Skill 指导：
    "这是一个带图报告任务，请进行planning撰写todos：
     1. 根据 analyze-company Skill 调用工具获取公司数据
     2. 使用 web_search Tool 搜索行业新闻
     3. 使用 writer-agent 撰写报告内容
     4. 使用 image-generator-agent 生成配图
     5. 整合为最终文档"
         ↓
    SubAgent writer-agent 接收写作任务
         ↓
    writer-agent 可能调用 fetch MCP 获取网页参考资料
         ↓
    writer-agent 返回报告草稿
         ↓
    SubAgent image-generator-agent 接收图像生成任务
         ↓
    image-generator-agent 生成配图保存到 workspace/pic/
         ↓
    配图路径被插入报告
         ↓
    返回带图报告给用户
```

</details>

在这个流程中：Skill 决定做什么、SubAgent 负责专业执行、MCP 提供资料访问、Tool 执行辅助操作。

#### 3.5.7 完整配置地图

本示例涉及的所有配置文件位置汇总：

| 组件类型 | 用途 | 配置文件路径 | 关键配置 |
|---------|------|-------------|---------|
| **MCP** | 获取网页内容 | `src/cufel_deepagent/mcp/mcp.py` | `MCP_SERVERS_CONFIG["fetch"]` |
| **Tool** | 搜索行业新闻 | `src/cufel_deepagent/tools/tools.py` | `@tool def web_search(...)` |
| **SubAgent** | 撰写报告 | `src/cufel_deepagent/subagents/subagents.py` | `@subagent(name="writer-agent")` |
| **SubAgent** | 生成配图 | `src/cufel_deepagent/subagents/subagents.py` | `@subagent(name="image-generator-agent")` |
| **Skill** | 编排工作流程 | `skills/industry-research-with-image/SKILL.md` | 工作流程 Markdown 文件 |
| **Skill** | 获取公司数据 | `skills/analyze-company/SKILL.md` | 虚构公司数据（格式参考） |

**配置优先级建议**：

1. **第一步**：配置 Tool（最简单）
   - 在 `tools/tools.py` 添加 `@tool` 函数
   - 适合简单的函数封装

2. **第二步**：配置 MCP（连接外部服务）
   - 在 `mcp/mcp.py` 添加 MCP 服务器
   - 适合使用社区工具（如 fetch、worldbank）

3. **第三步**：配置 SubAgent（专业化分工）
   - 在 `subagents/subagents.py` 添加 `@subagent`
   - 适合复杂任务拆分

4. **第四步**：编写 Skill（编排工作流程）
   - 在 `skills/<skill-name>/SKILL.md` 编写指导手册
   - 适合多步骤任务编排

**快速验证清单**：

```bash
# 测试 MCP 是否连接成功
uv run main.py --run "读取 https://docs.langchain.com/oss/python/langchain/overview 网页内容"

# 测试 Tool 是否可用
uv run main.py --run "搜索新能源汽车行业新闻"

# 测试完整 Skill 流程（请查找合适的 skill）
uv run main.py --run "请查找合适的 skill，撰写一篇关于科技公司的带图研究报告"
```

---




## 第四部分：练习 —— 配置宏观经济分析 MCP + Skill

- **问题描述：** 你现在是一家跨国企业的战略分析师。在平时的业务中经常需要分析国家间的 GDP 增长趋势有何异同？这种趋势是否预示着某种宏观周期？然后向Leader进行汇报。

- **技术痛点：**
  1. 手动查阅世界银行数据太慢。
  2. 单纯调用接口返回的 JSON 数据（Raw Data）汇报效率低。
  3. 你需要为你的blog撰写的智能体添加一个能力，既能自动获取数据，又能按照专业分析师的逻辑输出对比报告。

- **技术路径：**
  1. 配置worldbank MCP 以获得读取世界各国宏观数据相关的工具
  2. 撰写 Skill 来传递 MCP 中工具的正确使用方式 和 分析方式


> 练习的示例答案存放在 `skills\macro-economic-analysis.7z`，解压即用

![DeepAgent构建练习](pics/deepagent构建练习.png)

### 4.1 任务目标

配置wordbank MCP 并创建 `skills/macro-economic-analysis/SKILL.md`，让 Agent 能够自动使用 worldbank MCP 获取数据，进行中美 GDP 走势对比。

### 4.1 配置 World Bank MCP

**参考文档**：`docs/WORLD-BANK-MCP.md`（包含所有工具的详细说明）

确保 MCP 已配置

**文件**：`src/cufel_deepagent/mcp/mcp.py`

```python
MCP_SERVERS_CONFIG = {
    # ... 其他配置
    "worldbank": {
        "command": "npx",
        "args": ["worldbank-mcp"],
        "transport": "stdio",
    },
}
```

### 4.2 撰写Skill

**步骤 1**：创建目录

```bash
mkdir -p skills/macro-economic-analysis
touch skills/macro-economic-analysis/SKILL.md
```

**步骤 2**：填写 SKILL.md 内容

参考项目文件 `skills\macro-economic-analysis`

**SKILL.md 核心结构**：

<details>
<summary>点击展开：完整 SKILL.md 示例（共38行）</summary>

```markdown
---
name: macro-economic-analysis
description: 当用户需要分析国家宏观经济数据（GDP、CPI、通胀等）时使用此技能。
---

## 工作流程

当需要分析宏观经济时，请按以下步骤：

1. 使用 `search-indicators` 搜索正确的指标代码
2. 使用 `get-economic-data` 获取数据（设置 years=10）
3. 解析 JSON 结果，提取年份和数值
4. 对比分析两国数据
5. 输出 Markdown 格式报告


| 工具名 | 功能 | 示例参数 |
|-------|------|---------|
| `get-country-info` | 获取国家详细信息 | `{"countryCode": "CN"}` |
| `search-indicators` | 搜索经济指标 | `{"keyword": "GDP"}` |
| `get-economic-data` | 获取经济数据 | `{"countryCode": "CN", "indicator": "GDP_GROWTH"}` |
| `get-social-data` | 获取社会数据 | `{"countryCode": "CN", "indicator": "POPULATION"}` |

**常用指标代码**：
- `GDP` - 国内生产总值（美元）
- `GDP_GROWTH` - GDP 增长率（%）
- `GDP_PER_CAPITA` - 人均 GDP（美元）
- `INFLATION` - 通胀率（%）
- `UNEMPLOYMENT` - 失业率（%）


## 注意事项

- 国家代码：中国=CN，美国=US
- 默认查询 10 年数据
- GDP 单位是美元，注意转换展示
```

</details>

**步骤 3**：验证

重启 Agent，进入交互模式，输入：

```
uv run main.py -i

请查找合适的 skill，分析中国和美国近10年的GDP走势对比
```

**预期输出**：一份包含数据表格、趋势分析的 Markdown 报告

> **🔥 进阶挑战：不仅要看，还要存**
> 你的 Leader 提出了新要求：他不需要阅读 Markdown 报告，而是需要你直接提供包括**2015-2025 年中美 GDP 数据的 Excel 表（xlsx 格式）**，
> **请尝试修改 Skill 或 Prompt，让 Agent 仅输出纯净的 JSON 数据，并利用 tool 转换为 xlsx 格式**

<details>
<summary>💡 点击查看：你可能会遇到的问题</summary>

> 你会发现什么？
> 1. Agent 经常会在 JSON 外面包裹 "Here is the data..." 这样的废话。
> 2. 有时 JSON 的 Key（键名）会不稳定，一会儿叫 "gdp"，一会儿叫 "value"。
>
> **结论**：让擅长聊天的 LLM 做"填表"工作非常痛苦。**这就是为什么我们需要下一讲的"结构化输出（Structured Output）"技术。**
</details>

---

## 第五部分：MCP 进阶示例

如前文所述，MCP包括MCP Server 服务端和MCP Client客户端两个部分，服务端为客户端提供相应的服务，本部分作为进阶训练，我们来撰写一个证券账户的MCP Client模拟Agent与外界交互的过程


### 5.1 完整 MCP 示例：证券持仓管理系统

让我们看一个完整的 MCP 服务器示例，理解 Tool、Resource、Prompt 如何配合使用。

**文件**：`src/cufel_deepagent/mcp/servers/stock_server.py`

#### 数据初始化与数据持久化

<details>
<summary>点击展开：完整代码（共39行）</summary>

```python
import json
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("证券持仓管理系统")
DATA_FILE = Path(__file__).parent / "stock_portfolio.json"

def load_portfolio():
    """从 JSON 文件加载持仓数据"""
    if not DATA_FILE.exists():
        initial_data = {
            "portfolio_id": "PORTFOLIO-001",
            "account_name": "主账户",
            "positions": [
                {"name": "深空智能", "symbol": "688588", "quantity": 500,
                 "avg_cost": 85.0, "current_price": 72.5,
                 "take_profit": 102.0, "stop_loss": 76.5},
                {"name": "虚研科技", "symbol": "300789", "quantity": 300,
                 "avg_cost": 45.0, "current_price": 58.5,
                 "take_profit": 54.0, "stop_loss": 36.0}
            ]
        }
        save_portfolio(initial_data)
        return initial_data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_portfolio(data):
    """保存持仓数据到 JSON 文件"""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def find_position(data, name):
    """根据名称查找持仓"""
    for pos in data["positions"]:
        if pos["name"] == name:
            return pos
    return None
```

</details>

**作用**：定义 MCP 服务器、初始化数据存储文件、封装数据读写和查询函数。

#### Resource（Agent 的眼睛）

```python
@mcp.resource("portfolio://overview")
def get_portfolio_overview() -> str:
    """查看当前证券持仓状态"""
    pf = load_portfolio()
    lines = [f"--- 证券持仓 [{pf['portfolio_id']}] ---", "当前持仓:"]
    for pos in pf["positions"]:
        change = ((pos["current_price"] - pos["avg_cost"]) / pos["avg_cost"]) * 100
        status = "🔴 需清仓" if pos["current_price"] >= pos["take_profit"] or pos["current_price"] <= pos["stop_loss"] else "🟢 正常"
        lines.append(f"  {pos['name']}({pos['symbol']}): {pos['current_price']}元 | 盈亏:{change:+.1f}% | {status}")
    return "\n".join(lines)
```

**作用**：Agent 可以随时读取持仓状态，了解当前资产情况。

#### Tool（Agent 的手）

<details>
<summary>点击展开：完整代码（共17行）</summary>

```python
@mcp.tool()
def update_price(item_name: str, new_price: float) -> str:
    """更新股票价格并检查止盈止损"""
    pos = find_position(load_portfolio(), item_name)
    if not pos:
        return f"股票不存在"

    pos["current_price"] = new_price
    save_portfolio(load_portfolio())

    # 检查是否触发止盈止损
    if new_price >= pos["take_profit"]:
        return f"🔴 【止盈触发】{item_name} 当前价 {new_price}元 >= 止盈价 {pos['take_profit']}元，建议清仓！"
    elif new_price <= pos["stop_loss"]:
        return f"🔴 【止损触发】{item_name} 当前价 {new_price}元 <= 止损价 {pos['stop_loss']}元，建议清仓！"
    return f"🟢 {item_name} 当前价 {new_price}元，在正常范围内"
```

</details>

**作用**：Agent 可以执行股票交易操作。

#### Prompt（Agent 的指南）

<details>
<summary>点击展开：完整代码（共17行）</summary>

```python
@mcp.prompt()
def stock_strategy() -> str:
    """证券投资策略指导"""
    return """
    你是证券投资专家。请按以下规则操作：

    1. 使用 portfolio://overview 查看持仓
    2. 价格更新后调用 update_price 检查止盈止损
    3. 止盈条件：当前价 >= 止盈价 → 清仓锁定收益
    4. 止损条件：当前价 <= 止损价 → 清仓控制风险
    5. 正常持有：止损价 < 当前价 < 止盈价 → 不操作

    示例：股票成本100元，止盈120元，止损80元
    - 涨到125元 → 触发止盈 → 清仓
    - 跌到75元 → 触发止损 → 清仓
    """
```

</details>

**作用**：告诉 Agent 遇到证券投资问题该如何思考和决策。

### 5.2 MCP 三大组件总结

| 组件 | 问题 | 答案 | 装饰器 |
|-----|------|------|-------|
| **Resource** | Agent 想知道什么？ | 账户状态、余额 | `@mcp.resource()` |
| **Tool** | Agent 能做什么？ | 买入、卖出、查询 | `@mcp.tool()` |
| **Prompt** | Agent 该怎么做？ | 投资策略、决策逻辑 | `@mcp.prompt()` |

---

## 第六部分：提升练习 —— 撰写黄金账户管理系统


### 6.1 任务目标——构建“智能避险管家”

- **问题描述：** 随着全球经济波动，用户对实物黄金投资需求激增。你需要为“深智银行（Deep Bank）”开发一个黄金交易中间件。

- **业务需求：**
  1. 数据透明：用户要能随时查看资产账户情况。
  2. 操作便捷：支持口语化的存取和查询指令。
  3. 智能辅助：这不只是一个计算器，它需要能根据外部（如世界银行）的通胀数据，主动给出买入/卖出策略建议。

**你的任务： 实现一个 MCP 服务器，作为 Agent 连接银行核心系统的“桥梁”。**

> 练习的示例答案存放在 `skills\gold-trading.7z`和`src\cufel_deepagent\mcp\servers\gold_server.7z`中，解压即用

### 6.2 要求

**必须包含以下功能**：

#### 1. 数据存储和读取

```python
# 初始数据

DATA_FILE = "my_gold_data.json"
GOLD_PRICE = 500.0  # 假设金价
account = {"usd": 10000.0, "gold": 0.0}

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"usd": 10000.0, "gold": 0.0}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

```


#### 2. Tool （至少实现存取黄金）

```python
# 提示：参考 stock_server.py 中的买入/卖出/查询余额
@mcp.tool()
def deposit_gold(ounces: float) -> str:
    """存入黄金"""
    # 你的代码
    pass

@mcp.tool()
def withdraw_gold(ounces: float) -> str:
    """提取黄金"""
    # 你的代码
    pass

@mcp.tool() 
def withdraw_money(amount_cny: float, description: str = "") -> str:
    """从黄金账户取款"""
    #你的代码
    pass

@mcp.tool()
def deposit_money(amount_cny: float, description: str = "") -> str:
    """资金存入黄金账户"""
    #你的代码
    pass
```

#### 3. Resource（至少 1 个）

```python
# 提示：返回一个账户仪表盘，包含现金、黄金、总资产
@mcp.resource("bank://dashboard")
def get_dashboard() -> str:
    """获取账户仪表盘"""
    # 你的代码
    pass
```

#### 4. Prompt（至少 1 个）

```python
# 提示：定义一个投资决策逻辑
@mcp.prompt()
def investment_decision() -> str:
    """投资决策指导"""
    # 你的代码
    pass
```

### 6.3 参考代码结构

```
src\cufel_deepagent\mcp\servers
├── __init__.py
└── my_goldbank.py    # 你撰写的 MCP 服务器
```

**my_goldbank.py 参考模板**：

<details>
<summary>点击展开：完整模板代码（共54行）</summary>

```python
"""我的黄金银行 MCP 服务器"""

import json
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("MyGoldBank")

# 初始数据
DATA_FILE = "my_gold_data.json"
GOLD_PRICE = 500.0  # 假设金价
account = {"usd": 10000.0, "gold": 0.0}

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"usd": 10000.0, "gold": 0.0}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ============ Resource ============
@mcp.resource("bank://dashboard")
def dashboard() -> str:
    # TODO: 返回账户仪表盘
    pass

# ============ Tool ============
@mcp.tool()
def check_balance() -> str:
    # TODO: 查询余额
    pass

@mcp.tool()
def deposit_gold(ounces: float) -> str:
    # TODO: 存入黄金
    pass

@mcp.tool()
def withdraw_gold(ounces: float) -> str:
    # TODO: 提取黄金
    pass

# ============ Prompt ============
@mcp.prompt()
def investment_guide() -> str:
    # TODO: 投资指导
    pass

if __name__ == "__main__":
    mcp.run()
```

</details>

### 6.4 验证方法

1. ❗️必须❗️将你的 MCP 添加到配置：

```python
# src/cufel_deepagent/mcp/mcp.py
MCP_SERVERS_CONFIG = {
    # ...
    "my_goldbank": {
        "command": "python",
        "args": ["-m", "你的模块名"],
        "transport": "stdio",
    }
}
```

2. 启动 Agent 并测试：

```
请查询我的账户余额
请读取https://www.sge.com.cn/上海黄金交易所网页得到当前黄金价格
请按照当前黄金价格买入 10 盎司黄金
请根据当前金价给我投资建议
```

---



## 第七部分：总结与进阶

### 7.1 你学到了什么？

| 概念 | 理解 | 后续提升 |
|-----|------|---------|
| DeepAgent | 具备自动规划能力的 AI 助手 | - |
| Tool | 像"手"，执行具体操作 | - |
| MCP | 像"眼睛"，连接外部世界（Tool/Resource/Prompt） | - |
| Skill | 像"大脑"，提供思考框架 | **RAG 向量检索** |
| SubAgent | 像"专家团队"，专业化分工 | **MAS 协作系统** |

---

| 现有短板（待解决） | 问题场景 | 解决方案（后续课程） |
|------------------|---------|-------------------|
| Agent 输出 JSON 不稳定 | 要求结构化数据时经常包含废话 | **结构化输出（Pydantic）** |
| 大量文档超出上下文 | 10,000 个 文档 或海量 PDF | **RAG 向量检索** |
| 单 Agent 处理复杂任务 | 多步骤任务编排困难 | **MAS 多 Agent 协作** |

![未来三讲课程重点](pics/未来三讲课程重点.png)

### 7.2 核心架构图

<details>
<summary>点击展开：完整架构图</summary>

```
┌─────────────────────────────────────────────────────────────────┐
│                      cufel-deepagent                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐        │
│   │   Planning  │    │   Memory    │    │  SubAgent   │        │
│   │   (规划)    │    │   (记忆)    │    │   (子代理)  │        │
│   └──────┬──────┘    └──────┬──────┘    └──────┬──────┘        │
│          │                  │                  │               │
│   ┌──────┴──────────────────┴──────────────────┴──────┐        │
│   │                    DeepAgent                       │        │
│   │      (基于 LangChain DeepAgent 构建)              │        │
│   └────────────────┬─────────────────┬────────────────┘        │
│                    │                 │                         │
│         ┌─────────┘                 └─────────┐               │
│         ↓                                       ↓               │
│   ┌───────────┐                          ┌───────────┐          │
│   │   Tools   │                          │    MCP    │          │
│   │ (原生工具) │                          │  (外部服务)│          │
│   └───────────┘                          └───────────┘          │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                      Skills                              │  │
│   │         (knowledge packages / 操作指南)                  │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │                    REPL + HITL                          │  │
│   │        (交互界面 + 人工审核机制)                         │  │
│   └─────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

</details>

---

**下一阶段增强模块**：

```
┌───────────────────────────────────────────────────────────┐
│                    增强模块（后续课程）                   │
├───────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────────────────────────┐   │
│  │ Structured  │    │           RAG                   │   │
│  │   Output    │    │  (海量文档/向量检索/语义匹配)   │   │
│  │ (Pydantic)  │    │                                 │   │
│  └─────────────┘    └─────────────────────────────────┘   │
│                                                           │
│  解决短板：                                               │
│  • 强迫 Agent 输出精准结构化数据                          │
│  • 在海量文档中瞬间找到答案                               │
└───────────────────────────────────────────────────────────┘
```

### 7.3 三者协作关系

```
Skill（决定怎么做）
    ↓
MCP（连接外部服务）
    ├── Resource（获取数据）
    ├── Tool（执行操作）
    └── Prompt（决策逻辑）
    ↓
返回结果给用户
```

### 7.4 进阶学习方向

| 学习者类型 | 进阶方向 | 推荐路径 |
|-----------|---------|---------|
| **MCP Host 用户** | 探索更多 MCP 服务 | GitHub MCP Servers 列表、Zapier、Bolt.new 等平台 |
| **CLI 爱好者** | 了解本项目 REPL/HITL 机制 | 深入理解 `src/cufel_deepagent/repl/` 目录 |
| **LangChain 开发者** | 进入 LangGraph 系统学习 | 掌握状态管理、节点编排、条件分支 |
| **MAS 探索者** | 多 Agent 协作系统 | 本课程下一阶段重点：Agent 通信与交互 |

**学习建议**：
- 优先选择与日常使用场景匹配的进阶方向
- 开发者可从本项目的 CLI 模块入手，逐步深入 LangGraph 核心
- 对于一些业务场景，灵活性强也代表了不确定性，此时workflow（类似langgraph）是更好的选择
- 多 Agent 系统（MAS）是 AI Agent 的重要发展方向，值得持续关注

### 7.5 扩展阅读
- `README.md` - 了解本项目如何以deepagent为基础构建Skill、MCP的自动解析以及系统提示词的撰写
- `skills/write-skill/SKILL.md` - 官方 Skill 创建指南
- `docs/TOOL_ADDITION_GUIDE.md` - 工具添加指南
- `src\cufel_deepagent\mcp\servers\gold_server.py` - 完整 MCP 参考

🎈最后，感谢你能学习到这里！！🎈

---

## 附录 A：关于本文档的说明

### A.1 为什么略过某些概念？

本教程专注于 **Agent 开发的核心概念**，因此略过了以下较抽象的内容：

| 略过内容 | 说明 |
|---------|------|
| **Middleware** | 较为抽象的概念,限于课程篇幅考量,推荐有余力的学员自学 |
| **LangGraph 内部细节** | DeepAgent 已经封装好这些复杂性 |
| **部署和运维** | 本教程聚焦于应用开发，非系统运维 |

> **我们的原则**：先学会使用，再了解原理。如果你想深入了解底层实现，可以参考 LangChain 官方文档。

### A.2 教学逻辑

```
第一讲：FunctionCall（让 LLM 具备"行动能力"）
    ↓
本讲：DeepAgent（让 Agent 具备"思考能力"）
    ├── Planning：任务规划
    ├── Memory：长期记忆
    ├── SubAgent：子代理
    ├── MCP：外部连接
    └── Skill：知识包
    ↓
后续课程：高级主题
    ├── 多 Agent 协作
    ├── 工具调用审核
    └── 生产级部署
```

---

## 附录 B：快速参考

### 文件位置速查表

| 用途 | 文件路径 |
|-----|---------|
| 添加 Tool | `src/cufel_deepagent/tools/tools.py` |
| 配置 MCP | `src/cufel_deepagent/mcp/mcp.py` |
| MCP 服务器示例 | `src/cufel_deepagent/mcp/servers/stock_server.py` |
| 运行 Agent | `main.py` |
| 环境配置 | `.env` |
| Skill 目录 | `skills/` |

### 常用命令

```bash
# 运行 Agent
uv run main.py --interactive

# 调试模式
uv run main.py --run "问题" --debug

# 带对话隔离
uv run main.py --run "问题" -c user_alice
```

---

**恭喜你完成了 DeepAgent 教学指南！现在你已经能够：**

- [x] 从 FunctionCall 过渡到 DeepAgent
- [x] 理解 Tool、MCP、Skill 的区别
- [x] 导入和配置外部 MCP 服务
- [x] 创建自己的 Skill
- [x] 撰写完整的 MCP 服务器

继续探索，你将成为 AI Agent 开发专家！
