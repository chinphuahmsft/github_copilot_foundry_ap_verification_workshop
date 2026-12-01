# Contoso AP Verify

Workshop app that checks Thai supplier invoices. Requirements: `data/meeting_transcript.txt`.

- The discovery summary describes OCR/AI-assisted comparison of PO, Invoice and Tax Invoice, a review dashboard and chat; Bank Statement matching is a possible follow-on. Exact client fields, rules and integrations are not confirmed.
- Contoso documents, database, policy and outcomes are synthetic workshop fixtures. Never present their thresholds or behavior as client requirements.
- All code lives in `src/`. Create the app in `src/backend/` (Python FastAPI) and `src/frontend/` (React + Vite). Predefined lab code is in `src/scripts/`. Never create code folders at the repo root.
- Reuse `src/scripts/workshop_api.py` for AI and `src/scripts/verify.py:verify_invoice` for rules. Do not reimplement them.
- Only `verify_invoice` decides APPROVED / ON HOLD / REJECTED. Never write to the AP database, approve or pay.
- Only Python reads `.env`. No keys in frontend code or `VITE_*` variables.
- UI text and AI answers are Thai. Keep JSON keys, outcome codes and ISO dates unchanged.
