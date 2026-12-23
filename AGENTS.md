# Up.coop Home Assistant Integration - Agent Guide

This document helps AI agents (like opencode) understand how to work with this repository.

## 📦 Project Overview

This is a **custom Home Assistant integration** for **Up.coop**, a French service for managing CESU (Chèque Emploi Service Universel) balances. The integration allows users to monitor their e-CESU and paper CESU balances through Home Assistant sensors.

## 🛠️ Development Environment

### Package Manager
- **Tool**: `uv` (Ultra-fast Python package manager)
- **Website**: https://github.com/astral-sh/uv
- **Installation**: 
  - **Linux/macOS**: `curl -LsSf https://astral.sh/uv/install.sh | sh`
  - **Windows (PowerShell)**: `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`

### Virtual Environment
- **Tool**: Python venv managed by `uv`
- **Location**: `.venv/` in the project root
- **Activation**:
  - **Windows (PowerShell)**: `.\.venv\Scripts\Activate.ps1`
  - **Linux/macOS (bash)**: `source .venv/bin/activate`

### Python Version
- **Required**: Python 3.10+
- **Recommended**: Python 3.12 (used in development)

### Docker Target
- **Image**: Official Home Assistant Docker image (`ghcr.io/home-assistant/home-assistant:stable`)
- **Usage**: This integration is designed to work within the official Home Assistant container
- **Testing**: Use `homeassistant` package from PyPI for local testing (latest stable version)

## 📁 Project Structure

```
UpCoopHomeAssistant/
├── custom_components/
│   └── up_coop/
│       ├── __init__.py          # Integration setup/teardown
│       ├── api.py               # aiohttp client for the Up CESU portal
│       ├── config_flow.py       # Configuration UI flow
│       ├── const.py             # Constants and configuration keys
│       ├── coordinator.py       # Data update coordinator
│       ├── sensor.py            # Sensor platform implementation
│       ├── manifest.json       # Integration metadata
│       ├── strings.json         # English source strings
│       ├── translations/
│       │   ├── en.json          # English translations
│       │   └── fr.json          # French translations
│       └── brand/
│           └── icon.png         # Integration icon
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Docker Compose fixture
│   ├── test_api.py             # Tests for API client
│   ├── test_api_aiohttp.py     # Simulated aiohttp portal tests
│   ├── test_container_integration.py  # Optional Docker tests
│   ├── test_config_flow.py     # Config flow tests
│   ├── test_coordinator.py     # Tests for coordinator
│   ├── test_options_flow.py    # Scan interval options tests
│   ├── test_sensor.py          # Tests for sensors
│   ├── test_translations.py    # Translation catalog tests
│   └── requirements.txt        # Test dependencies
├── docker-compose.yml          # Home Assistant test container
├── .env.example                # Docker and test configuration example
├── requirements.txt            # Development dependencies
├── AGENTS.md                  # This file - for AI agents
├── README.md                  # User documentation
└── .venv/                     # Virtual environment (excluded from git)
```

## 🚀 Common Commands

### Setup Development Environment
```powershell
# Create virtual environment with uv
uv venv .venv

# Activate the virtual environment (Windows)
.\.venv\Scripts\Activate.ps1

# Activate the virtual environment (Linux/macOS)
source .venv/bin/activate

# Install development dependencies
uv pip install -r requirements.txt pytest pytest-asyncio
```

### Install Home Assistant for Testing
```powershell
# Install Home Assistant (latest stable version)
uv pip install homeassistant
```

### Run Tests
```powershell
# Install test dependencies
uv pip install -r tests/requirements.txt

# Run all tests (Windows)
uv run pytest tests/ -v

# Run all tests (Linux/macOS)
uv run pytest tests/ -v

# Run tests with shorter output
uv run pytest tests/ -v --tb=short

# Run specific test file
uv run pytest tests/test_api.py -v

# Run specific test
uv run pytest tests/test_api_aiohttp.py -v
```

