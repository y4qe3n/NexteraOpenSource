"""Run the Cortex API: ``python -m cortex.api``."""

from __future__ import annotations

import os

import uvicorn


def main() -> None:
    host = os.environ.get("CORTEX_API_HOST", "127.0.0.1")
    port = int(os.environ.get("CORTEX_API_PORT", "8000"))
    uvicorn.run("cortex.api.app:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
