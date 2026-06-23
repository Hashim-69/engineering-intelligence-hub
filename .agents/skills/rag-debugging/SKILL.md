---
name: rag-debugging
description: Diagnose bad, hallucinated, or incomplete RAG answers by tracing through the retrieval → reranking → generation pipeline with concrete log fields and scores to inspect at each stage.
---

# RAG Debugging

Use this skill when an answer is wrong, hallucinated, incomplete, or cites the wrong sources.

## Step 1: Reproduce the query

Run the exact query against the backend and capture the full response:

```bash
curl -s -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question": "YOUR QUESTION HERE"}' | python3 -m json.tool
```

Note the `answer`, `sources`, and `model` fields. If the answer is wrong, proceed to Step 2.

## Step 2: Check retrieval — `retriever.py`

The retriever runs two parallel searches and fuses them via RRF.

### What to inspect

1. **Enable debug logging** — set `LOG_LEVEL=DEBUG` or add temporary logging in `retriever.py`:
   - After dense search: log each chunk's `score`, `source`, and first 80 chars of `text`.
   - After sparse search: same.
   - After RRF fusion: log the merged ranking with RRF scores.

2. **Key questions**:
   - Did the correct document appear in the top 20 dense results? If not → embedding quality issue or document wasn't ingested.
   - Did the correct document appear in the top 20 sparse results? If not → the query lacks keyword overlap with the doc.
   - After RRF fusion, where does the correct chunk rank? If below position 10, it won't reach the reranker.

3. **Common failures**:
   - Document was never ingested → check Qdrant collection point count.
   - Chunk is too large/small → check `CHUNK_SIZE` and `CHUNK_OVERLAP` in `config.py`.
   - Query is too vague → dense retrieval returns topically similar but wrong chunks.

### Qdrant direct inspection

```python
from qdrant_client import QdrantClient
client = QdrantClient(":memory:")  # or host/port for server mode
print(client.get_collection("eng_hub"))  # check points_count
```

## Step 3: Check reranking — `reranker.py`

The reranker takes the top 10 RRF candidates and scores each (query, passage) pair with `cross-encoder/ms-marco-MiniLM-L-6-v2`.

### What to inspect

1. Log the cross-encoder scores for all 10 candidates — add a debug log line in `reranker.py` after scoring:
   ```
   Chunk [source] score=0.87: "first 80 chars..."
   ```

2. **Key questions**:
   - Is the correct chunk in the top 3 after reranking? If it was in the top 10 but dropped out, the cross-encoder disagrees with your notion of relevance.
   - Are the top 3 scores significantly higher than the rest? A flat distribution means the model can't distinguish relevant from irrelevant.

3. **Common failures**:
   - Cross-encoder disagrees → the chunk's text may need better formatting or the question needs rephrasing.
   - All scores are low (< 0.1) → none of the retrieved chunks are actually relevant.

## Step 4: Check generation — `generator.py`

The generator sends the top 3 chunks + system prompt to Gemini 2.0 Flash.

### What to inspect

1. Log the full prompt sent to Gemini — add a debug log of the string returned by `_build_prompt()`.

2. **Key questions**:
   - Does the context actually contain the answer? Read the 3 chunks manually.
   - Is the system prompt being followed? Check if the model is citing sources correctly.
   - Is the answer fabricating facts not in the context? → The system prompt may need strengthening or `temperature` should be lowered (currently 0.2).

3. **Common failures**:
   - Context is correct but answer is wrong → lower temperature to 0.1 or 0.0.
   - Model says "I don't have enough information" when context IS there → chunks may be truncated or poorly formatted.
   - Model hallucinate beyond context → add explicit "NEVER use prior knowledge" to system prompt.

## Step 5: Verify the fix

After making changes, re-run the original query and compare:

1. Same query → better answer? ✅
2. Run 3-5 other known queries to check for regressions.
3. Check that `sources` in the response match expected filenames.
