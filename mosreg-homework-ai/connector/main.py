from __future__ import annotations

import json
import re
from urllib.parse import quote, urlsplit

import httpx
from fastapi import FastAPI, HTTPException, Query
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    mosreg_api_base_url: str
    mosreg_api_token: str
    mosreg_homeworks_path: str = "/api/homeworks"
    mosreg_homework_detail_path: str = "/api/homeworks/{id}"
    mosreg_timeout_seconds: float = 15
    mosreg_max_response_bytes: int = 4_194_304


settings = Settings()
app = FastAPI(
    title="MOSREG Homework Connector",
    version="0.1.0",
    description=(
        "Read-only bridge to a user-authorized school account. "
        "Upstream API paths must be verified before use."
    ),
)


def validate_settings() -> None:
    parsed = urlsplit(settings.mosreg_api_base_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise RuntimeError("MOSREG_API_BASE_URL must be an HTTPS URL")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise RuntimeError("Base URL must not contain credentials, query, or fragment")
    for path in (settings.mosreg_homeworks_path, settings.mosreg_homework_detail_path):
        if not path.startswith("/") or path.startswith("//") or ".." in path.split("/"):
            raise RuntimeError("Configured upstream paths must be safe absolute paths")
    if "{id}" not in settings.mosreg_homework_detail_path:
        raise RuntimeError("Detail path must contain the {id} placeholder")
    if not settings.mosreg_api_token:
        raise RuntimeError("MOSREG_API_TOKEN is not configured")
    if settings.mosreg_timeout_seconds <= 0 or settings.mosreg_max_response_bytes <= 0:
        raise RuntimeError("Timeout and response size must be positive")


def upstream_url(path: str) -> str:
    validate_settings()
    return settings.mosreg_api_base_url.rstrip("/") + path


async def upstream_get(path: str):
    headers = {
        "Authorization": f"Bearer {settings.mosreg_api_token}",
        "Accept": "application/json",
        "User-Agent": "mosreg-homework-ai/0.1",
    }
    timeout = httpx.Timeout(settings.mosreg_timeout_seconds)
    try:
        async with httpx.AsyncClient(
            timeout=timeout, follow_redirects=False, verify=True
        ) as client:
            async with client.stream("GET", upstream_url(path), headers=headers) as response:
                if response.status_code in (401, 403):
                    raise HTTPException(status_code=502, detail="School API rejected the configured credentials")
                if response.status_code == 404:
                    raise HTTPException(status_code=404, detail="Homework item not found upstream")
                if response.status_code >= 400:
                    raise HTTPException(status_code=502, detail=f"School API returned HTTP {response.status_code}")
                content_type = response.headers.get("content-type", "")
                if "json" not in content_type.lower():
                    raise HTTPException(status_code=502, detail="School API did not return JSON")
                chunks = bytearray()
                async for chunk in response.aiter_bytes():
                    chunks.extend(chunk)
                    if len(chunks) > settings.mosreg_max_response_bytes:
                        raise HTTPException(status_code=502, detail="School API response exceeded configured size limit")
                try:
                    return json.loads(chunks)
                except (ValueError, UnicodeDecodeError):
                    raise HTTPException(status_code=502, detail="School API returned invalid JSON")
    except HTTPException:
        raise
    except (httpx.TimeoutException, httpx.NetworkError):
        raise HTTPException(status_code=502, detail="Could not reach the configured school API")


@app.get("/health")
async def health():
    # Does not contact the school API or reveal configuration/credentials.
    return {"status": "ok", "service": "mosreg-homework-connector", "upstream_configured": bool(settings.mosreg_api_token)}


@app.get("/homeworks")
async def list_homeworks(
    status: str | None = Query(default=None, max_length=40),
    limit: int = Query(default=50, ge=1, le=100),
):
    data = await upstream_get(settings.mosreg_homeworks_path)
    # The upstream schema is not assumed. Return its JSON unchanged; filtering
    # and pagination are local only when the response is a simple list.
    if isinstance(data, list):
        if status:
            data = [
                item for item in data
                if isinstance(item, dict)
                and str(item.get("status", "")).casefold() == status.casefold()
            ]
        return data[:limit]
    return data


@app.get("/homeworks/{homework_id}")
async def get_homework(homework_id: str):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", homework_id):
        raise HTTPException(status_code=400, detail="Invalid homework id")
    path = settings.mosreg_homework_detail_path.replace("{id}", quote(homework_id, safe=""))
    return await upstream_get(path)
