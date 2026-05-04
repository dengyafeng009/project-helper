import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from models import QaAskRequest
from config import CLONE_DIR
from github_clone import clone_repo, url_to_hash, remove_repo
from qa_engine import answer_question

router = APIRouter(tags=["qa"])


async def sse_format(generator):
    """Wrap an async generator that yields SSE event dicts into SSE text format."""
    async for event in generator:
        event_type = event.get("event", "message")
        data = event.get("data", "")
        yield f"event: {event_type}\ndata: {data}\n\n"


@router.post("/qa/ask")
async def ask_question(req: QaAskRequest):
    """Ask a question about a project's code with SSE streaming response."""
    if not req.repo_url_hash or not req.question.strip():
        raise HTTPException(status_code=400, detail="repo_url_hash and question are required")

    async def event_stream():
        # Find the cloned repo by hash
        found = False
        for child in Path(CLONE_DIR).iterdir() if Path(CLONE_DIR).exists() else []:
            if req.repo_url_hash[:8] in child.name:
                repo_path = child
                repo_name = child.name.rsplit("_", 1)[0].replace("_", "/")
                found = True
                break

        # If not found locally, try to clone
        if not found:
            yield {
                "event": "error",
                "data": json.dumps({"message": "项目尚未被分析，请先在首页进行分析"})
            }
            return

        if not repo_path.exists():
            yield {
                "event": "error",
                "data": json.dumps({"message": "项目文件已丢失，请重新分析该项目"})
            }
            return

        yield {
            "event": "status",
            "data": json.dumps({"message": f"正在查找 {repo_name} 的相关代码..."})
        }

        try:
            async for token in answer_question(
                repo_path, repo_name, req.question, req.history
            ):
                yield {
                    "event": "token",
                    "data": json.dumps({"content": token})
                }
            yield {
                "event": "done",
                "data": json.dumps({})
            }
        except Exception as e:
            yield {
                "event": "error",
                "data": json.dumps({"message": f"回答失败: {str(e)}"})
            }

    return StreamingResponse(sse_format(event_stream()), media_type="text/event-stream")
