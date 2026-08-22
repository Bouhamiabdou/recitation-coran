// Port JavaScript de src/recitation_coran/normalize.py.
// Les plages de caracteres sont identiques a celles de la version Python ;
// toute modification doit etre repercutee des deux cotes.

const DIACRITICS = /[ؐ-ًؚ-ٰٟۖ-ۜ۟-۪ۨ-ۭ]/gu;
const TATWEEL = /ـ/gu;
const NON_LETTER = /[^ء-يٱ-ۓa-zA-Z0-9 ]/gu;

const LETTER_MAP = new Map([
  ["آ", "ا"], // آ -> ا
  ["أ", "ا"], // أ -> ا
  ["إ", "ا"], // إ -> ا
  ["ٱ", "ا"], // ٱ -> ا
  ["ى", "ي"], // ى -> ي
  ["ة", "ه"], // ة -> ه
  ["ؤ", "ء"], // ؤ -> ء
  ["ئ", "ء"], // ئ -> ء
]);

export function normalize(text) {
  let out = text.normalize("NFC");
  out = out.replace(DIACRITICS, "");
  out = out.replace(TATWEEL, "");
  out = out.replace(NON_LETTER, " ");
  out = Array.from(out, (c) => LETTER_MAP.get(c) ?? c).join("");
  return out.split(/\s+/u).filter(Boolean).join(" ");
}

export function tokenize(text) {
  const normalized = normalize(text);
  return normalized ? normalized.split(" ") : [];
}
