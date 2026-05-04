from typing import Optional
from pydantic import BaseModel


class AnalysisStartRequest(BaseModel):
    repo_url: str


class ProgressEvent(BaseModel):
    stage: str
    message: str
    progress: int = 0


class QaAskRequest(BaseModel):
    repo_url_hash: str
    question: str
    history: Optional[list[dict]] = None


class ReportResponse(BaseModel):
    repo_url_hash: str
    repo_name: str
    repo_url: str
    report_md: str
    created_at: str


class HistoryItem(BaseModel):
    repo_url_hash: str
    repo_name: str
    repo_url: str
    created_at: str
