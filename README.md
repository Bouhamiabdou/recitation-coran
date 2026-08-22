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
| `RECITATION_QURAN_DATA` | Corpus coranique à utiliser | corpus complet intégré |

```bash
export RECITATION_API_KEY="votre-cle"
```

## Application web

```bash
pip install -e ".[api]"
export RECITATION_API_KEY="votre-cle"
uvicorn recitation_coran.api:app --reload
```

Ouvrir <http://localhost:8000/> : choisir la sourate (et éventuellement un
intervalle d'ayat), appuyer sur **Enregistrer**, réciter, puis **Arrêter**.
Le rapport s'affiche avec le texte de référence colorié — mot correct,
manquant, remplacé ou ajouté — et un score par ayah.

Le bouton **Choisir un fichier** accepte un enregistrement existant ; c'est
aussi la solution de repli quand le micro n'est pas disponible (le navigateur
n'autorise `getUserMedia` que sur `localhost` ou en HTTPS).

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

Ayah   1 — 100%  قُلۡ هُوَ ٱللَّهُ أَحَدٌ
Ayah   2 — 100%  ٱللَّهُ ٱلصَّمَدُ
Ayah   3 — 100%  لَمۡ يَلِدۡ وَلَمۡ يُولَدۡ
Ayah   4 —  60%  وَلَمۡ يَكُن لَّهُۥ كُفُوًا أَحَدُۢ
    · «كفو» au lieu de «كفوا»
    · «احد» manque

Score global : 87%  (13/15 mots)
```

## API HTTP

Le même serveur expose l'application web et l'API :

| Route | Description |
| --- | --- |
| `GET /` | Application web |
| `GET /health` | État du service |
| `GET /surahs` | Sourates disponibles |
| `GET /surahs/{n}?start=&end=` | Texte d'un passage |
| `POST /check` | `multipart` : `audio`, `surah`, `start`, `end` → rapport JSON |

```bash
curl -X POST http://localhost:8000/check \
  -F audio=@recitation.wav \
  -F surah=112
```

Documentation interactive de l'API sur <http://localhost:8000/docs>.

## Déploiement sur Netlify

Netlify n'exécute que du Node.js, jamais du Python. L'application déployée
repose donc sur deux fonctions serverless (`netlify/functions/`) qui
reproduisent le contrat des routes `/surahs` et `/check` de l'API FastAPI :
la **même page HTML** fonctionne avec les deux backends, et le corpus
coranique est importé depuis le paquet Python — une seule source de vérité.

Le moteur (normalisation, alignement) existe donc en deux exemplaires, Python
et JavaScript. `tests/test_parite_moteur_js.py` compare les deux sur plus de
300 récitations mutées et échoue à la moindre divergence : **toute
modification de `normalize.py` ou `compare.py` doit être répercutée dans
`netlify/functions/_shared/`.**

Déploiement :

```bash
netlify deploy --build --prod
```

Puis définir la clé d'API dans *Site configuration → Environment variables* :

| Variable | Obligatoire |
| --- | --- |
| `RECITATION_API_KEY` | oui |
| `RECITATION_API_BASE` / `RECITATION_API_MODEL` / `RECITATION_API_LANGUAGE` | non |

La clé reste côté serveur : la fonction `check` appelle le service de
transcription, le navigateur ne la voit jamais.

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

   Le texte de référence étant en rasm uthmani, trois règles rapprochent son
   orthographe de celle que produisent les services de transcription :

   - la **hamza combinante** (`U+0654`, `U+0655`) porte une consonne et non une
     vocalisation ; la retirer avec les harakat ferait disparaître un phonème.
     Posée sur un support yâ' ou wâw, le support n'est qu'un siège et disparaît
     avec elle — `ٱمۡرِيٕ` et `ٱمْرِئ` donnent le même mot ;
   - `ءا` écrit en toutes lettres est ramené à `ا`, comme l'est déjà `آ` : sans
     cela `ءامنوا` (rasm) et `آمنوا` (transcription) seraient deux mots
     différents, et 1241 versets signaleraient une erreur inexistante ;
   - l'**espace fine** (`U+2009`), utilisée par certaines éditions pour caler
     une hamza suscrite, ne coupe pas un mot.
2. **Alignement** (`compare.py`) — un diff mot à mot
   (`difflib.SequenceMatcher`) classe chaque mot en `correct`, `manquant`,
   `ajouté` ou `remplacé`, avec sa position dans la référence.
3. **Découpage par ayah** — sur une récitation continue, chaque mot récité est
   attribué à l'ayah du mot de référence auquel il s'aligne, ce qui permet un
   score par ayah plutôt qu'un score global unique.

Les mots ajoutés (bruit, `بسم الله` d'introduction, reprises) sont signalés
mais ne réduisent pas le score, qui mesure la part du texte de référence
correctement récitée.

Les scores sont arrondis **au supérieur sur une égalité exacte**, des deux
côtés : `round()` en Python arrondit au pair le plus proche et `toFixed` en
JavaScript au supérieur, ce qui faisait diverger les deux moteurs dès qu'un
score tombait pile sur un demi (1/32 des mots corrects, par exemple).

### Ce que la comparaison ne fait pas

Elle vérifie les **mots**, pas le **tajwid** : un mot omis, ajouté ou remplacé
est détecté, mais rien n'est dit des makhârij, des madd ou du ghunna. C'est un
contrôle de mémorisation, pas un correcteur de prononciation.

Deux conventions orthographiques restent non résolues, sur une dizaine de
versets : la soudure des mots (`بعدما` contre `بعد ما`) et l'écriture de
l'alif suscrit. Selon l'orthographe rendue par le service de transcription,
ces mots peuvent être comptés faux.

## Corpus

Le paquet embarque **le Coran complet** : 114 sourates, 6236 ayat, texte
uthmani. Aucune configuration n'est nécessaire.

Le texte provient de [The Noble Qur'an Encyclopedia](https://quranenc.com),
distribué par le paquet npm `quran-json@3.1.2`. Il a été **recoupé avec une
seconde source indépendante** (le texte de [Tanzil.net](https://tanzil.net),
via le paquet npm `quran@0.0.9`) : les 6236 ayat concordent à 99,84 % après
normalisation, et les 10 écarts restants sont des conventions orthographiques
(soudure de `بعدما`/`بعد ما`, écriture de l'alif suscrit), sans divergence
réelle de texte. `tests/test_corpus_complet.py` verrouille la structure :
numérotation Hafs, aucune ayah vide, et aucune basmala préfixée à l'ayah 1 —
certaines éditions la collent au début de chaque sourate, ce qui fausserait le
score de toutes les premières ayat.

Pour régénérer le fichier :

```bash
npm install quran-json@3.1.2
python tools/construire_corpus.py node_modules/quran-json/dist/quran.json
```

Le script refuse de produire un corpus qui ne respecte pas la numérotation Hafs.

Pour utiliser une autre édition, pointer `RECITATION_QURAN_DATA` vers un JSON de
même forme :

```json
{"surahs": [{"number": 1, "name": "الفاتحة", "transliteration": "Al-Fatiha",
             "ayat": ["بسم الله الرحمن الرحيم", "..."]}]}
```

## Tests

```bash
pytest                       # moteur Python, CLI, API
node --test tests/js/*.test.mjs   # fonctions Netlify
```
