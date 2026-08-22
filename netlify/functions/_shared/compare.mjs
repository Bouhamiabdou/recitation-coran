// Port JavaScript de src/recitation_coran/compare.py.
// La forme des objets retournes reproduit celle de l'API Python, afin que la
// meme page HTML fonctionne avec les deux backends.

import { getOpcodes } from "./difflib.mjs";
import { tokenize } from "./normalize.mjs";

export const STATUT = {
  CORRECT: "correct",
  MANQUANT: "manquant",
  AJOUTE: "ajoute",
  REMPLACE: "remplace",
};

function mot(status, expected, recited, position) {
  return { status, expected, recited, position };
}

export function compare(reference, transcription) {
  const expected = tokenize(reference);
  const recited = tokenize(transcription);
  const words = [];

  for (const [tag, i1, i2, j1, j2] of getOpcodes(expected, recited)) {
    if (tag === "equal") {
      for (let offset = 0; offset < i2 - i1; offset += 1) {
        const index = i1 + offset;
        words.push(mot(STATUT.CORRECT, expected[index], recited[j1 + offset], index));
      }
    } else if (tag === "replace") {
      const paired = Math.min(i2 - i1, j2 - j1);
      for (let offset = 0; offset < paired; offset += 1) {
        const index = i1 + offset;
        words.push(mot(STATUT.REMPLACE, expected[index], recited[j1 + offset], index));
      }
      for (let index = i1 + paired; index < i2; index += 1) {
        words.push(mot(STATUT.MANQUANT, expected[index], null, index));
      }
      for (let index = j1 + paired; index < j2; index += 1) {
        words.push(mot(STATUT.AJOUTE, null, recited[index], null));
      }
    } else if (tag === "delete") {
      for (let index = i1; index < i2; index += 1) {
        words.push(mot(STATUT.MANQUANT, expected[index], null, index));
      }
    } else if (tag === "insert") {
      for (let index = j1; index < j2; index += 1) {
        words.push(mot(STATUT.AJOUTE, null, recited[index], null));
      }
    }
  }

  const compte = (statut) => words.filter((w) => w.status === statut).length;
  const referenceWords = words.filter((w) => w.expected !== null).length;
  const correct = compte(STATUT.CORRECT);

  return {
    reference,
    transcription,
    accuracy: referenceWords ? Number((correct / referenceWords).toFixed(4)) : 0,
    counts: {
      reference_words: referenceWords,
      correct,
      missing: compte(STATUT.MANQUANT),
      extra: compte(STATUT.AJOUTE),
      substituted: compte(STATUT.REMPLACE),
    },
    words,
  };
}

export function comparePassage(ayat, transcription) {
  if (!ayat.length) return [];

  const referenceWords = [];
  const owner = [];
  ayat.forEach((ayah, position) => {
    for (const w of tokenize(ayah.text)) {
      referenceWords.push(w);
      owner.push(position);
    }
  });

  const recited = tokenize(transcription);
  const buckets = ayat.map(() => []);
  let lastOwner = 0;

  for (const [tag, i1, i2, j1, j2] of getOpcodes(referenceWords, recited)) {
    if (tag === "insert") {
      for (let index = j1; index < j2; index += 1) buckets[lastOwner].push(recited[index]);
      continue;
    }
    if (tag === "delete") {
      lastOwner = owner[i2 - 1];
      continue;
    }
    for (let offset = 0; offset < j2 - j1; offset += 1) {
      const index = Math.min(i1 + offset, i2 - 1);
      lastOwner = owner[index];
      buckets[lastOwner].push(recited[j1 + offset]);
    }
  }

  return ayat.map((ayah, position) => ({
    surah: ayah.surah,
    ayah: ayah.number,
    ...compare(ayah.text, buckets[position].join(" ")),
  }));
}
