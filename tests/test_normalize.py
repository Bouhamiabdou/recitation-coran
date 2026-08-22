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


# --- rasm uthmani : hamza combinante et espace fine -------------------------
# Le corpus uthmani ecrit souvent la hamza comme une marque combinante (U+0654
# suscrite, U+0655 souscrite) plutot qu'avec les lettres precomposees. La
# traiter comme une simple vocalisation ferait disparaitre une consonne, et une
# recitation correcte serait comptee fausse.

HAMZA_SOUSCRITE = "\u0655"
HAMZA_SUSCRITE = "\u0654"
ESPACE_FINE = "\u2009"


def test_hamza_combinante_sur_support_yaa_equivaut_a_la_forme_precomposee():
    decompose = "\u0627\u0645\u0631\u0650\u064A" + HAMZA_SOUSCRITE  # ...رِي + hamza
    precompose = "\u0627\u0645\u0631\u0650\u0626"                   # ...رِئ
    assert normalize(decompose) == normalize(precompose) == "\u0627\u0645\u0631\u0621"


def test_hamza_combinante_sur_support_waw_equivaut_a_la_forme_precomposee():
    decompose = "\u0644\u0624\u0644\u0648" + HAMZA_SOUSCRITE
    precompose = "\u0644\u0624\u0644\u0624"
    assert normalize(decompose) == normalize(precompose)


def test_hamza_combinante_hors_support_devient_une_hamza():
    # Portee par un tatweel (siege neutre), elle reste une consonne a part entiere.
    assert normalize("\u064A\u0633\u0640" + HAMZA_SUSCRITE + "\u0644") == "\u064A\u0633\u0621\u0644"


def test_lespace_fine_ne_coupe_pas_un_mot():
    # Certaines editions calent une hamza suscrite avec une espace fine ; ce
    # n'est pas un separateur de mots.
    assert tokenize("\u0641\u0627\u062F\u0631" + ESPACE_FINE + "\u062A\u0645") == [
        "\u0641\u0627\u062F\u0631\u062A\u0645"
    ]


def test_le_rasm_uthmani_et_lorthographe_moderne_convergent():
    # ءامنوا (rasm uthmani) et آمنوا (ce que produit une transcription) doivent
    # etre reconnus comme le meme mot ; sinon 1241 versets seraient fautifs.
    assert normalize("\u0621\u0627\u0645\u0646\u0648\u0627") == normalize(
        "\u0622\u0645\u0646\u0648\u0627"
    )
    assert normalize("\u0627\u0644\u0642\u0631\u0621\u0627\u0646") == normalize(
        "\u0627\u0644\u0642\u0631\u0622\u0646"
    )
