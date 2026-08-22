from recitation_coran.normalize import normalize, tokenize


def test_les_diacritiques_sont_ignorees():
    assert normalize("قُلْ هُوَ ٱللَّهُ أَحَدٌ") == normalize("قل هو الله أحد")


def test_les_variantes_de_hamza_et_alif_convergent():
    assert normalize("أحمد") == normalize("احمد") == normalize("إحمد")


def test_ta_marbuta_et_alif_maqsura_sont_unifiees():
    assert normalize("صلاة") == normalize("صلاه")
    assert normalize("موسى") == normalize("موسي")


def test_ponctuation_et_marques_de_fin_dayah_sont_retirees():
    assert normalize("قل هو الله أحد ۝١") == "قل هو الله احد"


def test_tokenize_compresse_les_espaces():
    assert tokenize("  قل   هو  ") == ["قل", "هو"]
    assert tokenize("   ") == []
