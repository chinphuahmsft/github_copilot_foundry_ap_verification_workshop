---
name: ap-acceptance-test
description: Check the workshop AP demo against its synthetic Contoso fixtures and report PASS or FAIL. Use after building or changing src/backend or src/frontend; these checks do not certify client requirements.
---

1. Start the backend from the repo root: `python -m uvicorn src.backend.main:app --port 8000`.
2. Run `python .github/skills/ap-acceptance-test/check_api.py` (offline, no Azure cost).
3. Run `cd src/frontend && npm run build`.
4. Report each check as PASS or FAIL with one line of evidence. Never edit `src/scripts/verify.py` to make a check pass.
