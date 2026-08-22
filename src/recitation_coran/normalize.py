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
_TATWEEL = "\u0640"
# Espace fine : certaines editions du rasm uthmani s'en servent pour caler une
# hamza suscrite au milieu d'un mot ; ce n'est jamais un separateur de mots.
_THIN_SPACE = "\u2009"
_JOINERS = str.maketrans("", "", _TATWEEL + _THIN_SPACE)

# Hamza combinante : U+0654 suscrite, U+0655 souscrite. Dans le rasm uthmani
# elle porte le phoneme hamza et non une vocalisation -- la retirer avec les
# harakat ferait disparaitre une consonne. Posee sur un support yaa ou waw, ce
# support n'est qu'un siege (les formes precomposees ئ et ؤ) et disparait avec
# elle ; ailleurs (tatweel, consonne) seule la marque devient une hamza.
_HAMZA_ON_SEAT = re.compile(
    "[\u064A\u0648][\u064B-\u0653\u0670\u06D6-\u06ED]*[\u0654\u0655]"
)
_HAMZA_MARK = re.compile("[\u0654\u0655]")

# Caracteres non arabes et non alphanumeriques : ponctuation, symboles de fin
# d'ayah, chiffres indo-arabes de numerotation.
_NON_LETTER = re.compile("[^ء-يٱ-ۓa-zA-Z0-9 ]")

# Le rasm uthmani ecrit la sequence hamza + alif long en toutes lettres
# (ءامنوا, القرءان, ءايت) la ou l'orthographe moderne -- celle que produit tout
# service de transcription -- utilise l'alif madda (آمنوا, القرآن, آيات). Comme
# `آ` est deja ramene a `ا` ci-dessous, on ramene `ءا` au meme resultat : sans
# cela, 1241 versets signaleraient une erreur sur une recitation correcte.
_HAMZA_ALIF = re.compile("\u0621\u0627")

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
    text = text.translate(_JOINERS)
    text = _HAMZA_ON_SEAT.sub("\u0621", text)
    text = _HAMZA_MARK.sub("\u0621", text)
    text = _DIACRITICS.sub("", text)
    text = _NON_LETTER.sub(" ", text)
    text = text.translate(str.maketrans(_LETTER_MAP))
    text = _HAMZA_ALIF.sub("\u0627", text)
    return " ".join(text.split())


def tokenize(text: str) -> list[str]:
    """Decoupe `text` en mots normalises."""
    normalized = normalize(text)
    return normalized.split() if normalized else []
