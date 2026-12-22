# Up.coop Home Assistant Integration

[![HACS Default](https://img.shields.io/badge/HACS-Default-orange.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/Ducatel/UpCoopHomeAssistant)](https://github.com/Ducatel/UpCoopHomeAssistant/releases)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A **custom Home Assistant integration** for monitoring your **Up.coop** CESU balances (e-CESU and paper CESU) through sensors.

## Features

- **Two sensors**:
  - `sensor.up_cesu_<code_cesu>_e_cesu_balance` - Current e-CESU balance in €
  - `sensor.up_cesu_<code_cesu>_paper_cesu_balance` - Current paper CESU balance in €
- **Automatic updates**: Data is refreshed every 6 hours (configurable)
- **Secure authentication**: Uses your Up CESU code and password
- **HACS compatible**: Easy installation via HACS
- **Docker support**: Works with the official Home Assistant Docker image and the provided Compose file
- **Localized UI**: Configuration and sensor names are available in English and French

## Requirements

- Home Assistant 2024.10.0 or later
- `aiohttp` and `beautifulsoup4` (installed automatically by Home Assistant)
- No browser or Playwright installation is required

## Installation

### Option 1: Via HACS (Recommended)

1. Open HACS in your Home Assistant
2. Go to **Integrations** tab
3. Click **Add** and search for "Up.coop"
4. Click **Install**
5. Restart Home Assistant
6. Add the integration via **Settings > Devices & Services > Add Integration > Up.coop**

### Option 2: Manual Installation

1. Copy the `custom_components/up_cesu` directory to your Home Assistant `custom_components` directory
2. Restart Home Assistant
3. Add the integration via **Settings > Devices & Services > Add Integration > Up.coop**

## Configuration

1. After installation, go to **Settings > Devices & Services**
2. Click **Add Integration**
3. Search for and select **Up.coop**
4. Enter your **Code CESU** and **Password**
5. Click **Submit**

The integration will validate your credentials and create two sensors:
- One for your e-CESU balance
- One for your paper CESU balance

### Configuration Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| Code CESU | string | required | Your Up CESU code |
| Password | string | required | Your Up CESU password |

### Rescan frequency

Open **Settings > Devices & Services > Up.coop > Configure** to change the
**Refresh frequency (hours)** option. The default is **6 hours**, and the allowed
range is **1 to 168 hours**. Saving the option reloads the integration so the new
interval is applied without a Home Assistant restart.

### Localization

The integration uses the Home Assistant translation convention:

- `strings.json` is the English source catalog;
- `translations/en.json` and `translations/fr.json` contain the English and French UI texts;
- the `entity.sensor.*` entries are linked to the sensors through their `translation_key`.

## Usage

Once configured, the sensors will appear in your Home Assistant and can be used in:

- **Dashboards**: Add the sensors to any Lovelace dashboard
- **Automations**: Trigger automations based on balance changes
- **Templates**: Use in template sensors or other integrations
- **Notifications**: Get alerts when balance is low

### Example Automation

```yaml
automation:
  - alias: "Notify when e-CESU balance is low"
    trigger:
      - platform: numeric_state
        entity_id: sensor.up_cesu_12345_e_cesu_balance
        below: 50
    action:
      - service: notify.notify
        data:
          message: "Your e-CESU balance is below 50€!"
```

## Troubleshooting

### Authentication Failed

**Error**: "Invalid code CESU or password"

**Solution**:
- Verify your code CESU and password are correct
- Check if Up CESU website is accessible
- Try logging in manually at https://monespace-cheque-domicile.up.coop/beneficiaire/

### Sensors Showing as Unavailable

**Error**: Sensors show "Unavailable" state

**Solution**:
- Check Home Assistant logs for errors
- Enable debug logging for the integration:
  ```yaml
  logger:
    default: info
    logs:
      custom_components.up_cesu: debug
  ```
- Verify your internet connection
- Check if the Up CESU website has changed its structure

### HTTP or Cloudflare Issues

**Error**: "Cloudflare challenge" or "Error fetching Up CESU data"

**Solution**:
- Verify that Home Assistant can reach `monespace-cheque-domicile.up.coop`
- Check that the Up CESU login form and `dashboardSolde` endpoint have not changed
- If the hosting IP is blocked by Cloudflare, direct HTTP access may not be possible

## Docker Compose

Copy `.env.example` to `.env`, then start Home Assistant with the integration mounted:

```bash
cp .env.example .env
docker compose up -d
```

Home Assistant is available on `http://localhost:8123` by default. Stop it with:

```bash
docker compose down
```

The `ha-config/` directory is persistent and is excluded from Git. To run the optional container tests, set `RUN_HA_CONTAINER_TESTS=1` in `.env`. The sensor test additionally requires `HA_LOGIN` and `HA_PASSWORD` and an existing Up.coop config entry in that directory; these Home Assistant credentials are separate from the Up CESU `LOGIN` and `PASSWORD` values.

## Development

### Setup

```bash
# Create virtual environment
uv venv .venv

# Activate environment
# Windows: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt
uv pip install homeassistant
```

### Running Tests

```bash
# Install test dependencies
uv pip install -r tests/requirements.txt

# Run all tests
uv run pytest tests/ -v -s

# Run specific test
uv run pytest tests/test_api.py::test_real_api_call -v -s

# Optional Docker container tests (requires RUN_HA_CONTAINER_TESTS=1)
uv run pytest tests/test_container_integration.py -v
```

### Project Structure

```
UpCoopHomeAssistant/
├── custom_components/
│   └── up_cesu/
│       ├── __init__.py          # Integration setup/teardown
│       ├── api.py               # aiohttp client for the Up CESU portal
│       ├── config_flow.py       # Configuration UI flow
│       ├── const.py             # Constants
│       ├── coordinator.py       # Data update coordinator
│       ├── sensor.py            # Sensor entities
│       ├── manifest.json        # Integration metadata
│       ├── strings.json         # English source strings
│       ├── translations/
│       │   ├── en.json          # English translations
│       │   └── fr.json          # French translations
│       └── brand/
│           └── icon.png         # Integration icon
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Docker Compose fixture
│   ├── test_api.py             # API tests
│   ├── test_api_aiohttp.py     # Simulated aiohttp portal tests
│   ├── test_container_integration.py  # Optional Docker tests
│   ├── test_config_flow.py     # Config flow tests
│   ├── test_coordinator.py     # Coordinator tests
│   ├── test_options_flow.py    # Scan interval options tests
│   ├── test_sensor.py          # Sensor tests
│   └── test_translations.py    # Translation catalog tests
├── docker-compose.yml          # Home Assistant test container
├── .env.example                # Docker and test configuration example
├── requirements.txt            # Development dependencies
├── tests/requirements.txt      # Test dependencies
├── pytest.ini                 # Pytest configuration
├── README.md                  # This file
├── AGENTS.md                  # AI agent guide
└── .gitignore
```

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests to ensure everything works
5. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

- **Issues**: [GitHub Issues](https://github.com/Ducatel/UpCoopHomeAssistant/issues)
- **Discussions**: [GitHub Discussions](https://github.com/Ducatel/UpCoopHomeAssistant/discussions)
- **Home Assistant Community**: [Community Forum](https://community.home-assistant.io/)

## Credits

- **Author**: Ducatel
- **Inspiration**: Shiva Home Assistant integration
- **Dependencies**: aiohttp, BeautifulSoup, Home Assistant

---

*This integration is not officially affiliated with Up CESU or Up Coop.*
