"""Normalisation du texte arabe avant comparaison.

La transcription automatique ne restitue ni la vocalisation ni les variantes
orthographiques du rasm coranique. On ramene donc les deux cotes (reference et
transcription) a une forme commune : lettres nues, hamzas et alifs unifies.
"""

from __future__ import annotations

import re
import unicodedata

# Harakat, tanwin, shadda, sukun, signes coraniques (U+0610-U+061A, U+064B-U+065F,
# U+0670 alif suscrit, U+06D6-U+06ED marques de waqf et de tajwid).
_DIACRITICS = re.compile(
    "[ؐ-ًؚ-ٰٟۖ-ۜ۟-۪ۨ-ۭ]"
)
_TATWEEL = "ـ"

# Caracteres non arabes et non alphanumeriques : ponctuation, symboles de fin
# d'ayah, chiffres indo-arabes de numerotation.
_NON_LETTER = re.compile("[^ء-يٱ-ۓa-zA-Z0-9 ]")

_LETTER_MAP = {
    "آ": "ا",  # آ -> ا
    "أ": "ا",  # أ -> ا
    "إ": "ا",  # إ -> ا
    "ٱ": "ا",  # ٱ -> ا
    "ى": "ي",  # ى -> ي
    "ة": "ه",  # ة -> ه
    "ؤ": "ء",  # ؤ -> ء
    "ئ": "ء",  # ئ -> ء
}


def normalize(text: str) -> str:
    """Retourne `text` sous forme normalisee, espaces compresses."""
    text = unicodedata.normalize("NFC", text)
    text = _DIACRITICS.sub("", text)
    text = text.replace(_TATWEEL, "")
    text = _NON_LETTER.sub(" ", text)
    text = text.translate(str.maketrans(_LETTER_MAP))
    return " ".join(text.split())


def tokenize(text: str) -> list[str]:
    """Decoupe `text` en mots normalises."""
    normalized = normalize(text)
    return normalized.split() if normalized else []
