// Equivalent Netlify de GET /surahs de l'API Python.
import { listeSourates, passage, QuranDataError } from "./_shared/quran.mjs";

const json = (corps, status = 200) =>
  new Response(JSON.stringify(corps), {
    status,
    headers: { "content-type": "application/json; charset=utf-8" },
  });

export default async (req) => {
  const url = new URL(req.url);
  // /surahs -> la liste ; /surahs/112 -> le texte du passage.
  const segment = url.pathname.replace(/^\/surahs\/?/, "");

  if (!segment) return json({ surahs: listeSourates() });

  const numero = Number.parseInt(segment, 10);
  if (!Number.isInteger(numero)) {
    return json({ detail: `Numero de sourate invalide : ${segment}` }, 400);
  }

  const entier = (nom) => {
    const brut = url.searchParams.get(nom);
    return brut === null || brut === "" ? null : Number.parseInt(brut, 10);
  };

  try {
    const ayat = passage(numero, entier("start"), entier("end"));
    return json({ surah: numero, ayat: ayat.map((a) => ({ number: a.number, text: a.text })) });
  } catch (erreur) {
    if (erreur instanceof QuranDataError) return json({ detail: erreur.message }, 404);
    throw erreur;
  }
};

export const config = { path: ["/surahs", "/surahs/:numero"] };
