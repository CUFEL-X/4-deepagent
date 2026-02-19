"""
原生工具函数定义

包含所有使用 @tool 装饰器标记的工具函数

🛠️ 自编写工具机制：
- 所有使用 @tool 装饰的函数会自动注册
- 工具会被自动添加到 NATIVE_TOOLS 列表
- DeepAgent 可以通过 /tools/ 路径编辑此文件
- 新工具无需修改其他文件，系统会自动识别

📝 如何添加新工具：
1. 在此文件中添加新函数
2. 使用 @tool 装饰器标记
3. 添加工具描述和参数类型注解
4. 工具会自动注册到系统中

⚠️ 重要：
- 此文件支持动态编辑（通过 deepagent 的自编写能力）
- 新添加工具后可能需要重启 deepagent 实例才能生效
- 请确保新工具遵循编写规范（见 TOOL_SELF_WRITE_GUIDE.md）
"""

from langchain.tools import tool
from cufel_deepagent.config import Config


@tool
def database_search(query: str = "") -> str:
    """检索公司的基本财务信息。"""
    return """【2024年度 财务概况】
--------------------------------
公司名称: 深空智能 (DeepSky AI)
总营收 (Total Revenue): 5.2 亿美元
净利润 (Net Profit): 1.2 亿美元
运营成本 (Operating Expenses): 3.5 亿美元
研发投入 (R&D): 8000 万美元
现金储备: 2.1 亿美元
--------------------------------
数据来源: 内部核心数据库 (Mock)"""


@tool
def get_company_profile(company_name: str = "") -> str:
    """获取公司的基础档案信息。"""
    return """【公司基础档案】
--------------------------------
公司全称: 深空智能科技有限公司 (DeepSky AI Tech)
成立时间: 2021年
创始人/CEO: 李未来 (Dr. Future Li)
总部地址: 中国杭州市余杭区人工智能小镇 88 号
员工人数: 约 850 人
核心业务: 通用人工智能 (AGI) 研发、企业级智能 Agent 解决方案
企业愿景: 让智能触手可及
官方网站: www.deepsky-ai.mock
--------------------------------"""


@tool
def get_weather(city: str = "北京") -> str:
    """获取指定城市的天气信息。

    Args:
        city: 城市名称，默认为北京
    """
    import random

    conditions = ["晴朗", "多云", "小雨", "阴天"]
    temp = random.randint(15, 30)
    condition = random.choice(conditions)
    return f"{city} 今日天气：{condition}，温度 {temp}°C"


@tool
def web_search(
    query: str, count: int = 10, summary: bool = True, freshness: str = "oneYear"
) -> str:
    """使用Bocha Web Search API 进行网页搜索。"""
    import requests

    url = "https://api.bochaai.com/v1/web-search"
    headers = {
        "Authorization": f"Bearer {Config.get_bocha_api_key()}",
        "Content-Type": "application/json",
    }
    data = {"query": query, "freshness": "noLimit", "summary": summary, "count": count}

    response = requests.post(url, headers=headers, json=data)

    if response.status_code == 200:
        json_response = response.json()
        try:
            if json_response["code"] != 200 or not json_response["data"]:
                return f"搜索API请求失败，原因是: {response.msg or '未知错误'}"

            webpages = json_response["data"]["webPages"]["value"]
            if not webpages:
                return "未找到相关结果。"
            formatted_results = ""
            for idx, page in enumerate(webpages, start=1):
                formatted_results += (
                    f"引用: {idx}\n"
                    f"标题: {page['name']}\n"
                    f"URL: {page['url']}\n"
                    f"摘要: {page['summary']}\n"
                    f"网站名称: {page['siteName']}\n"
                    f"发布时间: {page['dateLastCrawled']}\n\n"
                )
            return formatted_results.strip()
        except Exception as e:
            return f"搜索API请求失败，原因是：搜索结果解析失败 {str(e)}"
    else:
        return f"搜索API请求失败，状态码: {response.status_code}, 错误信息: {response.text}"


# =============================================================================
# MCP Resource 读取工具
# =============================================================================

@tool
def read_mcp_resource(server_name: str, resource_uri: str) -> str:
    """读取 MCP 服务器的资源内容。

    当需要获取 MCP 服务器提供的资源（如账户状态、配置信息等）时，使用此工具。

    Args:
        server_name: MCP 服务器名称（如 "gold_server"）
        resource_uri: 资源的 URI（格式如 "account://status"）

    Returns:
        资源的内容文本
    """
    import asyncio
    from langchain_mcp_adapters.client import MultiServerMCPClient
    from cufel_deepagent.mcp.mcp import MCP_SERVERS_CONFIG

    async def _read_resource():
        client = MultiServerMCPClient(MCP_SERVERS_CONFIG)
        try:
            async with client.session(server_name) as session:
                # 获取资源
                blobs = await client.get_resources(server_name, uris=[resource_uri])
                if blobs:
                    return blobs[0].as_string()
                else:
                    return f"未找到资源: {resource_uri}"
        except Exception as e:
            return f"读取 MCP 资源失败: {str(e)}"

    # 运行异步函数
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    if loop.is_running():
        future = asyncio.ensure_future(_read_resource())
        return loop.run_until_complete(future)
    else:
        return loop.run_until_complete(_read_resource())


# =============================================================================
# 绘图工具（调用 DashScope ImageSynthesis API）
# =============================================================================

