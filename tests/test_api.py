import pytest
from fastapi.testclient import TestClient

from recitation_coran.api import app, get_transcriber
from recitation_coran.transcription import StaticTranscriber, TranscriptionError

IKHLAS = "قل هو الله أحد الله الصمد لم يلد ولم يولد ولم يكن له كفوا أحد"


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_liste_des_sourates(client):
    payload = client.get("/surahs").json()
    assert {s["number"] for s in payload["surahs"]} >= {1, 112, 114}


def test_texte_dune_sourate(client):
    payload = client.get("/surahs/112", params={"start": 1, "end": 2}).json()
    assert [a["number"] for a in payload["ayat"]] == [1, 2]


def test_sourate_inexistante_renvoie_404(client):
    assert client.get("/surahs/115").status_code == 404


def test_check_retourne_le_rapport(client):
    app.dependency_overrides[get_transcriber] = lambda: StaticTranscriber(IKHLAS)
    response = client.post(
        "/check",
        files={"audio": ("recitation.wav", b"RIFF", "audio/wav")},
        data={"surah": "112"},
    )
    payload = response.json()
    assert response.status_code == 200
    assert payload["accuracy"] == 1.0
    assert len(payload["ayat"]) == 4


def test_check_refuse_un_audio_vide(client):
    app.dependency_overrides[get_transcriber] = lambda: StaticTranscriber(IKHLAS)
    response = client.post(
        "/check",
        files={"audio": ("vide.wav", b"", "audio/wav")},
        data={"surah": "112"},
    )
    assert response.status_code == 400


def test_echec_de_transcription_renvoie_502(client):
    class Failing:
        def transcribe(self, audio: bytes, filename: str = "audio.wav") -> str:
            raise TranscriptionError("service indisponible")

    app.dependency_overrides[get_transcriber] = Failing
    response = client.post(
        "/check",
        files={"audio": ("recitation.wav", b"RIFF", "audio/wav")},
        data={"surah": "112"},
    )
    assert response.status_code == 502


def test_sans_cle_api_le_service_repond_503(client, monkeypatch):
    monkeypatch.delenv("RECITATION_API_KEY", raising=False)
    response = client.post(
        "/check",
        files={"audio": ("recitation.wav", b"RIFF", "audio/wav")},
        data={"surah": "112"},
    )
    assert response.status_code == 503


def test_la_page_est_servie_a_la_racine(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Récitation du Coran" in response.text


def test_la_page_utilise_les_routes_de_lapi(client):
    page = client.get("/").text
    assert 'fetch("/surahs")' in page
    assert '"/check"' in page
