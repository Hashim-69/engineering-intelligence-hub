---
name: api-contract-sync
description: Keeping backend schemas, FastAPI routes, Next.js API proxies, and frontend fetch wrappers in sync when a request or response model changes.
---

# API Contract Sync

Use this skill when a request/response schema in `models/schemas.py` changes and you need to propagate the change through the entire stack without breaking anything.

## The contract chain

Changes flow in this order — **always update top-down**:

```
1. backend/app/models/schemas.py       ← Pydantic models (source of truth)
2. backend/app/api/routes.py           ← FastAPI route handlers
3. frontend/src/app/api/*/route.ts     ← Next.js proxy routes
4. frontend/src/lib/api.ts             ← TypeScript types + fetch wrappers
5. frontend/src/components/*.tsx       ← UI components consuming the data
```

## Step-by-step process

### Step 1: Update Pydantic models (`schemas.py`)

This is the **single source of truth**. Example — adding a `confidence` field to `QueryResponse`:

```python
class QueryResponse(BaseModel):
    answer: str
    sources: list[str]
    model: str
    confidence: float  # ← new field
```

**Verify**: `python3 -m py_compile app/models/schemas.py`

### Step 2: Update route handler (`routes.py`)

Make sure the route populates the new field:

```python
return QueryResponse(
    answer=result.answer,
    sources=result.sources,
    model=result.model,
    confidence=result.confidence,  # ← populate new field
)
```

**Verify**: `python3 -m py_compile app/api/routes.py`

### Step 3: Update Next.js proxy routes (`src/app/api/*/route.ts`)

Proxy routes forward JSON as-is, so they usually need **no changes** for additive field additions. Only update if:
- A field is renamed (update any field-specific logic).
- The HTTP method changes.
- Request body structure changes (e.g., switching from JSON to FormData).

### Step 4: Update TypeScript types (`lib/api.ts`)

Add the new field to the corresponding TypeScript interface:

```typescript
export interface QueryResponse {
  answer: string;
  sources: string[];
  model: string;
  confidence: number;  // ← add here
}
```

**Verify**: `cd frontend && npx tsc --noEmit`

### Step 5: Update consuming components

Find all components using the changed type:

```bash
cd frontend && grep -r "QueryResponse\|\.answer\|\.sources\|\.model" src/components/
```

Update any component that should display or use the new field.

## Checklist for common changes

### Adding a field to a response

| File | Action needed? |
|------|---------------|
| `schemas.py` | ✅ Add field to model |
| `routes.py` | ✅ Populate field in return |
| `api/*/route.ts` | ❌ Proxy passes JSON through |
| `lib/api.ts` | ✅ Add to TypeScript interface |
| Components | ⚠️ Only if displaying the new field |

### Adding a field to a request

| File | Action needed? |
|------|---------------|
| `schemas.py` | ✅ Add field to request model |
| `routes.py` | ✅ Read and use the field |
| `api/*/route.ts` | ❌ Proxy passes JSON through |
| `lib/api.ts` | ✅ Add parameter to fetch function |
| Components | ✅ Pass the new parameter |

### Renaming a field

| File | Action needed? |
|------|---------------|
| All 5 layers | ✅ **Must update everywhere** — this is a breaking change |

### Adding a new endpoint

| File | Action needed? |
|------|---------------|
| `schemas.py` | ✅ Add request/response models |
| `routes.py` | ✅ Add route handler |
| `api/<name>/route.ts` | ✅ Create new proxy route file |
| `lib/api.ts` | ✅ Add new fetch wrapper function |
| Components | ✅ Call the new function |

## Verification commands

Run these after every contract change:

```bash
# Backend compiles
cd backend && python3 -m py_compile app/models/schemas.py && \
  python3 -m py_compile app/api/routes.py && echo "✅ Backend OK"

# Frontend type-checks
cd frontend && npx tsc --noEmit && echo "✅ Frontend OK"

# Frontend builds
cd frontend && npx next build && echo "✅ Build OK"

# Smoke test
curl -s http://localhost:8000/api/v1/health
```
