"""Enchainement transcription -> comparaison, partage par la CLI et l'API."""

from __future__ import annotations

from dataclasses import dataclass

from .compare import AyahResult, arrondi, compare_passage
from .quran import Quran, default_quran
from .transcription import Transcriber


@dataclass
class RecitationReport:
    surah: int
    surah_name: str
    transcription: str
    ayat: list[AyahResult]

    @property
    def accuracy(self) -> float:
        """Precision globale, ponderee par le nombre de mots de chaque ayah."""
        total = sum(a.comparison.reference_length for a in self.ayat)
        correct = sum(a.comparison.correct for a in self.ayat)
        return correct / total if total else 0.0

    def to_dict(self) -> dict:
        return {
            "surah": self.surah,
            "surah_name": self.surah_name,
            "transcription": self.transcription,
            "accuracy": arrondi(self.accuracy),
            "ayat": [a.to_dict() for a in self.ayat],
        }


def check_recitation(
    audio: bytes,
    surah: int,
    start: int | None = None,
    end: int | None = None,
    *,
    transcriber: Transcriber,
    filename: str = "audio.wav",
    quran: Quran | None = None,
) -> RecitationReport:
    """Transcrit `audio` et l'evalue contre le passage demande."""
    corpus = quran if quran is not None else default_quran()
    passage = corpus.passage(surah, start, end)
    transcription = transcriber.transcribe(audio, filename=filename)
    return RecitationReport(
        surah=surah,
        surah_name=corpus.surah(surah).name,
        transcription=transcription,
        ayat=compare_passage(passage, transcription),
    )
