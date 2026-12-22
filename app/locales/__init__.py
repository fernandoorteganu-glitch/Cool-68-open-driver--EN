"""Translation catalogues: one module per language with a TRANSLATIONS dict {English: translated}.

To add a language, create app/locales/<code>.py with that dict and register it here.
"""
from . import zh_cn

CATALOGUES = {"zh_CN": zh_cn.TRANSLATIONS}
