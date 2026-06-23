from langchain.chains import RetrievalQA
from langchain_core.documents import Document

from app.config import settings
from app.core.llm import get_llm
from app.core.vector_store import get_vector_store
from app.services import ingestion_pipeline
from app.utils.helpers import sanitize_metadata
from app.utils.logger import get_logger

logger = get_logger(__name__)


def answer_question(question: str) -> tuple[str, list[str]]:
    logger.info("Answering question (length=%d chars)", len(question))
    llm = get_llm()
    vector_store = get_vector_store()
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vector_store.as_retriever(search_kwargs={"k": settings.TOP_K}),
        return_source_documents=True,
    )
    result = qa_chain.invoke({"query": question})
    sources = list({doc.metadata.get("source", "unknown") for doc in result["source_documents"]})
    logger.info("Answer generated — %d source(s) referenced", len(sources))
    return result["result"], sources


def _store_documents(documents: list[Document]) -> int:
    vector_store = get_vector_store()
    vector_store.add_documents(documents)
    logger.info("Stored %d chunks in vector store", len(documents))
    return len(documents)


def ingest_text(text: str, metadata: dict | None = None) -> int:
    """Ingest raw text directly (no file needed)."""
    splitter = ingestion_pipeline.get_text_splitter()
    clean_meta = sanitize_metadata(metadata)
    clean_meta.setdefault("source", "manual")
    doc = Document(page_content=text, metadata=clean_meta)
    chunks = splitter.split_documents([doc])
    logger.info("Split raw text (%d chars) into %d chunks", len(text), len(chunks))
    return _store_documents(chunks)


def ingest_file(file_path: str, source_type: str) -> int:
    docs = ingestion_pipeline.run(file_path, source_type)
    for d in docs:
        d.metadata.setdefault("source", file_path)
    return _store_documents(docs)


def ingest_git(repo_url: str, branch: str = "main", file_filter: str | None = None) -> int:
    docs = ingestion_pipeline.run(repo_url, "git", branch=branch, file_filter=file_filter)
    for d in docs:
        d.metadata.setdefault("source", repo_url)
    return _store_documents(docs)
