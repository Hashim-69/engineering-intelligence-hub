---
name: hybrid-retrieval-tuning
description: How to adjust dense/BM25 weighting and RRF fusion parameters in retriever.py and sparse.py, and how to evaluate retrieval quality with before/after test queries.
---

# Hybrid Retrieval Tuning

Use this skill when retrieval results are poor — relevant chunks aren't surfacing, wrong documents dominate, or you need to adjust the balance between semantic and keyword search.

## Architecture overview

```
retriever.py
├── Dense branch: Qdrant prefetch, cosine similarity, top_k=20
├── Sparse branch: Qdrant prefetch, dot product on BM25 vectors, top_k=20
└── RRF fusion: merges both lists using Reciprocal Rank Fusion → top 10

sparse.py
└── BM25SparseEncoder: tokenizes text, computes term frequencies with saturation
```

## Tunable parameters

### 1. Prefetch limits (retriever.py)

In the `retrieve()` function, each branch prefetches candidates independently:

```python
# Dense branch
models.Prefetch(query=dense_vector, using="dense", limit=20)
# Sparse branch
models.Prefetch(query=sparse_vector, using="sparse", limit=20)
```

**When to change**: Increase to 30-50 if you have a large collection (>10K points) and relevant docs consistently miss the top 20. Decreasing below 20 rarely helps.

### 2. RRF k parameter (retriever.py)

RRF score = `1 / (k + rank)` for each result across both lists.

```python
rrf_k = 60  # default
```

- **Higher k** (e.g., 100): flattens rank differences → both branches contribute more equally.
- **Lower k** (e.g., 20): amplifies top-rank differences → favors whichever branch ranked a doc higher.

**Rule of thumb**: `k=60` is the standard. Only change if you see one branch consistently dominating.

### 3. BM25 parameters (sparse.py)

```python
k1 = 1.2   # term frequency saturation
b = 0.75   # document length normalization
```

- **Higher k1** (e.g., 2.0): longer documents with more term repetitions get boosted.
- **Lower k1** (e.g., 0.5): diminishing returns kick in faster for repeated terms.
- **Higher b** (e.g., 0.9): penalizes longer documents more.
- **Lower b** (e.g., 0.3): length normalization is weaker.

### 4. Final top_k (retriever.py)

The `retrieve(question, top_k=10)` parameter controls how many chunks pass to the reranker. Default is 10 → reranker picks top 3.

**When to change**: Increase to 15-20 if the reranker consistently misses relevant chunks that were at position 11-15 in RRF output.

## Evaluating changes — REQUIRED process

Do NOT just "eyeball" results. Follow this process:

### Step 1: Create a test set

Create a file `backend/tests/retrieval_test_queries.jsonl` with 5-10 queries and their expected source filenames:

```jsonl
{"query": "How does authentication work?", "expected_sources": ["auth_service.py", "auth.md"]}
{"query": "What is the rate limit?", "expected_sources": ["api_config.yaml"]}
{"query": "Database schema for users", "expected_sources": ["models.py", "schema.sql"]}
```

### Step 2: Write a test script

```python
"""backend/tests/eval_retrieval.py"""
import json
from app.core.retriever import retrieve

def evaluate():
    with open("tests/retrieval_test_queries.jsonl") as f:
        cases = [json.loads(line) for line in f]

    hits, total = 0, 0
    for case in cases:
        chunks = retrieve(case["query"], top_k=10)
        retrieved_sources = {c.source for c in chunks}
        expected = set(case["expected_sources"])
        found = expected & retrieved_sources
        recall = len(found) / len(expected) if expected else 1.0
        hits += recall
        total += 1
        status = "✅" if recall == 1.0 else "❌"
        print(f"{status} [{recall:.0%}] {case['query'][:60]}")
        if recall < 1.0:
            print(f"   Missing: {expected - retrieved_sources}")

    print(f"\nOverall recall: {hits/total:.0%} ({hits:.1f}/{total})")

if __name__ == "__main__":
    evaluate()
```

### Step 3: Run before AND after

```bash
# Before change
cd backend && python3 tests/eval_retrieval.py > eval_before.txt

# Make your parameter change

# After change
python3 tests/eval_retrieval.py > eval_after.txt

# Compare
diff eval_before.txt eval_after.txt
```

### Step 4: Accept or reject

- **Accept** if overall recall improved AND no individual query regressed by more than one position.
- **Reject** if any previously-passing query now fails, unless overall recall gain is >10%.
- **Always** commit the test set alongside parameter changes.
