"""API HTTP (FastAPI) et application web.

Lancement : `uvicorn recitation_coran.api:app --reload`, puis ouvrir
`http://localhost:8000/` pour l'interface, ou `/docs` pour l'API.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from .checker import check_recitation
from .quran import QuranDataError, default_quran
from .transcription import ApiTranscriber, TranscriptionError, Transcriber

app = FastAPI(
    title="recitation-coran",
    description="Evaluation automatique de la recitation du Coran.",
    version="0.1.0",
)

_INDEX = Path(__file__).parent / "static" / "index.html"


def get_transcriber() -> Transcriber:
    """Dependance surchargeable dans les tests via `app.dependency_overrides`."""
    try:
        return ApiTranscriber.from_env()
    except TranscriptionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def index() -> FileResponse:
    """Sert l'application web (enregistrement au micro et rapport visuel)."""
    return FileResponse(_INDEX, media_type="text/html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/surahs")
def list_surahs() -> dict:
    quran = default_quran()
    return {
        "surahs": [
            {
                "number": number,
                "name": quran.surahs[number].name,
                "transliteration": quran.surahs[number].transliteration,
                "ayat": len(quran.surahs[number].ayat),
            }
            for number in sorted(quran.surahs)
        ]
    }


@app.get("/surahs/{surah}")
def get_surah(surah: int, start: int | None = None, end: int | None = None) -> dict:
    try:
        passage = default_quran().passage(surah, start, end)
    except QuranDataError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "surah": surah,
        "ayat": [{"number": a.number, "text": a.text} for a in passage],
    }


@app.post("/check")
async def check(
    audio: UploadFile = File(..., description="Enregistrement de la recitation"),
    surah: int = Form(...),
    start: int | None = Form(None),
    end: int | None = Form(None),
    transcriber: Transcriber = Depends(get_transcriber),
) -> dict:
    content = await audio.read()
    if not content:
        raise HTTPException(status_code=400, detail="Fichier audio vide.")
    try:
        report = check_recitation(
            content,
            surah,
            start,
            end,
            transcriber=transcriber,
            filename=audio.filename or "audio.wav",
        )
    except QuranDataError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TranscriptionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return report.to_dict()
