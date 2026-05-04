import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Project, async_session
from models import AnalysisStartRequest, HistoryItem
from config import CLONE_DIR
from github_clone import clone_repo, url_to_hash, extract_repo_name
from analysis_engine import analyze_project

router = APIRouter(tags=["analysis"])


async def sse_format(generator):
    """Wrap an async generator that yields SSE event dicts into SSE text format."""
    async for event in generator:
        event_type = event.get("event", "message")
        data = event.get("data", "")
        yield f"event: {event_type}\ndata: {data}\n\n"


async def get_db():
    async with async_session() as session:
        yield session


@router.post("/analysis/start")
async def start_analysis(req: AnalysisStartRequest):
    """Start project analysis with SSE progress streaming."""
    repo_url = req.repo_url.strip()
    repo_hash = url_to_hash(repo_url)

    async def event_stream():
        # Check cache first
        async with async_session() as db:
            result = await db.execute(
                select(Project).where(Project.repo_url_hash == repo_hash)
            )
            cached = result.scalar_one_or_none()

        if cached:
            yield {
                "event": "cached",
                "data": json.dumps({"message": "该项目已分析过，直接返回缓存结果", "progress": 100})
            }
            yield {
                "event": "done",
                "data": json.dumps({
                    "repo_url_hash": cached.repo_url_hash,
                    "repo_name": cached.repo_name,
                    "repo_url": cached.repo_url,
                    "report_md": cached.report_md,
                    "created_at": cached.created_at.isoformat() if cached.created_at else "",
                })
            }
            return

        repo_name = extract_repo_name(repo_url)
        repo_path = None

        async def progress_callback(stage: str, message: str, progress: int):
            return None  # handled inline below

        try:
            # Stage 1: Clone
            yield {
                "event": "progress",
                "data": json.dumps({"stage": "clone", "message": f"正在克隆 {repo_name} ...", "progress": 5})
            }
            loop = asyncio.get_event_loop()
            repo_path = await loop.run_in_executor(None, clone_repo, repo_url)

            yield {
                "event": "progress",
                "data": json.dumps({"stage": "clone", "message": "克隆完成，开始分析...", "progress": 10})
            }

            # Stage 2-5: Analyze with progress
            async def _progress(stage, message, pct):
                yield {
                    "event": "progress",
                    "data": json.dumps({"stage": stage, "message": message, "progress": pct})
                }

            # We need to inline the progress since we're already in an async generator
            from github_clone import get_file_tree
            from analysis_engine import _build_file_context
            from langchain_openai import ChatOpenAI
            from langchain_core.messages import HumanMessage, SystemMessage
            from config import NEWAPI_API_KEY, NEWAPI_BASE_URL, NEWAPI_MODEL

            yield {
                "event": "progress",
                "data": json.dumps({"stage": "scanning", "message": "正在扫描项目文件结构...", "progress": 10})
            }

            file_tree = get_file_tree(repo_path)
            text_files = [f for f in file_tree if f["is_text"]]
            total_files = len(file_tree)

            yield {
                "event": "progress",
                "data": json.dumps({"stage": "scanning", "message": f"扫描完成，共 {total_files} 个文件", "progress": 20})
            }

            yield {
                "event": "progress",
                "data": json.dumps({"stage": "context", "message": "正在提取关键文件内容...", "progress": 30})
            }

            context = _build_file_context(repo_path, text_files)

            yield {
                "event": "progress",
                "data": json.dumps({"stage": "analyzing", "message": "AI 正在深入分析项目...（可能需要1-3分钟）", "progress": 40})
            }

            # Build prompt and call LLM
            system_prompt = """你是一位资深的全栈架构师和技术文档专家。你的任务是用通俗易懂的中文分析一个开源项目的源码，让即使是不懂编程的人也能理解这个项目是做什么的、怎么做的。

请严格按照以下结构输出一份完整的 Markdown 格式分析报告：

## 项目概述
- 用一两句大白话说明这个项目是干什么的
- 它解决了什么问题？适合谁使用？
- 项目的核心亮点/特色是什么

## 技术栈
- 列出项目使用的主要编程语言和框架
- 每个技术点的用途（一句话说明）

## 目录结构
- 用树形图展示核心目录结构
- 标注每个目录/文件的作用（一句话）

## 核心模块详解
- 挑选3-5个最核心的模块/文件
- 每个模块说明：它是谁、管什么、怎么工作的
- 用「生活中的比喻」让外行也能懂

## 数据流
- 描述数据在系统中如何流转（如：用户请求 → 路由 → 控制器 → 数据库 → 响应）
- 可以用简单的流程图文字表示

## 设计模式
- 项目用到了哪些设计模式？
- 为什么用它们，解决了什么问题？

## 阅读建议
- 如果我是新手，应该从哪个文件开始读？
- 推荐阅读顺序（列出前5个文件）
- 学习这个项目的最佳路径

## 总结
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

            yield {
                "event": "progress",
                "data": json.dumps({"stage": "generating", "message": "AI 正在生成分析报告...", "progress": 60})
            }

            response = await loop.run_in_executor(
                None,
                lambda: llm.invoke([
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_message),
                ])
            )

            report_md = response.content

            yield {
                "event": "progress",
                "data": json.dumps({"stage": "done", "message": "分析完成！正在保存结果...", "progress": 95})
            }

            # Save to DB
            async with async_session() as db:
                project = Project(
                    repo_url=repo_url,
                    repo_name=repo_name,
                    repo_url_hash=repo_hash,
                    report_md=report_md,
                )
                db.add(project)
                await db.commit()
                await db.refresh(project)

                yield {
                    "event": "done",
                    "data": json.dumps({
                        "repo_url_hash": project.repo_url_hash,
                        "repo_name": project.repo_name,
                        "repo_url": project.repo_url,
                        "report_md": project.report_md,
                        "created_at": project.created_at.isoformat() if project.created_at else "",
                    })
                }

        except Exception as e:
            yield {
                "event": "error",
                "data": json.dumps({"message": f"分析失败: {str(e)}"})
            }

    return StreamingResponse(sse_format(event_stream()), media_type="text/event-stream")


@router.get("/analysis/history")
async def get_history(db: AsyncSession = Depends(get_db)):
    """List all previously analyzed projects."""
    result = await db.execute(
        select(Project).order_by(Project.created_at.desc()).limit(50)
    )
    projects = result.scalars().all()
    return [
        HistoryItem(
            repo_url_hash=p.repo_url_hash,
            repo_name=p.repo_name,
            repo_url=p.repo_url,
            created_at=p.created_at.isoformat() if p.created_at else "",
        )
        for p in projects
    ]


@router.get("/analysis/report/{repo_url_hash}")
async def get_report(repo_url_hash: str, db: AsyncSession = Depends(get_db)):
    """Get cached analysis report by repo hash."""
    result = await db.execute(
        select(Project).where(Project.repo_url_hash == repo_url_hash)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Report not found")
    return {
        "repo_url_hash": project.repo_url_hash,
        "repo_name": project.repo_name,
        "repo_url": project.repo_url,
        "report_md": project.report_md,
        "created_at": project.created_at.isoformat() if project.created_at else "",
    }
