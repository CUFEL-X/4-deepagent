"""
Agent 初始化和配置

提供 Deep Agent 的创建和配置功能
"""

import os
import logging

from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend, CompositeBackend
from langgraph.store.memory import InMemoryStore
from langgraph.checkpoint.memory import MemorySaver

from cufel_deepagent.config import Config
from cufel_deepagent.tools import NATIVE_TOOLS, MCP_TOOLS
from cufel_deepagent.subagents import get_all_subagents
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 配置日志
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# 禁用第三方库的日志输出
logging.getLogger("httpx").setLevel(logging.CRITICAL)
logging.getLogger("urllib3").setLevel(logging.CRITICAL)
# logging.getLogger("cufel_deepagent.mcp.manager").setLevel(logging.CRITICAL)
logging.getLogger("deepagents.middleware.skills").setLevel(logging.CRITICAL)
# 减少 dashscope 日志重复输出
logging.getLogger("dashscope").setLevel(logging.WARNING)

# LLM 配置
QWEN_MODEL = os.getenv("QWEN_MODEL")
QWEN_API = os.getenv("QWEN_API")
QWEN_URL = os.getenv("QWEN_URL")


def setup_agent(conversation_name: str | None = None) -> object:
    """Setup and return the deep agent.

    Args:
        conversation_name: 对话名称，用于隔离不同对话的历史

    Returns:
        配置好的 Deep Agent 实例
    """
    # 确保所有必需目录存在
    Config.ensure_directories()

    store = InMemoryStore()

    # 使用 ConfigManager 获取路径
    memory_dir = Config.get_memory_dir()
    skills_dir = Config.get_skills_dir()
    workspace_dir = Config.get_workspace_dir()

    # 获取对话历史文件和内存文件
    conversation_history_file = Config.get_conversation_history_file(conversation_name)
    memory_files = Config.get_memory_files()

    # 组合所有 memory 文件
    all_memory_files = [conversation_history_file] + memory_files

    # 使用日志而不是 print（调试信息）
    logger.debug(f"Root directory: {Config.get_root_dir()}")
    logger.debug(f"Skills path: {skills_dir}")
    logger.debug(f"Memory path: {memory_dir}")
    logger.debug(f"Workspace path: {workspace_dir}")
    logger.debug(f"Conversation history file: {conversation_history_file}")
    logger.debug(f"Memory files count: {len(memory_files)}")
    logger.debug("Memory files loaded:")
    for f in memory_files:
        logger.debug(f"  - {f}")

    # 验证凭证
    logger.info("=" * 80)
    logger.info("验证必需的凭证...")
    logger.info("=" * 80)
    cred_result = Config.validate_credentials()

    if not cred_result["valid"]:
        logger.error("❌ 凭证验证失败！")
        logger.error(f"缺少必需凭证: {', '.join(cred_result['missing'])}")
        logger.error("请在 .env 文件或环境变量中设置这些凭证:")
        for missing in cred_result["missing"]:
            logger.error(f"  - {missing}")
        raise ValueError(
            f"Missing required credentials: {', '.join(cred_result['missing'])}. "
            f"Please set them in environment variables or .env file."
        )

    # 验证绘图环境配置
    image_model = os.getenv("IMAGE_MODEL", "")
    image_size = os.getenv("IMAGE_SIZE_DEFAULT", "")
    if not image_model:
        logger.warning("⚠️  IMAGE_MODEL 未配置（.env 文件）")
        logger.warning("   绘图功能可能无法正常工作")
    else:
        logger.info(f"✓ IMAGE_MODEL: {image_model}")
    if image_size:
        logger.info(f"✓ IMAGE_SIZE: {image_size}")

    logger.info("=" * 80)

    # 主 Backend（用于文件操作工具：ls/read_file/write_file 等）
    def make_backend(runtime: object) -> CompositeBackend:
        # 获取根目录（不包含末尾反斜杠）
        root_dir = Config.get_root_dir()

        # 计算 tools.py 和 mcp.py 的目录
        tools_dir = os.path.dirname(
            os.path.join(root_dir, "src", "cufel_deepagent", "tools", "tools.py")
        )
        mcp_dir = os.path.dirname(
            os.path.join(root_dir, "src", "cufel_deepagent", "mcp", "mcp.py")
        )

        # 虚拟路径映射
        routes = {}
        for path, dir_path in [
            ("/skills/", skills_dir),
            ("/memories/", memory_dir),
            ("/workspace/", workspace_dir),
            ("/tools/", tools_dir),
            ("/mcp/", mcp_dir),
        ]:
            routes[path] = FilesystemBackend(root_dir=dir_path, virtual_mode=True)

        return CompositeBackend(
            default=FilesystemBackend(root_dir=root_dir), routes=routes
        )

    # 获取所有动态注册的 SubAgent
    # SubAgent 使用 @subagent 装饰器在 subagents/subagents.py 中定义
    subagents_list = get_all_subagents()
    # 确保类型符合 create_deep_agent 的要求
    subagents = subagents_list if subagents_list else []  # type: ignore

    # 中断审核配置
    # 基础配置（硬编码以确保核心工具的正确行为）
    interrupt_on = {
        # 搜索类工具 - 需要审核
        "web_search": {"allowed_decisions": ["approve", "edit", "reject"]},
        # "web_search": False,  # 搜索工具直接执行，提高自动化效率
        "database_search": {"allowed_decisions": ["approve", "reject"]},
        # 信息查询类 - 直接执行
        "get_company_profile": False,
        # "get_company_profile": {"allowed_decisions": ["approve", "reject"]},
        # 文件系统工具 - 工作区目录直接执行，其他需要确认
        "write_file": False,  # 工作区文件写入安全，直接执行
        "read_file": False,  # 读取文件安全，直接执行
        "edit_file":  {"allowed_decisions": ["approve", "reject"]}, # 修改文件，不安全，需要审批
        "mkdir": {"allowed_decisions": ["approve", "reject"]},  # 创建目录需要确认
        "ls": False,  # 列出文件安全，直接执行
        "glob": False,  # 搜索文件安全，直接执行
    }

    # 动态添加新工具的配置（自动收集）
    from cufel_deepagent.tools import get_interrupt_config

    dynamic_config = get_interrupt_config()

    # 合并配置（动态配置会覆盖基础配置中未设置的工具）
    # 这样新添加的工具会自动获得默认配置
    interrupt_on.update(dynamic_config)

    # 创建 LLM 实例
    qwen_llm = ChatOpenAI(
        model=QWEN_MODEL,
        base_url=QWEN_URL,
        api_key=QWEN_API,
    )

    # 检查点保存器
    checkpointer = MemorySaver()

    # 使用 ConfigManager 生成完整的系统提示
    system_prompt = Config.generate_system_prompt()

    # 获取所有原生工具（自动收集）
    native_tools = list(NATIVE_TOOLS)
    logger.info("加载 Tools ...")
    logger.info(f"已加载 {len(native_tools)} 个本地 Tools")

    # 从主 Agent 的工具列表中移除 generate_image（由 SubAgent 专用）
    # main_agent_tools = [t for t in native_tools ]
    main_agent_tools = [t for t in native_tools if t.name != "generate_image"]
    logger.info(f"主 Agent 可用工具: {len(main_agent_tools)} 个（generate_image 由 SubAgent 专用）")

    # 创建 Deep Agent
    agent = create_deep_agent(
        model=qwen_llm,
        memory=all_memory_files,  # 包含对话历史文件和所有内存文件
        skills=[skills_dir],  # 使用 Config 获取路径
        store=store,
        backend=make_backend,
        subagents=subagents,
        tools=[*main_agent_tools, *MCP_TOOLS],  # 主 Agent 工具（不含 generate_image）
        interrupt_on=interrupt_on,
        checkpointer=checkpointer,
        system_prompt=system_prompt,
    )

    logger.info(f"已加载 {len(all_memory_files)} 个 Memory 文件")
    logger.info("=" * 80)

    return agent


__all__ = ["setup_agent"]
