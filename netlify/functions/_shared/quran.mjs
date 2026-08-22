// Le corpus est importe depuis le paquet Python : une seule source de verite
// pour le texte de reference, partagee par les deux backends.
import corpus from "../../../src/recitation_coran/data/quran-sample.json" with { type: "json" };

const PAR_NUMERO = new Map(
  corpus.surahs.map((s) => [
    s.number,
    {
      number: s.number,
      name: s.name ?? "",
      transliteration: s.transliteration ?? "",
      ayat: s.ayat.map((text, i) => ({ surah: s.number, number: i + 1, text })),
    },
  ]),
);

export class QuranDataError extends Error {}

export function listeSourates() {
  return [...PAR_NUMERO.values()]
    .sort((a, b) => a.number - b.number)
    .map((s) => ({
      number: s.number,
      name: s.name,
      transliteration: s.transliteration,
      ayat: s.ayat.length,
    }));
}

export function sourate(numero) {
  const trouvee = PAR_NUMERO.get(numero);
  if (!trouvee) {
    const connues = [...PAR_NUMERO.keys()].sort((a, b) => a - b).join(", ");
    throw new QuranDataError(
      `Sourate ${numero} absente du corpus charge (disponibles : ${connues}).`,
    );
  }
  return trouvee;
}

export function passage(numero, debut, fin) {
  const { ayat } = sourate(numero);
  const premier = debut ?? 1;
  const dernier = fin ?? ayat.length;
  if (premier < 1 || dernier > ayat.length) {
    throw new QuranDataError(
      `Ayah hors limites : la sourate ${numero} en compte ${ayat.length}.`,
    );
  }
  if (premier > dernier) {
    throw new QuranDataError(`Intervalle vide : ${premier}-${dernier}.`);
  }
  return ayat.slice(premier - 1, dernier);
}