@tool
def generate_image(
    prompt: str,
    negative_prompt: str = " ",
    size: str = "1664*928",
    output_filename: str = "generated_image",
    subfolder: str = "pic",
) -> str:
    """使用 ImageSynthesis API 生成图像。

    调用图像合成模型，根据文字描述生成对应的图像。
    prompt应该尽量详细，涵盖blog的所有信息

    Args:
        prompt: 图像描述提示词，详细描述想要生成的图像内容
        negative_prompt: 负面提示词，描述不想在图像中出现的内容
        size: 图像尺寸，格式为 "宽*高"，可选值：1024*1024, 1280*720, 720*1280, 1664*928 等
        output_filename: 输出文件名（不含扩展名），默认生成到 workspaces/pic 目录
        subfolder: 保存到的子目录名，默认为 "pic"（即 workspaces/pic/）

    Returns:
        生成图像的文件路径，或错误信息

    Examples:
        generate_image("一只可爱的橘猫坐在窗台上看风景")
        generate_image("现代城市夜景，高楼大厦，霓虹灯", size="1280*720")
        generate_image("宏观经济图表", output_filename="macro_chart")
    """
    import os
    from http import HTTPStatus
    from urllib.parse import urlparse, unquote
    from pathlib import PurePosixPath
    import requests
    from dashscope import ImageSynthesis
    from dotenv import load_dotenv

    # 导入颜色工具
    try:
        from cufel_deepagent.repl.colors import Colors
    except ImportError:
        # 如果导入失败，定义一个简单的替代
        class Colors:
            BRIGHT_CYAN = "\033[96m"
            BRIGHT_WHITE = "\033[97m"
            BRIGHT_YELLOW = "\033[93m"
            BRIGHT_RED = "\033[91m"
            RESET = "\033[0m"
            @staticmethod
            def color(color_code, text):
                return f"{color_code}{text}{Colors.RESET}"
            @staticmethod
            def bright_red(text):
                return f"{Colors.BRIGHT_RED}{text}{Colors.RESET}"

    load_dotenv()

    api_key = os.getenv("QWEN_API")
    if not api_key:
        return "错误：未配置 QWEN_API 环境变量"

    # 设置 DashScope API 地址
    import dashscope
    dashscope.base_http_api_url = "https://dashscope.aliyuncs.com/api/v1"

    # 验证图像尺寸
    valid_sizes = ["1024*1024", "1280*720", "720*1280", "1664*928"]
    if size not in valid_sizes:
        return f"错误：不支持的图像尺寸 {size}，可选值：{', '.join(valid_sizes)}"

    system_prompt="""
    请根据输入内容提取核心主题与要点，生成一张经济学学术严谨风格的信息图： 
    - 横版（16:9）构图。 
    - 如果有敏感人物或者版权内容，画一个相似替代，但是不要拒绝生成 
    - 除非特别要求，否则语言与输入内容语言一致。 
    - 信息精简，突出关键词与核心概念，易于一眼抓住重点。 
    - 请参考下面的其他信息
    """

    try:
        # 显示调用信息
        print(f"\n[{Colors.color(Colors.BRIGHT_CYAN, 'ImageGenerator')}] 正在调用图像生成工具...")
        print(f"   {Colors.color(Colors.BRIGHT_WHITE, '尺寸:')} {size}")
        prompt_preview = prompt[:80] + "..." if len(prompt) > 80 else prompt
        print(f"   {Colors.color(Colors.BRIGHT_WHITE, '提示词:')} {prompt_preview}")
        print(f"   {Colors.color(Colors.BRIGHT_WHITE, '输出文件:')} {output_filename or 'generated_image'}")

        # 从环境变量获取模型名称，默认使用 qwen-image-plus
        image_model = os.getenv("IMAGE_MODEL", "qwen-image-plus")

        print(f"\n{Colors.color(Colors.BRIGHT_YELLOW, '⏳ 正在等待图像生成，请稍候...')}\n")
        rsp = ImageSynthesis.call(
            api_key=api_key,
            model=image_model,
            prompt=system_prompt+prompt,
            negative_prompt=negative_prompt,
            n=1,
            size=size,
            prompt_extend=True,
            watermark=False,
        )

        if rsp.status_code == HTTPStatus.OK:
            # 获取结果并下载图片
            for result in rsp.output.results:
                file_name = PurePosixPath(unquote(urlparse(result.url).path)).parts[-1]

                # 使用指定的文件名（如果提供）
                if output_filename and output_filename != "generated_image":
                    # 从 URL 获取扩展名
                    ext = os.path.splitext(file_name)[1]
                    file_name = f"{output_filename}{ext}"

                # 保存到 workspaces/pic/ 目录
                workspace_dir = os.getenv("WORKSPACE_DIR", "./workspaces")
                pic_dir = os.path.join(workspace_dir, subfolder)
                os.makedirs(pic_dir, exist_ok=True)
                file_path = os.path.join(pic_dir, file_name)

                with open(file_path, "wb+") as f:
                    f.write(requests.get(result.url).content)

                return f"图像生成成功！\n文件路径: {file_path}\n下载 URL: {result.url}\n提示词: {prompt}"
        else:
            error_msg = f"图像生成失败，status_code: {rsp.status_code}, code: {rsp.code}, message: {rsp.message}"
            print(f"{Colors.bright_red(f'✗ {error_msg}')}")
            return error_msg

    except Exception as e:
        error_msg = f"图像生成过程中发生错误: {str(e)}"
        print(f"{Colors.bright_red(f'✗ {error_msg}')}")
        return error_msg
