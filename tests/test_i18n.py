"""Translation layer: English is the default, zh_CN is opt-in, missing strings fall back to English."""
import ctypes
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QLabel

import cool68
from app import effects, i18n, keys
from app.locales.zh_cn import TRANSLATIONS


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_normalise_accepts_common_spellings():
    assert i18n.normalise("zh_CN") == "zh_CN"
    assert i18n.normalise("zh-CN") == "zh_CN"
    assert i18n.normalise("zh") == "zh_CN"
    assert i18n.normalise("zh-Hans") == "zh_CN"
    assert i18n.normalise("en") == "en"
    assert i18n.normalise("en-GB") == "en"
    assert i18n.normalise("fr") is None
    assert i18n.normalise("") is None
    assert i18n.normalise(None) is None


def test_english_is_used_when_nothing_asks_for_chinese(monkeypatch):
    monkeypatch.delenv("COOL68_LANG", raising=False)
    monkeypatch.setattr(i18n, "system_language", lambda: "en")
    assert i18n.detect_language([]) == "en"
    i18n.set_language("en")
    assert i18n.tr("Dashboard") == "Dashboard"
    assert keys.describe(0x00010600) == "Copy"


def test_system_language_is_used_when_nothing_else_is_set(monkeypatch):
    monkeypatch.delenv("COOL68_LANG", raising=False)
    monkeypatch.setattr(i18n, "system_language", lambda: "zh_CN")
    assert i18n.detect_language([]) == "zh_CN"


def test_environment_variable_selects_language(monkeypatch):
    monkeypatch.setenv("COOL68_LANG", "zh-CN")
    monkeypatch.setattr(i18n, "system_language", lambda: "en")
    assert i18n.detect_language([]) == "zh_CN"


def test_command_line_wins_over_environment_and_system(monkeypatch):
    monkeypatch.setenv("COOL68_LANG", "en")
    monkeypatch.setattr(i18n, "system_language", lambda: "en")
    assert i18n.language_from_argv(["gui.py", "--lang", "zh_CN"]) == "zh_CN"
    assert i18n.language_from_argv(["gui.py", "--lang=zh-CN"]) == "zh-CN"
    assert i18n.language_from_argv(["gui.py"]) is None
    assert i18n.detect_language(["gui.py", "--lang", "zh_CN"]) == "zh_CN"
    assert i18n.detect_language(["gui.py", "--lang=en"]) == "en"


def test_saved_choice_is_used_when_no_env_or_cli_override(monkeypatch):
    monkeypatch.delenv("COOL68_LANG", raising=False)
    monkeypatch.setattr(i18n, "system_language", lambda: "en")
    assert i18n.saved_language() is None
    assert i18n.detect_language([]) == "en"
    assert i18n.save_language("zh-CN") == "zh_CN"
    assert i18n.saved_language() == "zh_CN"
    assert i18n.detect_language([]) == "zh_CN"
    # explicit overrides still win over the saved choice
    assert i18n.detect_language(["gui.py", "--lang", "en"]) == "en"
    monkeypatch.setenv("COOL68_LANG", "en")
    assert i18n.detect_language([]) == "en"


def test_corrupt_or_unknown_settings_file_is_ignored(monkeypatch):
    monkeypatch.delenv("COOL68_LANG", raising=False)
    monkeypatch.setattr(i18n, "system_language", lambda: "en")
    i18n.SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    i18n.SETTINGS_PATH.write_text("not json", encoding="utf-8")
    assert i18n.saved_language() is None
    assert i18n.detect_language([]) == "en"
    i18n.SETTINGS_PATH.write_text('{"language": "klingon"}', encoding="utf-8")
    assert i18n.saved_language() is None
    i18n.SETTINGS_PATH.write_text('{"language": "zh_CN", "other": 1}', encoding="utf-8")
    assert i18n.saved_language() == "zh_CN"
    assert i18n.save_language("en") == "en"
    assert i18n.saved_language() == "en"


def test_every_available_language_has_a_display_name():
    for code in i18n.available_languages():
        assert i18n.LANGUAGE_NAMES.get(code)


