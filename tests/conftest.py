"""Unit tests run in English with an isolated settings file, whatever the machine's display language is."""
import pytest

from app import i18n


@pytest.fixture(autouse=True)
def _english(monkeypatch, tmp_path):
    monkeypatch.setenv("COOL68_LANG", "en")
    monkeypatch.setattr(i18n, "SETTINGS_PATH", tmp_path / "settings.json")
    i18n.set_language("en")
    yield
    i18n.set_language("en")
