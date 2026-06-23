import tempfile
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    GitLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_core.documents import Document

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


def get_text_splitter() -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
    )


def load_pdf(file_path: str) -> list[Document]:
    logger.info("Loading PDF: %s", file_path)
    return PyPDFLoader(file_path).load()


def load_markdown(file_path: str) -> list[Document]:
    logger.info("Loading Markdown: %s", file_path)
    return TextLoader(file_path, encoding="utf-8").load()


def load_text(file_path: str) -> list[Document]:
    logger.info("Loading text file: %s", file_path)
    return TextLoader(file_path, encoding="utf-8").load()


def load_git(repo_url: str, branch: str = "main", file_filter: str | None = None) -> list[Document]:
    filter_fn = None
    if file_filter:
        extensions = tuple(ext.strip() for ext in file_filter.split(","))
        filter_fn = lambda path: path.endswith(extensions)

    logger.info("Cloning repo %s (branch=%s) …", repo_url, branch)
    with tempfile.TemporaryDirectory() as tmp_dir:
        repo_path = str(Path(tmp_dir) / "repo")
        loader = GitLoader(
            clone_url=repo_url,
            repo_path=repo_path,
            branch=branch,
            file_filter=filter_fn,
        )
        docs = loader.load()
        logger.info("Loaded %d documents from repo", len(docs))
        return docs


LOADERS = {
    "pdf": load_pdf,
    "markdown": load_markdown,
    "text": load_text,
    "git": load_git,
}


def run(source: str, source_type: str, **kwargs) -> list[Document]:
    loader = LOADERS.get(source_type)
    if not loader:
        raise ValueError(f"Unsupported source type: {source_type}. Use one of: {list(LOADERS.keys())}")

    docs = loader(source, **kwargs)
    splitter = get_text_splitter()
    chunks = splitter.split_documents(docs)
    logger.info("Split %d document(s) into %d chunks (size=%d, overlap=%d)",
                len(docs), len(chunks), settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
    return chunks
