"""Minimal async client for the Pstryk integrations API."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import aiohttp

from .const import API_BASE, UNIFIED_METRICS_PATH


class PstrykError(Exception):
    """Generic API error."""


class PstrykAuthError(PstrykError):
    """Token rejected."""


def _fmt(dt: datetime) -> str:
    """Format a datetime as the UTC 'Z' string the API expects."""
    return dt.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


class PstrykApi:
    """Thin wrapper around /integrations/meter-data/unified-metrics/."""

    def __init__(self, session: aiohttp.ClientSession, token: str) -> None:
        self._session = session
        self._token = token.strip()

    async def unified_metrics(
        self,
        *,
        metrics: str,
        resolution: str,
        window_start: datetime,
        window_end: datetime | None = None,
        for_tz: str | None = None,
        temporal: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, str] = {
            "metrics": metrics,
            "resolution": resolution,
            "window_start": _fmt(window_start),
        }
        if window_end is not None:
            params["window_end"] = _fmt(window_end)
        if for_tz:
            params["for_tz"] = for_tz
        if temporal:
            params["temporal"] = temporal

        try:
            async with self._session.get(
                API_BASE + UNIFIED_METRICS_PATH,
                params=params,
                headers={"Authorization": self._token, "Accept": "application/json"},
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                if resp.status in (401, 403):
                    raise PstrykAuthError(await resp.text())
                if resp.status >= 400:
                    raise PstrykError(f"HTTP {resp.status}: {await resp.text()}")
                return await resp.json()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise PstrykError(str(err)) from err
