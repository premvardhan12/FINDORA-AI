"""Cloud Run & local ASGI entrypoint for FINDORA AI."""

import os

import uvicorn

from app.main import app  # noqa: F401

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    host = os.environ.get("HOST", "0.0.0.0")
    uvicorn.run("app.main:app", host=host, port=port, proxy_headers=True)
