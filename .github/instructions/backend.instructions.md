---
applyTo: "src/backend/**"
---
- Run from the repo root: `python -m uvicorn src.backend.main:app --port 8000`. Add `src/backend/__init__.py`.
- Pydantic models for every JSON body; invalid input returns 400 with a Thai message, never a traceback.
- Tests go in `src/backend/test_api.py` with FastAPI `TestClient` and must not call Azure.
