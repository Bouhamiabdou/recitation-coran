"""Transcription audio via une API externe compatible OpenAI.

Le point d'entree attendu est `POST {base_url}/audio/transcriptions` en
multipart (`file`, `model`, `language`), qui repond `{"text": "..."}`. C'est le
contrat d'OpenAI et de plusieurs services compatibles (Groq, serveurs
whisper.cpp, LiteLLM), donc changer de fournisseur ne demande que de changer
`RECITATION_API_BASE`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import httpx

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "whisper-1"
DEFAULT_LANGUAGE = "ar"
DEFAULT_TIMEOUT = 120.0

_MIME_TYPES = {
    ".flac": "audio/flac",
    ".m4a": "audio/mp4",
    ".mp3": "audio/mpeg",
    ".mp4": "audio/mp4",
    ".ogg": "audio/ogg",
    ".wav": "audio/wav",
    ".webm": "audio/webm",
}


class TranscriptionError(RuntimeError):
    """Echec de l'appel au service de transcription."""


class Transcriber(Protocol):
    """Contrat minimal : des octets audio en entree, du texte arabe en sortie."""

    def transcribe(self, audio: bytes, filename: str = "audio.wav") -> str: ...


@dataclass
class ApiTranscriber:
    """Transcripteur s'appuyant sur une API distante."""

    api_key: str
    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL
    language: str = DEFAULT_LANGUAGE
    timeout: float = DEFAULT_TIMEOUT
    client: httpx.Client | None = None

    @classmethod
    def from_env(cls) -> "ApiTranscriber":
        """Construit le transcripteur depuis `RECITATION_API_*`."""
        api_key = os.environ.get("RECITATION_API_KEY", "")
        if not api_key:
            raise TranscriptionError(
                "Cle d'API absente : definir RECITATION_API_KEY "
                "(et RECITATION_API_BASE / RECITATION_API_MODEL si besoin)."
            )
        return cls(
            api_key=api_key,
            base_url=os.environ.get("RECITATION_API_BASE", DEFAULT_BASE_URL).rstrip("/"),
            model=os.environ.get("RECITATION_API_MODEL", DEFAULT_MODEL),
            language=os.environ.get("RECITATION_API_LANGUAGE", DEFAULT_LANGUAGE),
        )

    def transcribe(self, audio: bytes, filename: str = "audio.wav") -> str:
        mime = _MIME_TYPES.get(Path(filename).suffix.lower(), "application/octet-stream")
        request = {
            "url": f"{self.base_url}/audio/transcriptions",
            "headers": {"Authorization": f"Bearer {self.api_key}"},
            "files": {"file": (filename, audio, mime)},
            "data": {"model": self.model, "language": self.language},
        }
        try:
            if self.client is not None:
                response = self.client.post(**request, timeout=self.timeout)
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    response = client.post(**request)
        except httpx.HTTPError as exc:
            raise TranscriptionError(f"Appel au service de transcription impossible : {exc}") from exc

        if response.status_code >= 400:
            raise TranscriptionError(
                f"Le service a repondu {response.status_code} : {response.text[:300]}"
            )
        try:
            text = response.json()["text"]
        except (ValueError, KeyError) as exc:
            raise TranscriptionError(f"Reponse inattendue du service : {response.text[:300]}") from exc
        return text.strip()


@dataclass
class StaticTranscriber:
    """Transcripteur factice retournant un texte fixe (tests, demonstrations)."""

    text: str

    def transcribe(self, audio: bytes, filename: str = "audio.wav") -> str:
        return self.text


def transcribe_file(path: str | os.PathLike[str], transcriber: Transcriber | None = None) -> str:
    """Transcrit le fichier `path` (transcripteur issu de l'environnement par defaut)."""
    audio_path = Path(path)
    if not audio_path.is_file():
        raise TranscriptionError(f"Fichier audio introuvable : {audio_path}")
    engine = transcriber if transcriber is not None else ApiTranscriber.from_env()
    return engine.transcribe(audio_path.read_bytes(), filename=audio_path.name)
