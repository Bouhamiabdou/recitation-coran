from recitation_coran.compare import WordStatus, arrondi, compare, compare_passage
from recitation_coran.quran import default_quran

IKHLAS = "قل هو الله أحد الله الصمد لم يلد ولم يولد ولم يكن له كفوا أحد"


def test_recitation_exacte_donne_cent_pour_cent():
    result = compare(IKHLAS, IKHLAS)
    assert result.accuracy == 1.0
    assert result.errors == []


def test_la_vocalisation_ne_compte_pas_comme_une_erreur():
    result = compare(IKHLAS, "قُلْ هُوَ ٱللَّهُ أَحَدٌ ٱللَّهُ ٱلصَّمَدُ لَمْ يَلِدْ وَلَمْ يُولَدْ وَلَمْ يَكُن لَّهُۥ كُفُوًا أَحَدٌۢ")
    assert result.accuracy == 1.0


def test_mot_omis_est_signale_comme_manquant():
    result = compare("قل هو الله أحد", "قل الله أحد")
    missing = [w for w in result.words if w.status is WordStatus.MISSING]
    assert [w.expected for w in missing] == ["هو"]
    assert result.accuracy == 0.75


def test_mot_ajoute_est_signale_sans_penaliser_la_reference():
    result = compare("قل هو الله أحد", "قل هو هو الله أحد")
    extra = [w for w in result.words if w.status is WordStatus.EXTRA]
    assert [w.recited for w in extra] == ["هو"]
    assert result.accuracy == 1.0
    assert result.reference_length == 4


def test_mot_remplace_est_signale_avec_lattendu_et_le_recite():
    result = compare("قل هو الله أحد", "قل هو الله واحد")
    substituted = [w for w in result.words if w.status is WordStatus.SUBSTITUTED]
    assert len(substituted) == 1
    assert substituted[0].expected == "احد"
    assert substituted[0].recited == "واحد"
    assert substituted[0].position == 3


def test_recitation_vide_donne_zero():
    result = compare("قل هو الله أحد", "")
    assert result.accuracy == 0.0
    assert result.missing == 4


def test_to_dict_expose_les_compteurs():
    payload = compare("قل هو الله أحد", "قل الله أحد").to_dict()
    assert payload["counts"] == {
        "reference_words": 4,
        "correct": 3,
        "missing": 1,
        "extra": 0,
        "substituted": 0,
    }
    assert payload["accuracy"] == 0.75


def test_compare_passage_repartit_les_mots_par_ayah():
    passage = default_quran().passage(112)
    results = compare_passage(passage, IKHLAS)
    assert len(results) == 4
    assert all(r.comparison.accuracy == 1.0 for r in results)


def test_compare_passage_localise_lerreur_sur_la_bonne_ayah():
    passage = default_quran().passage(112)
    # "الصمد" omis dans la deuxieme ayah.
    results = compare_passage(passage, "قل هو الله أحد الله لم يلد ولم يولد ولم يكن له كفوا أحد")
    assert results[1].comparison.missing == 1
    assert results[0].comparison.accuracy == 1.0
    assert results[2].comparison.accuracy == 1.0
    assert results[3].comparison.accuracy == 1.0


def test_compare_passage_sur_liste_vide():
    assert compare_passage([], "quoi que ce soit") == []


# --- arrondi ----------------------------------------------------------------
# Les scores publies doivent etre identiques cote Python et cote JavaScript
# (deploiement Netlify). `round()` arrondit au pair le plus proche, `toFixed`
# arrondit au superieur : sur une egalite exacte les deux moteurs divergeaient.

def test_arrondi_va_vers_le_haut_sur_une_egalite_exacte():
    assert arrondi(0.03125) == 0.0313      # round(0.03125, 4) donnerait 0.0312
    assert arrondi(0.5, 0) == 1.0          # round(0.5) donnerait 0
    assert arrondi(1.5, 0) == 2.0


def test_le_score_publie_utilise_larrondi_superieur():
    # 32 mots de reference dont un seul correct : accuracy = 1/32 = 0,03125 pile.
    reference = " ".join(["قل"] + ["الله"] * 31)
    result = compare(reference, "قل")
    assert result.reference_length == 32
    assert result.correct == 1
    assert result.to_dict()["accuracy"] == 0.0313
