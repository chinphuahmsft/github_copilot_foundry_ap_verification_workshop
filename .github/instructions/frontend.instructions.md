---
applyTo: "src/frontend/**"
---
- Call only relative `/api/*` URLs; proxy `/api` to `http://127.0.0.1:8000` in `vite.config.ts`.
- Keep every Thai label in `src/frontend/src/labels.ts`.
- Show a loading state and the backend's Thai error message for every request.
