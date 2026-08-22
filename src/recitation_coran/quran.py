"""Acces au texte de reference.

Le corpus complet (114 sourates, 6236 ayat, texte uthmani) est integre au
paquet : l'outil fonctionne sans installation ni configuration supplementaire.
Voir `tools/construire_corpus.py` pour sa provenance et sa regeneration. Pour
utiliser une autre edition, pointer `RECITATION_QURAN_DATA` vers un JSON de
meme forme :

    {"surahs": [{"number": 1, "name": "...", "transliteration": "...",
                 "ayat": ["...", "..."]}]}
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_BUNDLED_DATA = Path(__file__).parent / "data" / "quran.json"
_DATA_ENV_VAR = "RECITATION_QURAN_DATA"


class QuranDataError(LookupError):
    """Sourate ou ayah absente du corpus charge."""


@dataclass(frozen=True)
class Ayah:
    surah: int
    number: int
    text: str


@dataclass(frozen=True)
class Surah:
    number: int
    name: str
    transliteration: str
    ayat: tuple[Ayah, ...]

    @property
    def text(self) -> str:
        return " ".join(ayah.text for ayah in self.ayat)


@dataclass(frozen=True)
class Quran:
    surahs: dict[int, Surah]

    def surah(self, number: int) -> Surah:
        try:
            return self.surahs[number]
        except KeyError:
            raise QuranDataError(self._message_sourate_absente(number)) from None

    def _message_sourate_absente(self, number: int) -> str:
        """Message d'erreur adapte : corpus complet ou corpus partiel."""
        if set(self.surahs) == set(range(1, 115)):
            return f"Sourate {number} inexistante : le Coran compte 114 sourates."
        connus = sorted(self.surahs)
        apercu = ", ".join(str(n) for n in connus[:12])
        if len(connus) > 12:
            apercu += f", ... ({len(connus)} sourates)"
        return (
            f"Sourate {number} absente du corpus charge (disponibles : {apercu}). "
            f"Definir {_DATA_ENV_VAR} pour utiliser un autre corpus."
        )

    def ayah(self, surah: int, number: int) -> Ayah:
        ayat = self.surah(surah).ayat
        if not 1 <= number <= len(ayat):
            raise QuranDataError(
                f"Ayah {number} hors limites : la sourate {surah} en compte {len(ayat)}."
            )
        return ayat[number - 1]

    def passage(self, surah: int, start: int | None = None, end: int | None = None) -> tuple[Ayah, ...]:
        """Retourne les ayat de `start` a `end` inclus (toute la sourate par defaut)."""
        ayat = self.surah(surah).ayat
        first = 1 if start is None else start
        last = len(ayat) if end is None else end
        if first > last:
            raise QuranDataError(f"Intervalle vide : {first}-{last}.")
        self.ayah(surah, first)
        self.ayah(surah, last)
        return ayat[first - 1 : last]


def load_quran(path: str | os.PathLike[str] | None = None) -> Quran:
    """Charge le corpus depuis `path`, sinon `RECITATION_QURAN_DATA`, sinon celui du paquet."""
    source = Path(path) if path is not None else Path(os.environ.get(_DATA_ENV_VAR, _BUNDLED_DATA))
    raw = json.loads(source.read_text(encoding="utf-8"))
    surahs: dict[int, Surah] = {}
    for entry in raw["surahs"]:
        number = int(entry["number"])
        ayat = tuple(
            Ayah(surah=number, number=index, text=text)
            for index, text in enumerate(entry["ayat"], start=1)
        )
        surahs[number] = Surah(
            number=number,
            name=entry.get("name", ""),
            transliteration=entry.get("transliteration", ""),
            ayat=ayat,
        )
    return Quran(surahs=surahs)


@lru_cache(maxsize=1)
def default_quran() -> Quran:
    """Corpus par defaut, mis en cache pour la duree du processus."""
    return load_quran()
