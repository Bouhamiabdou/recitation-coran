"""Alignement de la recitation transcrite avec le texte de reference.

L'alignement se fait sur les mots normalises (cf. `normalize`) via
`difflib.SequenceMatcher`, ce qui donne un diff mot a mot exploitable pour dire
a l'utilisateur ou il a saute, ajoute ou change un mot.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from difflib import SequenceMatcher
from enum import Enum

from .normalize import tokenize
from .quran import Ayah


def arrondi(valeur: float, decimales: int = 4) -> float:
    """Arrondit au superieur a la moitie, comme `toFixed` en JavaScript.

    `round()` en Python arrondit au pair le plus proche : `round(0.03125, 4)`
    donne 0.0312 la ou JavaScript donne 0.0313. Sur des passages assez longs ces
    egalites exactes finissent par se produire (1/32 des mots corrects, par
    exemple) et font diverger les deux moteurs. Les scores doivent etre
    identiques des deux cotes : cf. tests/test_parite_moteur_js.py.
    """
    quantum = Decimal(1).scaleb(-decimales)
    return float(Decimal(valeur).quantize(quantum, rounding=ROUND_HALF_UP))


class WordStatus(str, Enum):
    CORRECT = "correct"
    MISSING = "manquant"      # present dans la reference, absent de la recitation
    EXTRA = "ajoute"          # recite mais absent de la reference
    SUBSTITUTED = "remplace"  # mot different a la place attendue


@dataclass(frozen=True)
class WordResult:
    status: WordStatus
    expected: str | None
    recited: str | None
    position: int | None
    """Index du mot dans la reference, ou None pour un mot ajoute."""


@dataclass
class ComparisonResult:
    reference: str
    transcription: str
    words: list[WordResult] = field(default_factory=list)

    @property
    def correct(self) -> int:
        return sum(1 for w in self.words if w.status is WordStatus.CORRECT)

    @property
    def missing(self) -> int:
        return sum(1 for w in self.words if w.status is WordStatus.MISSING)

    @property
    def extra(self) -> int:
        return sum(1 for w in self.words if w.status is WordStatus.EXTRA)

    @property
    def substituted(self) -> int:
        return sum(1 for w in self.words if w.status is WordStatus.SUBSTITUTED)

    @property
    def reference_length(self) -> int:
        return sum(1 for w in self.words if w.expected is not None)

    @property
    def accuracy(self) -> float:
        """Part des mots de reference correctement recites, entre 0 et 1."""
        total = self.reference_length
        return self.correct / total if total else 0.0

    @property
    def errors(self) -> list[WordResult]:
        return [w for w in self.words if w.status is not WordStatus.CORRECT]

    def to_dict(self) -> dict:
        return {
            "reference": self.reference,
            "transcription": self.transcription,
            "accuracy": arrondi(self.accuracy),
            "counts": {
                "reference_words": self.reference_length,
                "correct": self.correct,
                "missing": self.missing,
                "extra": self.extra,
                "substituted": self.substituted,
            },
            "words": [
                {
                    "status": w.status.value,
                    "expected": w.expected,
                    "recited": w.recited,
                    "position": w.position,
                }
                for w in self.words
            ],
        }


def compare(reference: str, transcription: str) -> ComparisonResult:
    """Aligne `transcription` sur `reference` et retourne le detail mot a mot."""
    expected = tokenize(reference)
    recited = tokenize(transcription)
    result = ComparisonResult(reference=reference, transcription=transcription)

    matcher = SequenceMatcher(a=expected, b=recited, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                index = i1 + offset
                result.words.append(
                    WordResult(WordStatus.CORRECT, expected[index], recited[j1 + offset], index)
                )
        elif tag == "replace":
            # Les paires alignees sont des substitutions ; le reliquat de l'un ou
            # l'autre cote est un manque ou un ajout.
            paired = min(i2 - i1, j2 - j1)
            for offset in range(paired):
                index = i1 + offset
                result.words.append(
                    WordResult(WordStatus.SUBSTITUTED, expected[index], recited[j1 + offset], index)
                )
            for index in range(i1 + paired, i2):
                result.words.append(WordResult(WordStatus.MISSING, expected[index], None, index))
            for index in range(j1 + paired, j2):
                result.words.append(WordResult(WordStatus.EXTRA, None, recited[index], None))
        elif tag == "delete":
            for index in range(i1, i2):
                result.words.append(WordResult(WordStatus.MISSING, expected[index], None, index))
        elif tag == "insert":
            for index in range(j1, j2):
                result.words.append(WordResult(WordStatus.EXTRA, None, recited[index], None))

    return result


@dataclass
class AyahResult:
    ayah: Ayah
    comparison: ComparisonResult

    def to_dict(self) -> dict:
        return {
            "surah": self.ayah.surah,
            "ayah": self.ayah.number,
            **self.comparison.to_dict(),
        }


def compare_passage(ayat: tuple[Ayah, ...] | list[Ayah], transcription: str) -> list[AyahResult]:
    """Compare une recitation continue a une suite d'ayat.

    La transcription est decoupee proportionnellement au nombre de mots attendus
    par ayah, puis les frontieres sont ajustees par alignement global : chaque
    mot recite est attribue a l'ayah du mot de reference auquel il s'aligne.
    """
    ayat = list(ayat)
    if not ayat:
        return []

    reference_words: list[str] = []
    owner: list[int] = []  # index de l'ayah pour chaque mot de reference
    for position, ayah in enumerate(ayat):
        words = tokenize(ayah.text)
        reference_words.extend(words)
        owner.extend([position] * len(words))

    recited = tokenize(transcription)
    buckets: list[list[str]] = [[] for _ in ayat]
    matcher = SequenceMatcher(a=reference_words, b=recited, autojunk=False)
    last_owner = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "insert":
            # Mots ajoutes : rattaches a l'ayah courante.
            for index in range(j1, j2):
                buckets[last_owner].append(recited[index])
            continue
        if tag == "delete":
            last_owner = owner[i2 - 1]
            continue
        for offset in range(j2 - j1):
            index = min(i1 + offset, i2 - 1)
            last_owner = owner[index]
            buckets[last_owner].append(recited[j1 + offset])

    return [
        AyahResult(ayah=ayah, comparison=compare(ayah.text, " ".join(bucket)))
        for ayah, bucket in zip(ayat, buckets)
    ]
