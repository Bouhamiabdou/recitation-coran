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


def _corpus_de_cas() -> list[dict]:
    """Recitations mutees couvrant omission, ajout, substitution et permutation."""
    quran = default_quran()
    alea = random.Random(20260822)
    intrus = ["بسم", "الله", "امين", "سبحان"]
    cas: list[dict] = []

    for numero in sorted(quran.surahs):
        mots = quran.surah(numero).text.split()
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
            {"surah": numero, "cle": f"{numero}/{nom}", "transcription": texte}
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
            "ayat": [r.to_dict() for r in compare_passage(quran.passage(c["surah"]), c["transcription"])],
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
