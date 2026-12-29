"""Hindi-aware text normalization for search.

Users type the same word with or without a nukta (फ़/फ, ज़/ज, क़/क), and with or without
a space (इंदिरा नगर / इंदिरानगर is not merged: those are two different places here).
"""
import unicodedata

NUKTA = "\u093c"


def norm(s: str | None) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFD", s).replace(NUKTA, "")
    return unicodedata.normalize("NFC", s).casefold().strip()