### Run Linting/Type Checking
```powershell
# Note: This project doesn't currently have linting configured
# If you want to add it, consider:
# - ruff for linting
# - mypy for type checking
```

## 📝 Key Files and Their Purpose

### `custom_components/up_coop/const.py`
- Contains all constants used by the integration
- Base URLs, configuration keys
- **Important**: `scan_interval_hours` is configurable in the options flow;
  default: 24 hours, allowed range: 1–168 hours

### `custom_components/up_coop/api.py`
- **UpCesuClient**: Main client class using `aiohttp.ClientSession`
  - Gets the login form and preserves its cookies and CSRF token
  - Submits the code CESU and password through the portal's HTTP form
  - Calls the authenticated `dashboardSolde` JSON endpoint
  - Handles double-encoded JSON and provides an HTML parsing fallback
- **Authentication Flow**:
  1. GET the login page
  2. Extract the form action and hidden CSRF fields
  3. POST the code CESU and password
  4. GET `/beneficiaire/dashboardSolde` with the authenticated session
  5. Extract `montantEcesu` and `montantCesuPapier`
- **Key Methods**:
  - `async_fetch()`: Main method to fetch balance data
  - `_parse_login_form()`: Extract the HTTP login form
  - `_extract_balances_from_json()`: Parse balance JSON

### `custom_components/up_coop/coordinator.py`
- **UpCesuDataUpdateCoordinator**: Manages data updates
- Inherits from Home Assistant's `DataUpdateCoordinator`
- **Update Interval**: `scan_interval_hours` option (default: 24 hours, range: 1–168)
- **Key Methods**:
  - `_async_update_data()`: Fetch and update data

### `custom_components/up_coop/sensor.py`
- **UpCesuSensor**: Sensor entity for Home Assistant
- Creates sensors for: e-CESU balance, paper CESU balance and last update
- **Key Features**:
  - Extracts values from coordinator data
  - Handles availability
  - Uses `translation_key` values linked to `entity.sensor.*` in strings/translations

### `custom_components/up_coop/config_flow.py`
- **ConfigFlow**: Handles integration configuration via UI
- **Key Features**:
  - Registers with `domain=DOMAIN` and uses a password text selector
  - Validates credentials with Home Assistant's shared aiohttp session
  - Sets unique ID based on code CESU
  - Prevents duplicate configurations
  - Provides an options flow for `scan_interval_hours`; option changes reload the entry

### `custom_components/up_coop/__init__.py`
- Integration setup and teardown
- **Key Functions**:
  - `async_setup_entry()`: Set up integration from config entry
  - `async_unload_entry()`: Clean up integration

## 🔧 Configuration

### Integration Configuration
- **Required**: Code CESU and password
- **Update Interval**: 24 hours (default, configurable in const.py)

### Sensor Types
- `sensor.up_coop_<code_cesu>_e_cesu_balance`: e-CESU balance in €
- `sensor.up_coop_<code_cesu>_paper_cesu_balance`: Paper CESU balance in €
- `sensor.up_coop_<code_cesu>_last_update`: Last successful update, with `consecutive_failures`

## 🧪 Testing

### Test Dependencies
- pytest>=7.0.0
- pytest-asyncio>=0.21.0
- aiohttp>=3.9.0
- beautifulsoup4>=4.12.0
- homeassistant (latest stable version)
- requests (Docker container integration tests)

### Running Tests in CI
```yaml
# Example GitHub Actions workflow
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Install uv
        run: curl -LsSf https://astral.sh/uv/install.sh | sh
      - name: Install dependencies
        run: uv pip install -r tests/requirements.txt
      - name: Run tests
        run: uv run pytest tests/ -v
```

## 🐳 Docker Compose Tests

Copy `.env.example` to `.env` and adjust `HA_PORT` and `HA_CONFIG_PATH` if needed.
Start the test container with `docker compose up -d`; the integration is mounted
from `custom_components/up_coop` and no browser service is required.

