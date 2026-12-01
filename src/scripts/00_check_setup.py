"""Check configuration and local data; run live connectivity checks only when configured."""

from __future__ import annotations

import json
import sqlite3
import sys
import urllib.request

try:
    from .common import DATA, client_for, config
except ImportError:
    from common import DATA, client_for, config

CU_API = "2025-11-01"


def main() -> None:
    results: list[tuple[str, str, str]] = []
    try:
        cfg = config()
        results.append((".env configuration", "PASS", cfg["endpoint"]))
    except ValueError as exc:
        print(f".env configuration: FAIL: {exc}")
        sys.exit(1)

    client = client_for(cfg)
    for label, deployment in (
        ("Chat model", cfg["chat_deployment"]),
        ("CU completion model", cfg["cu_completion_deployment"]),
    ):
        try:
            response = client.responses.create(model=deployment, input="Reply with the single word: ready")
            results.append((f"{label} ({deployment})", "PASS", response.output_text[:40]))
        except Exception as exc:
            results.append((f"{label} ({deployment})", "FAIL", str(exc).splitlines()[0]))

    try:
        embedding = client.embeddings.create(model=cfg["cu_embedding_deployment"], input="ready")
        results.append((f"CU embedding model ({cfg['cu_embedding_deployment']})", "PASS",
                        f"{len(embedding.data[0].embedding)} dimensions"))
    except Exception as exc:
        results.append((f"CU embedding model ({cfg['cu_embedding_deployment']})", "FAIL",
                        str(exc).splitlines()[0]))

    headers = {"Ocp-Apim-Subscription-Key": cfg["api_key"]}
    base = f"{cfg['cu_endpoint']}contentunderstanding"
    try:
        request = urllib.request.Request(f"{base}/analyzers/prebuilt-layout?api-version={CU_API}", headers=headers)
        with urllib.request.urlopen(request, timeout=30):
            results.append(("Content Understanding Layout", "PASS", cfg["cu_endpoint"]))
    except Exception as exc:
        results.append(("Content Understanding Layout", "FAIL", str(exc)))

    try:
        request = urllib.request.Request(f"{base}/defaults?api-version={CU_API}", headers=headers)
        with urllib.request.urlopen(request, timeout=30) as response:
            mapped = json.loads(response.read()).get("modelDeployments") or {}
        missing = [m for m in (cfg["cu_completion_model"], cfg["cu_embedding_model"]) if m not in mapped]
        if missing:
            results.append(("CU model defaults", "FAIL",
                            f"missing {', '.join(missing)}; run 02_content_understanding.py --setup"))
        else:
            results.append(("CU model defaults", "PASS", ", ".join(f"{k}->{v}" for k, v in mapped.items())))
    except Exception as exc:
        results.append(("CU model defaults", "FAIL", str(exc)))

    try:
        conn = sqlite3.connect(":memory:")
        conn.executescript((DATA / "ap_database.sql").read_text(encoding="utf-8"))
        count = conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]
        results.append(("AP database", "PASS", f"{count} invoices loaded"))
    except Exception as exc:
        results.append(("AP database", "FAIL", str(exc)))

    for name, status, detail in results:
        print(f"{status:5} {name:36} {detail}")
    failures = sum(status == "FAIL" for _, status, _ in results)
    print("\nAll required checks passed." if not failures else f"\n{failures} check(s) failed.")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
