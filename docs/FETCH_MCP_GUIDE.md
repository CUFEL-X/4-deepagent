# Fetch MCP 工具使用指南

## 一、什么是 Fetch MCP？

**一句话解释**：Fetch MCP 就像给你的 Agent 装上了"眼睛"，让它能够访问网页并读取内容。

**生活中的类比**：

```
没有 Fetch MCP 时：
Agent 就像一个"盲人"，只能在你告诉它的范围内工作

有了 Fetch MCP 后：
Agent 变成了"正常人"，可以自己"看"网页
```

---

## 二、完整流程（5个步骤）

```
用户说："帮我查看 https://example.com 的内容"
    │
    ▼
步骤1: Agent 理解你的请求
    │
    LLM (大脑) 理解到：你想要获取网页内容
    决定调用 fetch_url 工具
    │
    ▼
步骤2: 启动 MCP 服务器 (mcp-server-fetch)
    │
    Python 程序启动一个后台进程: uvx mcp-server-fetch
    就像：你派了一个"小助手"去网站帮你拿资料
    │
    ▼
步骤3: 发送请求
    │
    Python → MCP服务器 (通过 stdin/stdout 管道通信)
    发送内容: {"method": "tools/call", "params": {"url": "https://..."}}
    就像：通过无线电告诉小助手："去 https://example.com 看看"
    │
    ▼
步骤4: 获取网页
    │
    MCP 服务器收到请求后:
    1. 访问目标网址
    2. 下载网页内容
    3. 提取正文文本
    就像：小助手真的去网站，把内容抄回来给你
    │
    ▼
步骤5: 返回结果
    │
    MCP服务器 → Python → Agent → 回答你
    Agent 说："这个网站的内容是..."
```

---

## 三、通信示意图

```
                           完整通信流程
───────────────────────────────────────────────────────────────

   用户
     │
     ▼
   DeepAgent (你的程序)
     │
     │ 1. 调用 fetch_url()
     ▼
   ┌──────────────────────────────────────────┐
   │  你写的包装函数                            │
   │  fetch_url()                              │
   │  (告诉 Agent: "我有这个工具")              │
   └────────────────┬─────────────────────────┘
                    │
                    │ 2. 查找 MCP 工具
                    ▼
   ┌──────────────────────────────────────────┐
   │  langchain-mcp-adapters                   │
   │  (翻译官，负责和 MCP 服务器沟通)           │
   └────────────────┬─────────────────────────┘
                    │
                    │ 3. JSON-RPC 请求
                    ▼
   ┌──────────────────────────────────────────┐
   │  mcp-server-fetch (独立进程)              │
   │  (真正去网站获取内容的小助手)              │
   │  启动命令: uvx mcp-server-fetch           │
   └────────────────┬─────────────────────────┘
                    │
                    │ 4. HTTP 请求
                    ▼
   ┌──────────────────────────────────────────┐
   │  目标网站                                 │
   │  https://example.com                      │
   │  (被访问的网页)                           │
   └──────────────────────────────────────────┘
```

---

## 四、为什么需要"包装"？

**问题**：MCP 服务器返回的是 MCP 格式的工具，LangChain 不认识。

**解决**：我们写了 3 层包装：

```
第1层: 你看到的工具
@tool + fetch_url() + 清晰的中文说明
Agent 能看懂并决定何时调用
    │
    ▼
第2层: MCP 适配器
langchain-mcp-adapters 负责通信
把 LangChain 格式 转成 MCP 格式
    │
    ▼
第3层: MCP 服务器
mcp-server-fetch 真正执行 HTTP 请求
```

---

## 五、代码结构对照

```
你的代码:                          实际发生:
───────────────────────────────────────────────────────────────
fetch_url(url)            →       MCP 服务器获取网页
     │                           │
     ▼                           ▼
_get_mcp_tools_sync()     →       建立 stdio 连接
     │                           │
     ▼                           ▼
MultiServerMCPClient      →       启动 "uvx mcp-server-fetch"
```

---

## 六、常见问题

| 问题 | 答案 |
|------|------|
| mcp-server-fetch 在哪？ | 通过 `uvx` 自动下载，在后台运行 |
| stdio 是什么？ | 两个程序之间的"悄悄话"管道，看不见但存在 |
| 为什么不用 requests 直接请求？ | MCP 方式更规范，可以复用连接、支持更多功能 |
| 需要自己写 JSON-RPC 吗？ | 不需要，`langchain-mcp-adapters` 全部搞定 |

---

## 七、一句话总结

> **Fetch MCP = 派一个小助手(mcp-server-fetch)帮你上网看资料，通过翻译官(langchain-mcp-adapters)把资料交给你的 Agent**

---

## 八、附录：核心代码速览

### MCP 服务器配置

```python
MCP_SERVERS_CONFIG = {
    "fetch": {
        "command": "uvx",
        "args": ["mcp-server-fetch"],
        "transport": "stdio",
    }
}
```

### 包装为 LangChain Tool

```python
@tool
def fetch_url(url: str, max_length: int = 5000) -> str:
    """
    Fetch and extract content from a URL.

    Args:
        url: The URL to fetch content from
        max_length: Maximum number of characters to return

    Returns:
        The extracted content from the URL
    """
    tools = _get_mcp_tools_sync()
    fetch_tool = next((t for t in tools if "fetch" in str(t.name).lower()), None)
    if fetch_tool:
        return loop.run_until_complete(
            fetch_tool.ainvoke({"url": url, "max_length": max_length})
        )
    return "Error: fetch tool not available"
```

### 注入到 DeepAgent

```python
agent = create_deep_agent(
    tools=[fetch_url, *other_tools],
    # ...
)
```
