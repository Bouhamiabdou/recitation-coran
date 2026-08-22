import httpx
import pytest

from recitation_coran.transcription import (
    ApiTranscriber,
    StaticTranscriber,
    TranscriptionError,
    transcribe_file,
)


def _transcriber(handler) -> ApiTranscriber:
    transport = httpx.MockTransport(handler)
    return ApiTranscriber(api_key="cle-test", client=httpx.Client(transport=transport))


def test_transcription_reussie_retourne_le_texte():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/audio/transcriptions")
        assert request.headers["Authorization"] == "Bearer cle-test"
        return httpx.Response(200, json={"text": "  قل هو الله أحد  "})

    assert _transcriber(handler).transcribe(b"RIFF", "test.wav") == "قل هو الله أحد"


def test_le_modele_et_la_langue_sont_envoyes():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.content.decode("utf-8", errors="replace")
        return httpx.Response(200, json={"text": "..."})

    transcriber = _transcriber(handler)
    transcriber.model = "whisper-large-v3"
    transcriber.transcribe(b"RIFF", "test.mp3")
    assert "whisper-large-v3" in captured["body"]
    assert 'name="language"' in captured["body"]


def test_erreur_http_est_convertie_en_transcription_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, text="invalid api key")

    with pytest.raises(TranscriptionError, match="401"):
        _transcriber(handler).transcribe(b"RIFF")


def test_reponse_sans_champ_texte_est_signalee():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"erreur": "aucun"})

    with pytest.raises(TranscriptionError, match="Reponse inattendue"):
        _transcriber(handler).transcribe(b"RIFF")


def test_panne_reseau_est_signalee():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connexion refusee")

    with pytest.raises(TranscriptionError, match="impossible"):
        _transcriber(handler).transcribe(b"RIFF")


def test_from_env_exige_une_cle(monkeypatch):
    monkeypatch.delenv("RECITATION_API_KEY", raising=False)
    with pytest.raises(TranscriptionError, match="RECITATION_API_KEY"):
        ApiTranscriber.from_env()


def test_from_env_lit_la_configuration(monkeypatch):
    monkeypatch.setenv("RECITATION_API_KEY", "abc")
    monkeypatch.setenv("RECITATION_API_BASE", "https://exemple.test/v1/")
    monkeypatch.setenv("RECITATION_API_MODEL", "whisper-large-v3")
    transcriber = ApiTranscriber.from_env()
    assert transcriber.base_url == "https://exemple.test/v1"
    assert transcriber.model == "whisper-large-v3"


def test_transcribe_file_lit_le_fichier(tmp_path):
    audio = tmp_path / "recitation.wav"
    audio.write_bytes(b"RIFF")
    assert transcribe_file(audio, StaticTranscriber("نص")) == "نص"


def test_transcribe_file_signale_un_fichier_absent(tmp_path):
    with pytest.raises(TranscriptionError, match="introuvable"):
        transcribe_file(tmp_path / "absent.wav", StaticTranscriber("نص"))
