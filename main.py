"""MCP Weather Server -- entry point.

Starts the Starlette ASGI app with uvicorn on the configured host and port.
PORT defaults to 8000; override with the PORT environment variable.

Usage:
    python main.py
    PORT=9000 python main.py
"""

import os

import uvicorn

from src.server.app import app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
