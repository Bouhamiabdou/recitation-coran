// Applique le moteur JavaScript au corpus de cas recu sur stdin et emet le
// resultat sur stdout. Compare a la sortie Python par test_parite_moteur_js.py.
import { comparePassage } from "../../netlify/functions/_shared/compare.mjs";
import { passage } from "../../netlify/functions/_shared/quran.mjs";

const entree = await new Promise((resoudre) => {
  let brut = "";
  process.stdin.setEncoding("utf-8");
  process.stdin.on("data", (morceau) => { brut += morceau; });
  process.stdin.on("end", () => resoudre(brut));
});

const sortie = JSON.parse(entree).map((cas) => ({
  cle: cas.cle,
  ayat: comparePassage(passage(cas.surah, 1, cas.fin), cas.transcription),
}));

process.stdout.write(JSON.stringify(sortie));
