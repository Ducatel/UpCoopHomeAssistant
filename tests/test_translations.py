"""Tests for Home Assistant strings and translation catalogs."""

from __future__ import annotations

import json
from pathlib import Path

from custom_components.up_coop.const import CONF_PASSWORD, CONF_SCAN_INTERVAL_HOURS
from custom_components.up_coop.sensor import DESCRIPTIONS


COMPONENT_DIR = Path(__file__).parents[1] / "custom_components" / "up_coop"


def load_catalog(name: str) -> dict:
    """Load a translation catalog from the integration directory."""
    return json.loads((COMPONENT_DIR / name).read_text(encoding="utf-8"))


def test_english_catalog_matches_strings_source():
    """The English translation must stay synchronized with strings.json."""
    assert load_catalog("translations/en.json") == load_catalog("strings.json")


def test_translation_catalogs_have_the_same_keys():
    """English and French catalogs must expose identical translation keys."""
    english = load_catalog("translations/en.json")
    french = load_catalog("translations/fr.json")

    def key_paths(value: dict, prefix: str = "") -> set[str]:
        paths = set()
        for key, child in value.items():
            path = f"{prefix}.{key}" if prefix else key
            paths.add(path)
            if isinstance(child, dict):
                paths.update(key_paths(child, path))
        return paths

    assert key_paths(english) == key_paths(french)


def test_entity_translation_keys_match_sensor_descriptions():
    """Every sensor must have a corresponding entity translation entry."""
    for catalog_name in ("strings.json", "translations/en.json", "translations/fr.json"):
        catalog = load_catalog(catalog_name)
        entity_names = catalog["entity"]["sensor"]
        expected_keys = {description.key for description in DESCRIPTIONS} | {"last_update"}
        assert set(entity_names) == expected_keys
        for description in DESCRIPTIONS:
            assert description.translation_key == description.key
            assert entity_names[description.key]["name"]
        assert entity_names["last_update"]["name"]


def test_config_flow_has_translation_for_every_error():
    """The unknown error used by the config flow must be translated too."""
    for catalog_name in ("strings.json", "translations/en.json", "translations/fr.json"):
        errors = load_catalog(catalog_name)["config"]["error"]
        assert {"invalid_auth", "cannot_connect", "unknown"} <= set(errors)


def test_options_have_translations_in_all_catalogs():
    """The scan interval option must be labelled in every language."""
    for catalog_name in ("strings.json", "translations/en.json", "translations/fr.json"):
        options = load_catalog(catalog_name)["options"]
        data = options["step"]["init"]["data"]
        assert data[CONF_SCAN_INTERVAL_HOURS]


def test_reauth_confirm_has_translations_in_all_catalogs():
    """The new-password form must be labelled in every language."""
    for catalog_name in ("strings.json", "translations/en.json", "translations/fr.json"):
        step = load_catalog(catalog_name)["config"]["step"]["reauth_confirm"]
        assert step["title"]
        assert step["description"]
        assert step["data"][CONF_PASSWORD]
