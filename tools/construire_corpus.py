"""Construit le corpus coranique complet a partir du paquet npm `quran-json`.

Le texte uthmani provient de The Noble Qur'an Encyclopedia (quranenc.com), via
le paquet npm `quran-json`. Ce script ne fait que transposer ce texte dans le
schema attendu par `recitation_coran.quran` : il ne le reecrit jamais.

    npm install quran-json@3.1.2
    python tools/construire_corpus.py node_modules/quran-json/dist/quran.json

Le fichier produit est verifie par `tests/test_corpus_complet.py`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

VERSION_SOURCE = "quran-json@3.1.2"
SOURCE = (
    "Texte uthmani de The Noble Qur'an Encyclopedia (quranenc.com), "
    f"distribue par le paquet npm {VERSION_SOURCE}. "
    "Genere par tools/construire_corpus.py -- ne pas editer a la main."
)
SORTIE = Path(__file__).resolve().parent.parent / "src" / "recitation_coran" / "data" / "quran.json"

# Nombre d'ayat par sourate dans la numerotation Hafs (total 6236). Sert de
# controle : le corpus produit doit s'y conformer exactement.
AYAT_PAR_SOURATE = [
    7, 286, 200, 176, 120, 165, 206, 75, 129, 109, 123, 111, 43, 52, 99, 128,
    111, 110, 98, 135, 112, 78, 118, 64, 77, 227, 93, 88, 69, 60, 34, 30, 73,
    54, 45, 83, 182, 88, 75, 85, 54, 53, 89, 59, 37, 35, 38, 29, 18, 45, 60,
    49, 62, 55, 78, 96, 29, 22, 24, 13, 14, 11, 11, 18, 12, 12, 30, 52, 52,
    44, 28, 28, 20, 56, 40, 31, 50, 40, 46, 42, 29, 19, 36, 25, 22, 17, 19,
    26, 30, 20, 15, 21, 11, 8, 8, 19, 5, 8, 8, 11, 11, 8, 3, 9, 5, 4, 7, 3,
    6, 3, 5, 4, 5, 6,
]


def construire(chemin_source: Path) -> dict:
    brut = json.loads(chemin_source.read_text(encoding="utf-8"))
    if len(brut) != 114:
        raise SystemExit(f"source invalide : {len(brut)} sourates au lieu de 114")

    surahs = []
    for entree in sorted(brut, key=lambda s: s["id"]):
        numero = int(entree["id"])
        ayat = [v["text"] for v in sorted(entree["verses"], key=lambda v: v["id"])]
        attendu = AYAT_PAR_SOURATE[numero - 1]
        if len(ayat) != attendu:
            raise SystemExit(
                f"sourate {numero} : {len(ayat)} ayat au lieu de {attendu} (numerotation Hafs)"
            )
        if any(not t.strip() for t in ayat):
            raise SystemExit(f"sourate {numero} : ayah vide")
        surahs.append(
            {
                "number": numero,
                "name": entree["name"],
                "transliteration": entree["transliteration"],
                "ayat": ayat,
            }
        )

    total = sum(len(s["ayat"]) for s in surahs)
    if total != 6236:
        raise SystemExit(f"total de {total} ayat au lieu de 6236")
    return {"source": SOURCE, "surahs": surahs}


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} <chemin/vers/quran.json>")
    corpus = construire(Path(sys.argv[1]))
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps(corpus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    octets = SORTIE.stat().st_size
    print(f"{SORTIE.relative_to(Path.cwd())} : 114 sourates, 6236 ayat, {octets/1024:.0f} Kio")


if __name__ == "__main__":
    main()
