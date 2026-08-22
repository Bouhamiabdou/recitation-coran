import json

import pytest

from recitation_coran.normalize import normalize
from recitation_coran.quran import QuranDataError, default_quran, load_quran


def test_le_corpus_integre_contient_al_fatiha():
    quran = default_quran()
    fatiha = quran.surah(1)
    assert len(fatiha.ayat) == 7
    # Le texte est vocalise (rasm uthmani) : on compare sur la forme normalisee.
    assert normalize(fatiha.ayat[0].text) == "بسم الله الرحمن الرحيم"
    assert fatiha.ayat[0].surah == 1


def test_passage_borne_les_ayat_demandees():
    passage = default_quran().passage(1, 2, 4)
    assert [a.number for a in passage] == [2, 3, 4]


def test_passage_complet_par_defaut():
    assert len(default_quran().passage(114)) == 6


def test_sourate_inexistante_leve_une_erreur_explicite():
    with pytest.raises(QuranDataError, match="114 sourates"):
        default_quran().surah(115)


def test_corpus_partiel_renvoie_a_la_variable_denvironnement(tmp_path):
    path = tmp_path / "partiel.json"
    path.write_text(
        json.dumps({"surahs": [{"number": 1, "name": "x", "ayat": ["ألف"]}]}),
        encoding="utf-8",
    )
    with pytest.raises(QuranDataError, match="Definir RECITATION_QURAN_DATA"):
        load_quran(path).surah(2)


def test_ayah_hors_limites_leve_une_erreur():
    with pytest.raises(QuranDataError, match="hors limites"):
        default_quran().ayah(112, 9)


def test_corpus_personnalise(tmp_path):
    path = tmp_path / "corpus.json"
    path.write_text(
        json.dumps({"surahs": [{"number": 42, "name": "test", "ayat": ["ألف باء"]}]}),
        encoding="utf-8",
    )
    quran = load_quran(path)
    assert quran.ayah(42, 1).text == "ألف باء"
