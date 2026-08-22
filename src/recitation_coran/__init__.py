"""recitation-coran : reconnaissance et evaluation de la recitation du Coran."""

from .checker import RecitationReport, check_recitation
from .compare import AyahResult, ComparisonResult, WordResult, WordStatus, compare, compare_passage
from .normalize import normalize, tokenize
from .quran import Ayah, Quran, QuranDataError, Surah, default_quran, load_quran
from .transcription import (
    ApiTranscriber,
    StaticTranscriber,
    Transcriber,
    TranscriptionError,
    transcribe_file,
)

__version__ = "0.1.0"

__all__ = [
    "ApiTranscriber",
    "Ayah",
    "AyahResult",
    "ComparisonResult",
    "Quran",
    "QuranDataError",
    "RecitationReport",
    "StaticTranscriber",
    "Surah",
    "Transcriber",
    "TranscriptionError",
    "WordResult",
    "WordStatus",
    "check_recitation",
    "compare",
    "compare_passage",
    "default_quran",
    "load_quran",
    "normalize",
    "tokenize",
    "transcribe_file",
    "__version__",
]
