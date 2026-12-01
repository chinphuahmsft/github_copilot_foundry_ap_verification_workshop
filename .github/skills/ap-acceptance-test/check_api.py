"""Offline acceptance checks for the Contoso AP Verify backend.

Uses only the standard library. Makes no Azure calls and only reads sample data.

    python .github/skills/ap-acceptance-test/check_api.py [--base-url http://127.0.0.1:8000]
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

EXPECTED = {
    "INV-SOS-2026-0415.pdf": "APPROVED",
    "INV-TTS-2026-118.pdf": "ON HOLD",
    "INV-BEL-7781.pdf": "ON HOLD",
    "INV-CMP-2026-0057.pdf": "ON HOLD",
}


def call(base: str, path: str, body: dict | None = None) -> tuple[int, object]:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        base.rstrip("/") + path,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method="GET" if data is None else "POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read().decode("utf-8")
            status = response.status
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="replace")
        status = error.code
    try:
        return status, json.loads(raw)
    except json.JSONDecodeError:
        return status, raw


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    base = parser.parse_args().base_url
    results: list[tuple[bool, str, str]] = []

    try:
        status, body = call(base, "/api/health")
    except urllib.error.URLError as error:
        print(f"FAIL  backend not reachable at {base}: {error.reason}")
        print("      Start it: python -m uvicorn src.backend.main:app --host 127.0.0.1 --port 8000")
        return 1
    results.append((status == 200 and body == {"status": "ok"}, "GET /api/health", f"{status} {body}"))

    for filename, outcome in EXPECTED.items():
        status, invoice = call(base, "/api/offline-invoice", {"filename": filename})
        if status != 200 or not isinstance(invoice, dict):
            results.append((False, filename, f"offline-invoice returned {status}"))
            continue
        clean = {key: value for key, value in invoice.items() if not key.startswith("_")}
        status, verdict = call(base, "/api/verify", clean)
        actual = verdict.get("outcome") if isinstance(verdict, dict) else None
        detail = f"{actual} | {verdict.get('approver') if isinstance(verdict, dict) else verdict}"
        results.append((status == 200 and actual == outcome, f"{filename} -> {outcome}", detail))

    for label, name in (("unknown sample rejected", "INV-NOPE.pdf"), ("path traversal rejected", "../.env")):
        status, body = call(base, "/api/offline-invoice", {"filename": name})
        text = json.dumps(body, ensure_ascii=False)
        leaked = "Traceback" in text or "FOUNDRY_" in text
        results.append((400 <= status < 500 and not leaked, label, f"{status}"))

    for ok, label, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {label:<42} {detail}")
    passed = sum(ok for ok, *_ in results)
    print(f"\n{passed}/{len(results)} checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
