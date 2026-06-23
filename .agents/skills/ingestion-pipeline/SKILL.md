---
name: ingestion-pipeline
description: Conventions for adding new document loaders or chunking strategies to the ingestion pipeline, including required metadata, expected interfaces, and how chunks flow into the embedder.
---

# Ingestion Pipeline

Use this skill when adding a new document loader, changing the chunking strategy, or debugging why ingested documents aren't being retrieved correctly.

## Pipeline flow

```
File upload (POST /ingest)
  → routes.py saves to temp file, determines source_type from extension
  → ingestion_pipeline.run(tmp_path, source_type)
    → loader function returns list[Document]
    → RecursiveCharacterTextSplitter splits into chunks
    → routes.py tags each chunk with metadata["source"] = original filename
  → embedder.embed_and_store(chunks)
    → dense encode (all-MiniLM-L6-v2)
    → sparse encode (BM25)
    → upsert to Qdrant eng_hub collection
```

## Adding a new document loader

### Step 1: Write the loader function

In `backend/app/services/ingestion_pipeline.py`, add a function matching this interface:

```python
def load_<format>(file_path: str) -> list[Document]:
    """Load a <format> file and return LangChain Document objects."""
    logger.info("Loading <format>: %s", file_path)
    # Use a LangChain loader or write custom parsing
    return [Document(page_content=text, metadata={"source": file_path})]
```

**Requirements**:
- Accept a single `file_path: str` argument.
- Return `list[Document]` (from `langchain_core.documents`).
- Each Document must have `page_content` (the text) and `metadata` dict.
- Log the load operation.

### Step 2: Register in LOADERS dict

```python
LOADERS = {
    "pdf": load_pdf,
    "markdown": load_markdown,
    "text": load_text,
    "git": load_git,
    "your_format": load_your_format,  # ← add here
}
```

### Step 3: Register file extension in routes.py

In `backend/app/api/routes.py`, add the extension mapping:

```python
EXT_TO_SOURCE_TYPE = {
    ...
    ".your_ext": "your_format",  # ← add here
}
```

### Step 4: Update frontend accept list

In `frontend/src/components/ChatPanel.tsx` and `frontend/src/components/Sidebar.tsx`, add the new extension to the `accept` attribute of the file input.

## Required metadata fields

The embedder (`embedder.py`) expects these metadata fields on each Document chunk:

| Field | Type | Source | Used by |
|-------|------|--------|---------|
| `source` | `str` | Set in `routes.py` after chunking | Stored in Qdrant payload, returned in API response |
| `doc_type` | `str` | Set in `embedder.py` from source_type | Stored in Qdrant payload |
| `text` | `str` | `page_content` of the Document | Stored in Qdrant payload for retrieval display |

The `source` field is overwritten by `routes.py` to the original upload filename (not the temp file path).

## Changing chunk size

Modify `CHUNK_SIZE` and `CHUNK_OVERLAP` in `backend/app/config.py` or via env vars. Defaults:
- `CHUNK_SIZE=512` characters
- `CHUNK_OVERLAP=64` characters

**After changing**: you must re-ingest all documents. Existing Qdrant points keep their old chunking.

## Custom chunking strategies

To use a different splitter, modify `get_text_splitter()` in `ingestion_pipeline.py`. The function must return any splitter with a `.split_documents(docs)` method that returns `list[Document]`.
