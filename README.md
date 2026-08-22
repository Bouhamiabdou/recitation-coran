# recitation-coran

Reconnaissance et évaluation de la récitation du Coran : on enregistre une
récitation, l'audio est transcrit par un service de reconnaissance vocale
arabe, puis la transcription est comparée mot à mot au texte de référence pour
signaler les mots omis, ajoutés ou remplacés.

## Installation

```bash
pip install -e ".[api,dev]"
```

## Configuration

La transcription passe par une API externe compatible OpenAI
(`POST {base}/audio/transcriptions`) : OpenAI, Groq, un serveur whisper.cpp,
LiteLLM… Changer de fournisseur ne demande que de changer l'URL de base.

| Variable | Rôle | Défaut |
| --- | --- | --- |
| `RECITATION_API_KEY` | Clé d'API — **requise** pour transcrire de l'audio | — |
| `RECITATION_API_BASE` | URL de base du service | `https://api.openai.com/v1` |
| `RECITATION_API_MODEL` | Modèle de transcription | `whisper-1` |
| `RECITATION_API_LANGUAGE` | Langue passée au service | `ar` |
| `RECITATION_QURAN_DATA` | Corpus coranique à utiliser | échantillon intégré |

```bash
export RECITATION_API_KEY="votre-cle"
```

## Utilisation en ligne de commande

```bash
# Sourates disponibles dans le corpus chargé
recitation-coran surahs

# Texte d'un passage
recitation-coran text 112
recitation-coran text 1 --start 2 --end 4

# Évaluer un enregistrement
recitation-coran check --audio recitation.wav --surah 112

# Évaluer une transcription déjà disponible (aucun appel API)
recitation-coran check --surah 112 --text "قل هو الله احد ..."

# Sortie machine
recitation-coran check --audio recitation.wav --surah 112 --json
```

Exemple de rapport :

```
Transcription : قل هو الله احد الله الصمد لم يلد ولم يولد ولم يكن له كفو

Ayah   1 — 100%  قل هو الله أحد
Ayah   2 — 100%  الله الصمد
Ayah   3 — 100%  لم يلد ولم يولد
Ayah   4 —  60%  ولم يكن له كفوا أحد
    · «كفو» au lieu de «كفوا»
    · «احد» manque

Score global : 87%  (13/15 mots)
```

## API HTTP

```bash
uvicorn recitation_coran.api:app --reload
```

| Route | Description |
| --- | --- |
| `GET /health` | État du service |
| `GET /surahs` | Sourates disponibles |
| `GET /surahs/{n}?start=&end=` | Texte d'un passage |
| `POST /check` | `multipart` : `audio`, `surah`, `start`, `end` → rapport JSON |

```bash
curl -X POST http://localhost:8000/check \
  -F audio=@recitation.wav \
  -F surah=112
```

Documentation interactive sur `http://localhost:8000/docs`.

## Utilisation comme bibliothèque

```python
from recitation_coran import compare_passage, default_quran

passage = default_quran().passage(112)
for resultat in compare_passage(passage, transcription):
    print(resultat.ayah.number, resultat.comparison.accuracy)
```

## Fonctionnement de la comparaison

1. **Normalisation** (`normalize.py`) — les deux textes sont ramenés à une forme
   commune : suppression des harakat, du tatweel et des signes de waqf,
   unification des hamzas et alifs (`أ إ آ ٱ` → `ا`), de `ة`→`ه` et `ى`→`ي`.
   Une récitation transcrite sans vocalisation n'est donc jamais pénalisée.
2. **Alignement** (`compare.py`) — un diff mot à mot
   (`difflib.SequenceMatcher`) classe chaque mot en `correct`, `manquant`,
   `ajouté` ou `remplacé`, avec sa position dans la référence.
3. **Découpage par ayah** — sur une récitation continue, chaque mot récité est
   attribué à l'ayah du mot de référence auquel il s'aligne, ce qui permet un
   score par ayah plutôt qu'un score global unique.

Les mots ajoutés (bruit, `بسم الله` d'introduction, reprises) sont signalés
mais ne réduisent pas le score, qui mesure la part du texte de référence
correctement récitée.

## Corpus

Le paquet embarque un échantillon (Al-Fatiha, Al-Asr, Al-Kawthar, An-Nasr,
Al-Ikhlas, Al-Falaq, An-Nas) pour fonctionner sans installation
supplémentaire. Pour le texte complet, pointer `RECITATION_QURAN_DATA` vers un
JSON de même forme :

```json
{"surahs": [{"number": 1, "name": "الفاتحة", "transliteration": "Al-Fatiha",
             "ayat": ["بسم الله الرحمن الرحيم", "..."]}]}
```

## Tests

```bash
pytest
```
