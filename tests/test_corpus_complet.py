"""Controles structurels sur le corpus coranique integre au paquet.

Le texte lui-meme n'est pas verifie ici -- il provient d'une source externe et
n'a pas a etre reecrit. Ce que ce test garantit, c'est que le fichier livre a
bien la forme attendue : 114 sourates, la numerotation Hafs, aucune ayah vide,
et surtout aucune basmala collee en tete d'ayah (certaines editions du texte la
prefixent a l'ayah 1, ce qui fausserait le score de chaque debut de sourate).
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from recitation_coran.normalize import normalize
from recitation_coran.quran import default_quran

RACINE = Path(__file__).resolve().parent.parent


def _ayat_par_sourate() -> list[int]:
    """Table Hafs, lue depuis le script de construction pour n'exister qu'une fois."""
    chemin = RACINE / "tools" / "construire_corpus.py"
    spec = importlib.util.spec_from_file_location("construire_corpus", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.AYAT_PAR_SOURATE


BASMALA = "بسم الله الرحمن الرحيم"


def test_le_corpus_couvre_les_114_sourates():
    assert sorted(default_quran().surahs) == list(range(1, 115))


def test_le_corpus_suit_la_numerotation_hafs():
    quran = default_quran()
    attendu = _ayat_par_sourate()
    obtenu = [len(quran.surah(n).ayat) for n in range(1, 115)]
    assert obtenu == attendu
    assert sum(obtenu) == 6236


def test_aucune_ayah_vide_ni_muette():
    quran = default_quran()
    for numero in range(1, 115):
        for ayah in quran.surah(numero).ayat:
            assert ayah.text.strip(), f"ayah vide en {numero}:{ayah.number}"
            assert normalize(ayah.text), f"ayah sans lettre en {numero}:{ayah.number}"


def test_chaque_sourate_est_nommee():
    quran = default_quran()
    for numero in range(1, 115):
        sourate = quran.surah(numero)
        assert sourate.name.strip(), f"sourate {numero} sans nom arabe"
        assert sourate.transliteration.strip(), f"sourate {numero} sans translitteration"


def test_la_basmala_nest_pas_collee_en_tete_dayah():
    """Al-Fatiha la compte comme ayah 1 ; ailleurs elle ne fait pas partie du texte."""
    quran = default_quran()
    assert normalize(quran.ayah(1, 1).text) == BASMALA
    for numero in range(2, 115):
        premiere = normalize(quran.ayah(numero, 1).text)
        assert not premiere.startswith(BASMALA), (
            f"basmala prefixee a l'ayah 1 de la sourate {numero} : "
            "le corpus utilise une edition inadaptee au scoring"
        )


@pytest.mark.parametrize("numero", [1, 2, 9, 114])
def test_le_passage_complet_couvre_toute_la_sourate(numero):
    quran = default_quran()
    assert len(quran.passage(numero)) == len(quran.surah(numero).ayat)
