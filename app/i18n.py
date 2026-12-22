"""Tiny translation layer: English source strings are the keys.

A catalogue is a plain dict in app/locales/<code>.py mapping the English text used in the
code to its translation. `tr()` returns the English text unchanged when the active
language has no entry, so the app still works in English if a translation is incomplete.

The starting language is picked in this order:
  * `--lang CODE` / `--lang=CODE` on the command line (e.g. `python gui.py --lang zh_CN`), or
  * the COOL68_LANG environment variable ("en", "zh", "zh-CN", ...), or
  * the language saved from the Settings page (~/AppData/Roaming/COOL68/settings.json), or
  * the system display language (Simplified Chinese -> zh_CN, anything else -> en).
The Settings page switches language at runtime and saves the choice there.
"""
import json
import os
import sys
from pathlib import Path

from .locales import CATALOGUES

DEFAULT_LANGUAGE = "en"
LANGUAGE_NAMES = {"en": "English", "zh_CN": "简体中文"}   # shown in the picker, each in its own language
SETTINGS_PATH = Path(os.environ.get("APPDATA", Path.home())) / "COOL68" / "settings.json"


def available_languages():
    """Codes the app can show: "en" plus every catalogue in app/locales."""
    return [DEFAULT_LANGUAGE, *CATALOGUES]


def normalise(code):
    """Map a language code such as "zh-CN", "zh_CN" or "zh" to a shipped language, or None."""
    code = (code or "").strip().replace("-", "_").lower()
    if not code:
        return None
    base = code.split("_")[0]
    if base == "en":
        return "en"
    for known in CATALOGUES:
        if code == known.lower():
            return known
    for known in CATALOGUES:          # "zh" / "zh_hans" -> zh_CN
        if base == known.lower().split("_")[0]:
            return known
    return None


def system_language():
    """Simplified Chinese Windows -> zh_CN; everything else -> en."""
    if sys.platform == "win32":
        try:
            import ctypes
            langid = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0xFFFF
            # LANGID: low 10 bits = primary language (0x04 = Chinese), high 6 bits = sublanguage (2 = Simplified)
            if langid & 0x3FF == 0x04 and (langid >> 10) == 0x02:
                return "zh_CN"
            return DEFAULT_LANGUAGE
        except Exception:
            pass
    try:
        import locale
        name = (locale.getlocale()[0] or "").lower()
        return "zh_CN" if name.startswith("zh") or name.startswith("chinese") else DEFAULT_LANGUAGE
    except Exception:
        return DEFAULT_LANGUAGE


def language_from_argv(argv):
    """The code given with --lang CODE or --lang=CODE on the command line, or None."""
    for i, arg in enumerate(argv):
        if arg == "--lang" and i + 1 < len(argv):
            return argv[i + 1]
        if arg.startswith("--lang="):
            return arg.split("=", 1)[1]
    return None


def saved_language():
    """The language saved from the Settings page, or None if nothing valid is stored."""
    try:
        data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return normalise(data.get("language")) if isinstance(data, dict) else None


def save_language(code):
    """Remember the language chosen in the Settings page for the next launch."""
    code = normalise(code) or DEFAULT_LANGUAGE
    try:
        data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    data["language"] = code
    try:
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS_PATH.write_text(json.dumps(data, indent=1), encoding="utf-8")
    except OSError:
        pass
    return code


def detect_language(argv=()):
    """The language to start in: --lang, then COOL68_LANG, then the saved choice, then the system language."""
    return (normalise(language_from_argv(argv)) or normalise(os.environ.get("COOL68_LANG"))
            or saved_language() or system_language())


_language = None                      # None = not decided yet, so the first tr() detects it


def get_language():
    global _language
    if _language is None:
        _language = detect_language()
    return _language


def set_language(code):
    """Set the active language for this process. Unknown codes fall back to English."""
    global _language
    _language = normalise(code) or DEFAULT_LANGUAGE
    return _language


def tr(text):
    """Translate an English source string into the active language (English if it is missing)."""
    if not text:
        return text
    language = get_language()
    if language == DEFAULT_LANGUAGE:
        return text
    return CATALOGUES.get(language, {}).get(text, text)
