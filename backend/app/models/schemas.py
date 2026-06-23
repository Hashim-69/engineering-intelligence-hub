from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Query
# ---------------------------------------------------------------------------

class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[str]
    model: str


class QueryLogEntry(BaseModel):
    id: str
    question: str
    answer: str
    sources: list[str]
    model: str | None = None
    created_at: str


# ---------------------------------------------------------------------------
# Ingestion
# ---------------------------------------------------------------------------

class IngestResponse(BaseModel):
    message: str
    filename: str
    doc_type: str
    chunks: int


class DocumentIngestRequest(BaseModel):
    text: str
    metadata: dict | None = None


class FileIngestRequest(BaseModel):
    file_path: str
    source_type: str  # "pdf", "markdown", or "text"


class GitIngestRequest(BaseModel):
    repo_url: str
    branch: str = "main"
    file_filter: str | None = None
