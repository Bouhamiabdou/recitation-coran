import json

from recitation_coran.cli import main

IKHLAS = "قل هو الله أحد الله الصمد لم يلد ولم يولد ولم يكن له كفوا أحد"


def test_surahs_liste_lechantillon(capsys):
    assert main(["surahs"]) == 0
    out = capsys.readouterr().out
    assert "Al-Fatiha" in out
    assert "114" in out


def test_text_affiche_le_passage(capsys):
    assert main(["text", "112", "--start", "2", "--end", "3"]) == 0
    lines = [l for l in capsys.readouterr().out.splitlines() if l.strip()]
    assert len(lines) == 2


def test_check_sur_une_recitation_parfaite(capsys):
    assert main(["check", "--surah", "112", "--text", IKHLAS]) == 0
    out = capsys.readouterr().out
    assert "Score global : 100%" in out


def test_check_signale_les_erreurs(capsys):
    assert main(["check", "--surah", "112", "--text", "قل هو الله أحد"]) == 0
    out = capsys.readouterr().out
    assert "manque" in out
    assert "Score global : 100%" not in out


def test_check_json_est_exploitable(capsys):
    assert main(["check", "--surah", "112", "--text", IKHLAS, "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["surah"] == 112
    assert len(payload["ayat"]) == 4
    assert payload["ayat"][0]["accuracy"] == 1.0


def test_sourate_inconnue_retourne_un_code_derreur(capsys):
    assert main(["check", "--surah", "2", "--text", "..."]) == 1
    assert "Erreur" in capsys.readouterr().err