def test_unknown_language_falls_back_to_system(monkeypatch):
    monkeypatch.setenv("COOL68_LANG", "klingon")
    monkeypatch.setattr(i18n, "system_language", lambda: "en")
    assert i18n.detect_language([]) == "en"
    assert i18n.set_language("klingon") == "en"


@pytest.mark.parametrize("langid,expected", [(0x0804, "zh_CN"), (0x0404, "en"), (0x0409, "en")])
def test_windows_ui_language_detection(monkeypatch, langid, expected):
    class FakeKernel32:
        def GetUserDefaultUILanguage(self):
            return langid

    class FakeWindll:
        kernel32 = FakeKernel32()

    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(ctypes, "windll", FakeWindll(), raising=False)
    assert i18n.system_language() == expected


def test_missing_translation_falls_back_to_english():
    i18n.set_language("zh_CN")
    assert i18n.tr("a string that is not in the catalogue") == "a string that is not in the catalogue"
    assert i18n.tr("") == ""


def test_catalogue_entries_are_non_empty_strings():
    for source, target in TRANSLATIONS.items():
        assert isinstance(source, str) and source
        assert isinstance(target, str) and target, source


def test_chinese_translations():
    i18n.set_language("zh_CN")
    assert i18n.tr("Dashboard") == "仪表盘"
    assert i18n.tr("Win lock") == "Win 锁定"
    assert keys.describe(0x00010600) == "复制"
    assert keys.describe(0x020000E9) == "音量 +"
    assert keys.describe(0x07000004) == "无功能"
    assert keys.describe(0x03040100) == "宏 1"


def test_hardware_tables_are_fully_translated():
    i18n.set_language("zh_CN")
    for text in cool68.LIGHT_MODES.values():
        assert i18n.tr(text) != text, text
    for text in cool68.SLEEP_LEVELS:
        assert i18n.tr(text) != text, text
    for text in cool68.SOCD_MODES.values():
        assert i18n.tr(text) != text, text
    for title, note, _ in effects.GROUPS:
        assert i18n.tr(title) != title, title
        if note:
            assert i18n.tr(note) != note, note
    for category in keys.catalogue():
        assert i18n.tr(category) != category, category


def test_widgets_follow_the_active_language(qapp):
    i18n.set_language("zh_CN")
    from app.widgets import Card, Segmented, button, label

    card = Card("Device", "Quick settings")
    assert [x.text() for x in card.findChildren(QLabel)] == ["设备", "快捷设置"]
    assert button("Apply").text() == "应用"
    assert label("Select a key first").text() == "请先选择一个按键"
    seg = Segmented([("Back", 1), ("Forward", 2)])
    assert seg.buttons[1].text() == "后退"
    assert seg.buttons[2].text() == "前进"


def test_settings_language_picker_asks_the_window_to_switch(qapp):
    from app.pages_b import SettingsPage

    class FakeCtx:
        def __init__(self):
            self.codes = []

        def set_language(self, code):
            self.codes.append(code)

    ctx = FakeCtx()
    page = SettingsPage(ctx)
    assert page.language.buttons["en"].isChecked()
    assert page.language.buttons["zh_CN"].text() == "简体中文"
    page.language.changed.emit("zh_CN")
    assert ctx.codes == ["zh_CN"]
    page.set_language("en")             # already English: no needless rebuild
    assert ctx.codes == ["zh_CN"]


def test_main_window_switches_language_in_place_and_remembers_it(qapp):
    from app.main import MainWindow

    w = MainWindow(auto_connect=False)
    try:
        w.go(2)
        assert w.navs[0].text_ == "Dashboard"
        w.set_language("zh-CN")
        assert i18n.get_language() == "zh_CN"
        assert i18n.saved_language() == "zh_CN"
        # the same page stays open, now in Chinese
        assert w.page_index == w.stack.currentIndex() == 2
        assert w.navs[0].text_ == "仪表盘"
        assert w.navs[2].text_ == "灯效"
        assert w.navs[2].isChecked()
        assert w.pages[6].language.buttons["zh_CN"].isChecked()
        w.set_language("en")
        assert w.navs[0].text_ == "Dashboard"
        assert w.pages[6].language.buttons["en"].isChecked()
        assert i18n.saved_language() == "en"
    finally:
        w.close()
