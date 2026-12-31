# Up.coop for Home Assistant

[![codecov](https://codecov.io/gh/Ducatel/UpCoopHomeAssistant/graph/badge.svg?token=2NGN1WWL35)](https://codecov.io/gh/Ducatel/UpCoopHomeAssistant)
[![GitHub Release](https://img.shields.io/github/v/release/Ducatel/UpCoopHomeAssistant)](https://github.com/Ducatel/UpCoopHomeAssistant/releases)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Validate](https://github.com/Ducatel/UpCoopHomeAssistant/actions/workflows/validate.yml/badge.svg)](https://github.com/Ducatel/UpCoopHomeAssistant/actions/workflows/validate.yml)
![Installations](https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&label=installations&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=%24.up_coop.total)

Keep your Up.coop CESU balances close at hand! 🌞 This custom Home Assistant integration turns your e-CESU and paper CESU balances into friendly sensors, with a little extra health monitoring on the side.

## Features

- **Three happy sensors**:
  - `sensor.up_coop_<code_cesu>_e_cesu_balance` — current e-CESU balance in €
  - `sensor.up_coop_<code_cesu>_paper_cesu_balance` — current paper CESU balance in €
  - `sensor.up_coop_<code_cesu>_last_update` — last successful update, with a `consecutive_failures` attribute
- **A refresh rhythm that fits you**: updates every **24 hours** by default, configurable from **1 to 168 hours**
- **Secure authentication**: uses your Up CESU code and password
- **HACS compatible**: easy installation straight from Home Assistant
- **Docker support**: works with the official Home Assistant Docker image and the provided Compose file
- **Localized UI**: configuration and sensor names are available in English and French

## Requirements

- Home Assistant 2024.10.0 or later
- `aiohttp` and `beautifulsoup4`, installed automatically by Home Assistant

## Installation

[![Add to Home assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Ducatel&repository=UpCoopHomeAssistant&category=integration)

### Option 1: Via HACS (recommended)

1. Open HACS in your Home Assistant
2. Go to **Integrations** and click **Add**
3. Search for **Up.coop** and click **Install**
4. Restart Home Assistant
5. Add the integration via **Settings > Devices & Services > Add Integration > Up.coop**

### Option 2: Manual installation

1. Copy the `custom_components/up_coop` directory into your Home Assistant `custom_components` directory
2. Restart Home Assistant
3. Add the integration via **Settings > Devices & Services > Add Integration > Up.coop**

## Configuration

1. Go to **Settings > Devices & Services**
2. Click **Add Integration**
3. Search for and select **Up.coop**
4. Enter your **CESU code** and **password**
5. Click **Submit**

The integration validates your credentials and creates three sensors:

- one for your e-CESU balance;
- one for your paper CESU balance;
- one for the last successful update and consecutive refresh failures.

### Configuration options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| CESU code | string | required | Your Up.coop CESU code |
| Password | string | required | Your Up.coop password |
| Refresh frequency | integer | 24 hours | How often balances are refreshed, from 1 to 168 hours |

Open **Settings > Devices & Services > Up.coop > Configure** to change the **Refresh frequency (hours)** option. Saving the option reloads the integration, so the new interval is applied without a Home Assistant restart.

### Localization

The integration follows the Home Assistant translation convention:

- `strings.json` is the English source catalog;
- `translations/en.json` and `translations/fr.json` contain the English and French UI texts;
- the `entity.sensor.*` entries are linked to the sensors through their `translation_key`.

## Usage

Once configured, your sensors are ready for:

- **Dashboards**: add them to any Lovelace dashboard
- **Automations**: react to balance changes or refresh failures
- **Templates**: reuse the values in template sensors or other integrations
- **Notifications**: get a friendly heads-up when a balance is low

### Example automation

```yaml
automation:
  - alias: "Notify when e-CESU balance is low"
    trigger:
      - platform: numeric_state
        entity_id: sensor.up_coop_12345_e_cesu_balance
        below: 50
    action:
      - service: notify.notify
        data:
          message: "Your e-CESU balance is below 50€!"
```

## Troubleshooting

### Authentication failed

**Error**: `Invalid CESU code or password`

**Solution**:
- Double-check your CESU code and password
- Make sure the Up.coop website is accessible
- Try logging in manually at https://monespace-cheque-domicile.up.coop/beneficiaire/

### Sensors showing as unavailable

**Error**: sensors show an `Unavailable` state

**Solution**:
- Check the Home Assistant logs for errors
- Enable debug logging for the integration:

  ```yaml
  logger:
    default: info
    logs:
      custom_components.up_coop: debug
  ```

- Verify your internet connection and check whether the Up.coop website has changed

### HTTP or Cloudflare issues

**Error**: `Cloudflare challenge` or `Error fetching Up CESU data`

**Solution**:
- Verify that Home Assistant can reach `monespace-cheque-domicile.up.coop`
- Check whether the login form or the `dashboardSolde` endpoint has changed
- If your hosting IP is blocked by Cloudflare, direct HTTP access may not be possible

## Docker Compose

Copy `.env.example` to `.env`, adjust the values if needed, then start Home Assistant with the integration mounted:

```bash
cp .env.example .env
docker compose up -d
```

Home Assistant is available at `http://localhost:8123` by default. Stop it with:

```bash
docker compose down
```

The `ha-config/` directory is persistent and excluded from Git. To run the optional container tests, set `RUN_HA_CONTAINER_TESTS=1` in `.env`. The sensor test also requires `HA_LOGIN` and `HA_PASSWORD` and an existing Up.coop config entry in that directory. These Home Assistant credentials are separate from the Up CESU `LOGIN` and `PASSWORD` values.

## Development

### Setup

```bash
# Create virtual environment
uv venv .venv

# Activate the environment
# Windows: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

# Install development dependencies
uv pip install -r requirements.txt
uv pip install homeassistant
```

### Running tests

```bash
# Install test dependencies
uv pip install -r tests/requirements.txt

# Run all tests
uv run pytest tests/ -v -s

# Run a specific test
uv run pytest tests/test_api.py::test_real_api_call -v -s

# Optional Docker container tests (requires RUN_HA_CONTAINER_TESTS=1)
uv run pytest tests/test_container_integration.py -v
```

## Changelog

### 0.2.3 — 2026-12-31

- Removed the config-entry update listener and switched to `OptionsFlowWithReload` to avoid duplicate reloads and warnings after reauthentication.
- Preserved automatic reloading when the scan interval options are saved.
- Updated regression tests for the new reload behavior.

### 0.2.2 — 2026-12-30

- Used a dedicated HTTP session for Up.coop login during setup and reauthentication, keeping portal cookies separate from Home Assistant's shared session.
- Added a regression test for the isolated validation session.

### 0.2.1 — 2026-12-29

- Added a Home Assistant reauthentication flow for changed Up.coop passwords.
- Preserved authentication failures during initial setup so reauthentication starts correctly.
- Added English and French reauthentication translations and regression tests.

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## Support

- **Issues**: [GitHub Issues](https://github.com/Ducatel/UpCoopHomeAssistant/issues)
- **Discussions**: [GitHub Discussions](https://github.com/Ducatel/UpCoopHomeAssistant/discussions)
- **Home Assistant Community**: [Community Forum](https://community.home-assistant.io/)

## Credits

- **Author**: Ducatel
- **Inspiration**: Shiva Home Assistant integration
- **Dependencies**: aiohttp, BeautifulSoup and Home Assistant

## Proudly built with Mistral AI Vibe 🧡

This project was **proudly developed with the help of
[Mistral AI Vibe](https://mistral.ai)** — from taming CESU balances to
shipping the final integration, the coding agent did the heavy lifting while the human
steered the ship.

If you enjoy this project and would like to **sponsor its journey**, the author would
be absolutely delighted! Your support keeps the commits coming and the adventures
going. 💛

---

*This integration is not officially affiliated with Up CESU or Up Coop.*
