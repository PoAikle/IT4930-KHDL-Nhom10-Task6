"""Entry point for the Vietnam IT Job Market Web App (FastAPI + Apache ECharts).

Run locally:
    python web_app.py
or:
    uvicorn web_app:app --host 127.0.0.1 --port 8000 --reload
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.task6.api_server import app  # noqa: E402, F401


if __name__ == "__main__":
    import uvicorn

    host = os.environ.get("TASK6_HOST", "127.0.0.1")
    port = int(os.environ.get("TASK6_PORT", "8000"))
    print(f"Vietnam IT Job Market Web App running at http://{host}:{port}")
    uvicorn.run("web_app:app", host=host, port=port, reload=False)
