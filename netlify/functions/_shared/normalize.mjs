// Port JavaScript de src/recitation_coran/normalize.py.
// Les plages de caracteres sont identiques a celles de la version Python ;
// toute modification doit etre repercutee des deux cotes.

const DIACRITICS = /[ؐ-ًؚ-ٰٟۖ-ۜ۟-۪ۨ-ۭ]/gu;
const JOINERS = /[\u0640\u2009]/gu; // tatweel + espace fine : jamais des separateurs de mots

// Hamza combinante (U+0654 suscrite, U+0655 souscrite) : elle porte le phoneme
// hamza, pas une vocalisation. Sur un support yaa/waw le support est un simple
// siege et disparait avec elle ; ailleurs seule la marque devient une hamza.
const HAMZA_ON_SEAT = /[\u064A\u0648][\u064B-\u0653\u0670\u06D6-\u06ED]*[\u0654\u0655]/gu;
const HAMZA_MARK = /[\u0654\u0655]/gu;
const NON_LETTER = /[^ء-يٱ-ۓa-zA-Z0-9 ]/gu;

// Le rasm uthmani ecrit hamza + alif long en toutes lettres (ءامنوا, القرءان)
// la ou l'orthographe moderne, celle des services de transcription, utilise
// l'alif madda (آمنوا, القرآن). `آ` etant deja ramene a `ا`, on aligne `ءا`.
const HAMZA_ALIF = /\u0621\u0627/gu;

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
  out = out.replace(JOINERS, "");
  out = out.replace(HAMZA_ON_SEAT, "\u0621");
  out = out.replace(HAMZA_MARK, "\u0621");
  out = out.replace(DIACRITICS, "");
  out = out.replace(NON_LETTER, " ");
  out = Array.from(out, (c) => LETTER_MAP.get(c) ?? c).join("");
  out = out.replace(HAMZA_ALIF, "\u0627");
  return out.split(/\s+/u).filter(Boolean).join(" ");
}

export function tokenize(text) {
  const normalized = normalize(text);
  return normalized ? normalized.split(" ") : [];
}
