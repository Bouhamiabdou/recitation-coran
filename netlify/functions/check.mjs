// Equivalent Netlify de POST /check de l'API Python.
// La cle d'API reste cote serveur : le navigateur ne la voit jamais.
import { comparePassage } from "./_shared/compare.mjs";
import { passage, QuranDataError, sourate } from "./_shared/quran.mjs";

const BASE_PAR_DEFAUT = "https://api.openai.com/v1";
const MODELE_PAR_DEFAUT = "whisper-1";
const LANGUE_PAR_DEFAUT = "ar";

const json = (corps, status = 200) =>
  new Response(JSON.stringify(corps), {
    status,
    headers: { "content-type": "application/json; charset=utf-8" },
  });

async function transcrire(fichier) {
  const cle = Netlify.env.get("RECITATION_API_KEY");
  if (!cle) {
    throw Object.assign(
      new Error(
        "Cle d'API absente : definir RECITATION_API_KEY dans les variables "
        + "d'environnement du site Netlify.",
      ),
      { status: 503 },
    );
  }

  const base = (Netlify.env.get("RECITATION_API_BASE") ?? BASE_PAR_DEFAUT).replace(/\/+$/, "");
  const donnees = new FormData();
  donnees.append("file", fichier, fichier.name || "audio.webm");
  donnees.append("model", Netlify.env.get("RECITATION_API_MODEL") ?? MODELE_PAR_DEFAUT);
  donnees.append("language", Netlify.env.get("RECITATION_API_LANGUAGE") ?? LANGUE_PAR_DEFAUT);

  let reponse;
  try {
    reponse = await fetch(`${base}/audio/transcriptions`, {
      method: "POST",
      headers: { Authorization: `Bearer ${cle}` },
      body: donnees,
    });
  } catch (erreur) {
    throw Object.assign(
      new Error(`Appel au service de transcription impossible : ${erreur.message}`),
      { status: 502 },
    );
  }

  if (!reponse.ok) {
    const texte = (await reponse.text()).slice(0, 300);
    throw Object.assign(
      new Error(`Le service a repondu ${reponse.status} : ${texte}`),
      { status: 502 },
    );
  }

  const corps = await reponse.json();
  if (typeof corps.text !== "string") {
    throw Object.assign(new Error("Reponse inattendue du service de transcription."), { status: 502 });
  }
  return corps.text.trim();
}

export default async (req) => {
  if (req.method !== "POST") return json({ detail: "Methode non autorisee." }, 405);

  let formulaire;
  try {
    formulaire = await req.formData();
  } catch {
    return json({ detail: "Requete multipart invalide." }, 400);
  }

  const fichier = formulaire.get("audio");
  if (!fichier || typeof fichier === "string" || fichier.size === 0) {
    return json({ detail: "Fichier audio vide." }, 400);
  }

  const entier = (nom) => {
    const brut = formulaire.get(nom);
    return brut === null || brut === "" ? null : Number.parseInt(brut, 10);
  };
  const numero = entier("surah");
  if (!Number.isInteger(numero)) return json({ detail: "Numero de sourate manquant." }, 400);

  let ayat;
  let nomSourate;
  try {
    ayat = passage(numero, entier("start"), entier("end"));
    nomSourate = sourate(numero).name;
  } catch (erreur) {
    if (erreur instanceof QuranDataError) return json({ detail: erreur.message }, 404);
    throw erreur;
  }

  let transcription;
  try {
    transcription = await transcrire(fichier);
  } catch (erreur) {
    return json({ detail: erreur.message }, erreur.status ?? 502);
  }

  const resultats = comparePassage(ayat, transcription);
  const total = resultats.reduce((somme, r) => somme + r.counts.reference_words, 0);
  const corrects = resultats.reduce((somme, r) => somme + r.counts.correct, 0);

  return json({
    surah: numero,
    surah_name: nomSourate,
    transcription,
    accuracy: total ? Number((corrects / total).toFixed(4)) : 0,
    ayat: resultats,
  });
};

export const config = { path: "/check" };
