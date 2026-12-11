"""Data coordinator for Pstryk live consumption."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import PstrykApi, PstrykAuthError, PstrykError
from .const import (
    BALANCE_KEY,
    CONF_SCAN_INTERVAL,
    DAILY_REFRESH,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    EXPORT_KEY,
    IMPORT_KEY,
    METER_VALUES_KEYS,
    MINUTE_LOOKBACK,
)

_LOGGER = logging.getLogger(__name__)


def _block(metrics: dict[str, Any] | None, *names: str) -> dict[str, Any]:
    """Return the first metric block present under any of the given names."""
    if not isinstance(metrics, dict):
        return {}
    for name in names:
        value = metrics.get(name)
        if isinstance(value, dict):
            return value
    return {}


def _num(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


@dataclass
class PstrykData:
    """Snapshot exposed to the sensors."""

    # Average power over the last complete minute (W)
    import_power: float | None = None
    export_power: float | None = None
    net_power: float | None = None
    minute_start: datetime | None = None
    minute_end: datetime | None = None
    # Partial values of the minute in progress (kWh so far)
    live_minute: dict[str, Any] = field(default_factory=dict)
    # Today's totals (local day)
    import_today: float | None = None
    export_today: float | None = None
    balance_today: float | None = None
    cost_today: dict[str, Any] = field(default_factory=dict)
    # Raw temporal=latest response (shape undocumented, kept for diagnostics)
    latest: dict[str, Any] = field(default_factory=dict)


class PstrykCoordinator(DataUpdateCoordinator[PstrykData]):
    """Polls the unified-metrics endpoint."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: PstrykApi) -> None:
        interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=interval),
        )
        self.api = api
        self._daily_fetched: datetime | None = None
        self._daily: dict[str, Any] = {}
        self._latest_supported = True

    async def _async_update_data(self) -> PstrykData:
        now = dt_util.utcnow()
        data = PstrykData()
        try:
            await self._fetch_minute(now, data)
            await self._fetch_daily(now, data)
            await self._fetch_latest(now, data)
        except PstrykAuthError as err:
            raise ConfigEntryAuthFailed("Pstryk API token was rejected") from err
        except PstrykError as err:
            raise UpdateFailed(f"Error talking to Pstryk API: {err}") from err
        return data

    async def _fetch_minute(self, now: datetime, data: PstrykData) -> None:
        resp = await self.api.unified_metrics(
            metrics="meter_values",
            resolution="minute",
            window_start=now - MINUTE_LOOKBACK,
            window_end=now,
        )
        frames = resp.get("frames") or []
        # Newest complete minute that actually has an import reading.
        for frame in reversed(frames):
            mv = _block(frame.get("metrics"), *METER_VALUES_KEYS)
            if frame.get("is_live"):
                data.live_minute = {
                    "start": frame.get("start"),
                    **{k: v for k, v in mv.items() if v is not None},
                }
                continue
            imp = _num(mv.get(IMPORT_KEY))
            if imp is None:
                continue
            exp = _num(mv.get(EXPORT_KEY)) or 0.0
            # kWh in one minute -> average W over that minute
            data.import_power = round(imp * 60_000, 1)
            data.export_power = round(exp * 60_000, 1)
            bal = _num(mv.get(BALANCE_KEY))
            data.net_power = round((bal if bal is not None else imp - exp) * 60_000, 1)
            data.minute_start = dt_util.parse_datetime(frame.get("start") or "")
            data.minute_end = dt_util.parse_datetime(frame.get("end") or "")
            break

    async def _fetch_daily(self, now: datetime, data: PstrykData) -> None:
        if self._daily_fetched is None or now - self._daily_fetched >= DAILY_REFRESH:
            tz = str(self.hass.config.time_zone or "Europe/Warsaw")
            local_midnight = dt_util.start_of_local_day()
            try:
                resp = await self.api.unified_metrics(
                    metrics="meter_values,cost",
                    resolution="day",
                    window_start=local_midnight,
                    window_end=now,
                    for_tz=tz,
                )
            except PstrykAuthError:
                raise
            except PstrykError as err:
                # Daily totals are a nice-to-have; keep live power working.
                _LOGGER.debug("Daily totals unavailable: %s", err)
                resp = None
            if resp is not None:
                frames = resp.get("frames") or []
                frame = frames[-1] if frames else {}
                self._daily = frame.get("metrics") or {}
                self._daily_fetched = now

        mv = _block(self._daily, *METER_VALUES_KEYS)
        data.import_today = _num(mv.get(IMPORT_KEY))
        data.export_today = _num(mv.get(EXPORT_KEY))
        data.balance_today = _num(mv.get(BALANCE_KEY))
        data.cost_today = _block(self._daily, "cost")

    async def _fetch_latest(self, now: datetime, data: PstrykData) -> None:
        if not self._latest_supported:
            return
        try:
            resp = await self.api.unified_metrics(
                metrics="meter_values",
                resolution="minute",
                window_start=now - timedelta(minutes=5),
                temporal="latest",
            )
        except PstrykAuthError:
            raise
        except PstrykError as err:
            _LOGGER.debug("temporal=latest not available, disabling: %s", err)
            self._latest_supported = False
            return
        data.latest = resp.get("frames") or {}
