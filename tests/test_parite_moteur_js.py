"""Verifie que le moteur JavaScript (deploiement Netlify) donne exactement les
memes resultats que le moteur Python (CLI, bibliotheque, API FastAPI).

Les deux implementations sont necessairement distinctes : Netlify n'execute que
du Node.js. Ce test est le garde-fou contre leur divergence.
"""

from __future__ import annotations

import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from recitation_coran.compare import compare_passage
from recitation_coran.quran import default_quran

RACINE = Path(__file__).resolve().parent.parent
SCRIPT_JS = RACINE / "tests" / "js" / "rapport_parite.mjs"

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="Node.js absent : parite non verifiable"
)


# Le corpus complet compte 114 sourates ; comparer chacune en entier ferait
# durer ce test plusieurs minutes par version de Python (le diff est quadratique
# et Al-Baqara depasse 6000 mots). On borne donc a un echantillon deterministe,
# en gardant les sourates structurellement interessantes : la plus longue (2),
# la seule sans basmala (9), celles qui ont revele la divergence d'arrondi
# (12, 34) et les plus courtes (108, 112, 114).
SOURATES_IMPOSEES = (1, 2, 9, 12, 34, 108, 112, 114)
SOURATES_TIREES = 16
AYAT_MAX = 30


def _selection_de_sourates(alea: random.Random, disponibles: list[int]) -> list[int]:
    reste = [n for n in disponibles if n not in SOURATES_IMPOSEES]
    tirees = alea.sample(reste, min(SOURATES_TIREES, len(reste)))
    return sorted({*SOURATES_IMPOSEES, *tirees} & set(disponibles))


def _corpus_de_cas() -> list[dict]:
    """Recitations mutees couvrant omission, ajout, substitution et permutation."""
    quran = default_quran()
    alea = random.Random(20260822)
    intrus = ["بسم", "الله", "امين", "سبحان"]
    cas: list[dict] = []

    for numero in _selection_de_sourates(alea, sorted(quran.surahs)):
        fin = min(len(quran.surah(numero).ayat), AYAT_MAX)
        mots = " ".join(a.text for a in quran.passage(numero, 1, fin)).split()
        variantes = {
            "exacte": " ".join(mots),
            "vide": "",
            "un_mot": mots[0],
            "sans_dernier": " ".join(mots[:-1]),
            "sans_premier": " ".join(mots[1:]),
            "prefixe": "بسم الله " + " ".join(mots),
            "suffixe": " ".join(mots) + " امين",
            "inverse": " ".join(reversed(mots)),
        }
        for indice in range(40):
            copie = mots[:]
            for _ in range(alea.randint(1, 4)):
                if not copie:
                    break
                i = alea.randrange(len(copie))
                action = alea.choice(("supprime", "double", "remplace", "insere", "permute"))
                if action == "supprime":
                    copie.pop(i)
                elif action == "double":
                    copie.insert(i, copie[i])
                elif action == "remplace":
                    copie[i] = alea.choice(intrus)
                elif action == "insere":
                    copie.insert(i, alea.choice(intrus))
                elif action == "permute" and i + 1 < len(copie):
                    copie[i], copie[i + 1] = copie[i + 1], copie[i]
            variantes[f"mutation_{indice}"] = " ".join(copie)

        cas.extend(
            {"surah": numero, "fin": fin, "cle": f"{numero}/{nom}", "transcription": texte}
            for nom, texte in variantes.items()
        )
    return cas


def test_les_deux_moteurs_donnent_le_meme_resultat():
    cas = _corpus_de_cas()
    assert len(cas) > 300, "le corpus de comparaison doit rester substantiel"

    quran = default_quran()
    attendu = [
        {
            "cle": c["cle"],
            "ayat": [
                r.to_dict()
                for r in compare_passage(
                    quran.passage(c["surah"], 1, c["fin"]), c["transcription"]
                )
            ],
        }
        for c in cas
    ]

    processus = subprocess.run(
        ["node", str(SCRIPT_JS)],
        input=json.dumps(cas, ensure_ascii=False),
        capture_output=True,
        text=True,
        cwd=RACINE,
        check=False,
    )
    assert processus.returncode == 0, processus.stderr
    obtenu = json.loads(processus.stdout)

    divergences = [a["cle"] for a, b in zip(attendu, obtenu) if a != b]
    assert not divergences, (
        f"{len(divergences)} cas divergent entre les moteurs Python et JavaScript "
        f"(premiers : {divergences[:5]})"
    )
