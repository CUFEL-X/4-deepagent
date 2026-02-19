# -*- coding: utf-8 -*-
"""
Qwen API 调用示例
API Endpoint: http://10.13.66.5:20165/v1
Model: Qwen/Qwen3-Next-80B-A3B-Instruct
"""

import requests
import json

# API配置
API_BASE = "http://10.13.66.5:20165"
MODEL_NAME = "Qwen/Qwen3-Next-80B-A3B-Instruct"


def call_qwen_requests(prompt, system_prompt="你是Qwen，一个由阿里云开发的AI助手。"):
    """使用 requests 库调用API (推荐)"""
    url = f"{API_BASE}/v1/chat/completions"

    headers = {"Content-Type": "application/json"}
    data = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 2048
    }

    response = requests.post(url, headers=headers, json=data, timeout=120)
    response.raise_for_status()

    result = response.json()
    return result["choices"][0]["message"]["content"]


def call_qwen_openai(prompt, system_prompt="你是Qwen，一个由阿里云开发的AI助手。"):
    """使用 openai 库调用API (官方推荐)"""
    from openai import OpenAI

    client = OpenAI(
        api_key="EMPTY",
        base_url=f"{API_BASE}/v1"
    )

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        max_tokens=2048,
        timeout=120
    )

    return response.choices[0].message.content


def get_models():
    """获取可用模型列表"""
    response = requests.get(f"{API_BASE}/v1/models", timeout=10)
    response.raise_for_status()
    return response.json()


def chat_stream(prompt):
    """流式调用示例"""
    from openai import OpenAI

    client = OpenAI(api_key="EMPTY", base_url=f"{API_BASE}/v1")

    stream = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        stream=True
    )

    for chunk in stream:
        if chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)
    print()  # 换行


if __name__ == "__main__":
    print("=" * 60)
    print("Qwen API 测试")
    print("=" * 60)

    # 测试1: 获取模型列表
    print("\n[1] 获取模型列表...")
    models = get_models()
    print(f"    可用模型: {[m['id'] for m in models['data']]}")

    # 测试2: 使用 requests 调用
    print("\n[2] 使用 requests 调用...")
    response = call_qwen_requests("你好，请介绍一下你自己？")
    print(f"    回复: {response[:100]}...")

    # 测试3: 使用 openai 库调用
    print("\n[3] 使用 openai 库调用...")
    response = call_qwen_openai("你会做什么？")
    print(f"    回复: {response[:100]}...")

    # 测试4: 流式输出
    print("\n[4] 流式输出测试...")
    chat_stream("讲一个短笑话")

    print("\n" + "=" * 60)
    print("所有测试完成!")
