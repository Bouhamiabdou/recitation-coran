// Le corpus est importe depuis le paquet Python : une seule source de verite
// pour le texte de reference, partagee par les deux backends.
import corpus from "../../../src/recitation_coran/data/quran.json" with { type: "json" };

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

// Message d'erreur adapte au corpus charge : cf. Quran._message_sourate_absente
// dans src/recitation_coran/quran.py, qui doit dire la meme chose.
function messageSourateAbsente(numero) {
  const connues = [...PAR_NUMERO.keys()].sort((a, b) => a - b);
  const complet =
    connues.length === 114 && connues[0] === 1 && connues[113] === 114;
  if (complet) {
    return `Sourate ${numero} inexistante : le Coran compte 114 sourates.`;
  }
  const apercu = connues.slice(0, 12).join(", ");
  const suite = connues.length > 12 ? `, ... (${connues.length} sourates)` : "";
  return `Sourate ${numero} absente du corpus charge (disponibles : ${apercu}${suite}).`;
}

export function sourate(numero) {
  const trouvee = PAR_NUMERO.get(numero);
  if (!trouvee) {
    throw new QuranDataError(messageSourateAbsente(numero));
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
