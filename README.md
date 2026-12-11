# Pstryk Live Consumption for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![Validate](https://github.com/YOUR_GITHUB_USER/ha-pstryk-live/actions/workflows/validate.yml/badge.svg)](https://github.com/YOUR_GITHUB_USER/ha-pstryk-live/actions/workflows/validate.yml)

Shows your home's live electricity consumption, today's energy and today's cost
from the [Pstryk API](https://api.pstryk.pl/integrations/swagger/).

## Installation (HACS)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=YOUR_GITHUB_USER&repository=ha-pstryk-live&category=integration)

Or manually in HACS:

1. HACS → ⋮ (top right) → **Custom repositories**.
2. Repository: `https://github.com/YOUR_GITHUB_USER/ha-pstryk-live`, Type: **Integration** → **Add**.
3. Search for **Pstryk Live Consumption** → **Download**.
4. Restart Home Assistant.

Then add it:

[![Open your Home Assistant instance and start setting up the integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=pstryk_live)

Settings → Devices & services → **Add integration** → **Pstryk Live Consumption**,
and paste your Pstryk API token (`sk-...`, from the Pstryk app).

### Manual installation

Copy `custom_components/pstryk_live` into your Home Assistant
`config/custom_components/` folder and restart.

## Entities

| Entity | Meaning |
|---|---|
| Import power (W) | Average power drawn from the grid in the last complete minute |
| Export power (W) | Average power sent to the grid in the last complete minute |
| Net power (W) | Import − export |
| Energy imported today (kWh) | Usable in the Energy dashboard |
| Energy exported today (kWh) | Usable in the Energy dashboard |
| Cost today (PLN) | All cost fields from Pstryk are shown as attributes |
| Last reading (diagnostic) | Time of the minute the power values come from |

Power is computed from Pstryk's per-minute meter data (kWh × 60 000 = W).
Minute data can arrive a few minutes late, so the value is the newest minute
Pstryk has published. The minute in progress is shown in the `live_minute` attribute.

## Options

Update interval: 60 s by default, minimum 30 s (Settings → Devices & services →
Pstryk Live Consumption → Configure). Today's totals refresh every 5 minutes.

## Disclaimer

Not affiliated with or endorsed by Pstryk.
