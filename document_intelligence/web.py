"""Same-origin local workspace assets and a frozen synthetic benchmark summary."""

import json
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse

ASSET_DIR = Path(__file__).with_name("web")
ASSETS = {"workspace.css": "text/css", "workspace.js": "text/javascript"}
CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "connect-src 'self'; img-src 'self'; base-uri 'none'; object-src 'none'; "
    "frame-ancestors 'none'; form-action 'none'"
)


def workspace_page():
    return FileResponse(
        ASSET_DIR / "index.html",
        media_type="text/html",
        headers={
            "Content-Security-Policy": CSP,
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        },
    )


def workspace_asset(name: str):
    media_type = ASSETS.get(name)
    if media_type is None:
        raise HTTPException(404, "Asset not found")
    return FileResponse(
        ASSET_DIR / name, media_type=media_type, headers={"X-Content-Type-Options": "nosniff"}
    )


def benchmark_summary():
    return json.loads((ASSET_DIR / "benchmark-summary.json").read_text(encoding="utf-8"))