The container tests are opt-in with `RUN_HA_CONTAINER_TESTS=1`. The optional sensor
test also needs `HA_LOGIN` and `HA_PASSWORD` for Home Assistant and an existing
Up.coop config entry in `ha-config/`. Keep these separate from Up CESU `LOGIN` and
`PASSWORD`. Run them with:

```powershell
uv run pytest tests/test_container_integration.py -v
```

## 🐛 Debugging

### Enable Debug Logging in Home Assistant
1. Go to **Settings** > **System** > **Logging**
2. Add a new logger:
   - Logger: `custom_components.up_coop`
   - Level: Debug

### Common Issues

#### Authentication Failures
- **Cause**: Invalid credentials, Cloudflare protection, site changes
- **Debug**: Check logs for "Cloudflare", "cookie consent", "Login failed"
- **Solution**: Verify credentials, check if Up CESU changed their login flow

#### HTTP or Cloudflare Issues
- **Cause**: Network timeout, Cloudflare challenge, or changed portal endpoints
- **Debug**: Check logs for "Cloudflare", "HTTP", and "timeout"
- **Solution**: Verify connectivity and check the login and `dashboardSolde` endpoints

#### Sensors Showing as Unavailable
- **Cause**: `coordinator.last_update_success` is False or `native_value` is None
- **Debug**: Check if data fetch succeeded in logs
- **Note**: Sensors with value 0 are considered available

## 🔒 Security Considerations

### Sensitive Data
- **Never log**: Passwords, full HTML responses with personal data
- **Masked in logs**: Passwords are logged as `[REDACTED]`

### Credentials Storage
- Stored in Home Assistant's config entries (encrypted at rest in HA)
- Not logged or exposed in frontend

## 📝 Release Process

1. Update version in `manifest.json`
2. Update changelog in README.md
3. Test with real Up CESU credentials
4. Commit changes with message following [Conventional Commits](https://www.conventionalcommits.org/)
5. Create GitHub release
6. Submit to HACS (if applicable)

### 🎉 Release Titles and Descriptions

When asked for help publishing a release, provide **10 possible release titles**, each with its own **description**. Write the titles and descriptions in **English**, using a **joyful tone** and **emojis**.

## 🤖 AI Agent Tips

### When Working on This Repo:
1. **Always check `const.py` first** - Most configuration is there
2. **Use `uv` for package management** - Don't use pip directly
3. **Activate the venv** before running commands
4. **Install Home Assistant** for testing: `uv pip install homeassistant`
5. **Install dependencies**: `uv pip install -r requirements.txt`
6. **Run tests** to verify changes: `uv run pytest tests/ -v`

### Common Tasks:
- **Adding a new sensor**: Update sensor descriptions in `sensor.py`
- **Changing update frequency**: Use the integration options flow (`scan_interval_hours`)
- **Modifying authentication**: Update `api.py`
- **Adding configuration options**: Update `config_flow.py` and `const.py`

### Debugging Tips:
- **Check logs** for `custom_components.up_coop`
- **Enable debug logging** in Home Assistant
- **Test with real credentials** to verify authentication flow
- **Verify HTML structure** if scraping fails (site may have changed)

## 📞 Support

- **Issues**: https://github.com/Ducatel/UpCoopHomeAssistant/issues
- **Documentation**: https://github.com/Ducatel/UpCoopHomeAssistant
- **Home Assistant Community**: https://community.home-assistant.io/

## 🐳 Docker Considerations

The integration uses only Python HTTP libraries and does not require Chromium,
Playwright browsers, or additional system packages.

### Testing in Docker
The recommended test setup is the provided `docker-compose.yml`:

```bash
cp .env.example .env
docker compose up -d
docker compose down
```

Home Assistant will install the Python requirements declared in `manifest.json`.
The integration is mounted from `custom_components/up_coop`; no browser service is needed.
