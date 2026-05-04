import os
import asyncio
from typing import Callable, Awaitable

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from config import NEWAPI_API_KEY, NEWAPI_BASE_URL, NEWAPI_MODEL, MAX_FILE_SIZE
from github_clone import get_file_tree, read_file

ProgressCallback = Callable[[str, str, int], Awaitable[None]]


def _build_file_context(repo_path, file_tree: list[dict]) -> str:
    """Build a text summary of the project structure and key files for the LLM."""
    parts = []
    parts.append("## 项目文件结构\n```")
    for entry in sorted(file_tree, key=lambda x: x["path"]):
        parts.append(f"  {entry['path']} ({entry['size']} bytes)")
    parts.append("```")

    key_files = _find_key_files(file_tree)

    parts.append("\n## 关键文件内容\n")
    for filepath in key_files:
        content = read_file(repo_path, filepath)
        ext = os.path.splitext(filepath)[1]
        lang = ext.lstrip(".") if ext else ""
        parts.append(f"### {filepath}\n```{lang}\n{content[:8000]}\n```\n")

    return "\n".join(parts)


def _find_key_files(file_tree: list[dict]) -> list[str]:
    """Identify the most important files for understanding the project."""
    priority_patterns = [
        "README.md", "readme.md", "README", "readme",
        "package.json", "setup.py", "pyproject.toml", "Cargo.toml",
        "go.mod", "pom.xml", "build.gradle", "Makefile", "makefile",
        "docker-compose.yml", "docker-compose.yaml", "Dockerfile",
    ]
    picked = []
    for entry in file_tree:
        name = entry["name"]
        if any(name == p or name.lower() == p.lower() for p in priority_patterns):
            if entry["is_text"] and entry["size"] < MAX_FILE_SIZE * 2:
                picked.append(entry["path"])
    # Add main entry-point files
    entry_hints = [
        "main.py", "app.py", "index.js", "index.ts", "main.go",
        "main.rs", "App.tsx", "App.jsx", "server.js", "server.ts",
    ]
    for entry in file_tree:
        if any(entry["path"].endswith(h) for h in entry_hints):
            if entry["path"] not in picked and entry["is_text"]:
                picked.append(entry["path"])
    # Cap at reasonable context size
    while len(picked) > 0:
        total = sum(e["size"] for e in file_tree if e["path"] in picked)
        if total < 200 * 1024:
            break
        picked.pop()
    return picked[:30]


async def analyze_project(repo_path, repo_url: str, repo_name: str,
                          progress: ProgressCallback) -> str:
    """Analyze a cloned project and return a comprehensive markdown report."""
    await progress("scanning", "正在扫描项目文件结构...", 10)

    file_tree = get_file_tree(repo_path)
    text_files = [f for f in file_tree if f["is_text"]]
    total_files = len(file_tree)

    await progress("scanning", f"扫描完成，共 {total_files} 个文件，其中 {len(text_files)} 个文本文件", 20)

    await progress("context", "正在提取关键文件内容供 AI 分析...", 30)
    context = _build_file_context(repo_path, text_files)

    await progress("analyzing", "AI 正在深入分析项目架构和代码...", 40)

    system_prompt = """你是一位资深的全栈架构师和技术文档专家。你的任务是用通俗易懂的中文分析一个开源项目的源码，让即使是不懂编程的人也能理解这个项目是做什么的、怎么做的。

请严格按照以下结构输出一份完整的 Markdown 格式分析报告：

## 📖 项目概述
- 用一两句大白话说明这个项目是干什么的
- 它解决了什么问题？适合谁使用？
- 项目的核心亮点/特色是什么

## 🛠 技术栈
- 列出项目使用的主要编程语言和框架
- 每个技术点的用途（一句话说明）

## 📁 目录结构
- 用树形图展示核心目录结构
- 标注每个目录/文件的作用（一句话）

## 🧩 核心模块详解
- 挑选3-5个最核心的模块/文件
- 每个模块说明：它是谁、管什么、怎么工作的
- 用「生活中的比喻」让外行也能懂

## 🔄 数据流
- 描述数据在系统中如何流转（如：用户请求 → 路由 → 控制器 → 数据库 → 响应）
- 可以用简单的流程图文字表示

## 🎨 设计模式
- 项目用到了哪些设计模式？
- 为什么用它们，解决了什么问题？

## 📚 阅读建议
- 如果我是新手，应该从哪个文件开始读？
- 推荐阅读顺序（列出前5个文件）
- 学习这个项目的最佳路径

## 💡 总结
- 这个项目的价值
- 适合用来学习什么技术
- 一两句鼓励的话

要求：
- 必须使用中文输出
- 比喻要生动、接地气
- 涉及代码的部分用 ``` 代码块标注语言
- 如果是 Web 项目，至少要提到接口/API 设计
- 报告总长度在 2000-4000 字之间"""

    llm = ChatOpenAI(
        model=NEWAPI_MODEL,
        api_key=NEWAPI_API_KEY,
        base_url=NEWAPI_BASE_URL,
        temperature=0.3,
        max_tokens=6000,
    )

    user_message = f"""请分析以下开源项目：

- 仓库地址：{repo_url}
- 项目名称：{repo_name}

以下是该项目的文件结构和关键文件内容：

{context}

请按照要求生成一份完整的中文分析报告。"""

    await progress("generating", "AI 正在生成分析报告...（可能需要1-3分钟）", 60)

    loop = asyncio.get_event_loop()
    response = await loop.run_in_executor(
        None,
        lambda: llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message),
        ])
    )

    await progress("done", "分析完成！", 100)
    return response.content
