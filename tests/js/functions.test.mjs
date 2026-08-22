// Exerce les fonctions Netlify hors de Netlify : on fournit l'objet global
// `Netlify` et on intercepte fetch pour simuler le service de transcription.
import assert from "node:assert/strict";
import { after, before, describe, it } from "node:test";

const RACINE = new URL("../../netlify/functions/", import.meta.url);
const IKHLAS = "قل هو الله أحد الله الصمد لم يلد ولم يولد ولم يكن له كفوا أحد";

const env = new Map();
globalThis.Netlify = { env: { get: (cle) => env.get(cle) } };

const fetchOrigine = globalThis.fetch;
let reponseSimulee = () => new Response(JSON.stringify({ text: IKHLAS }), { status: 200 });
let derniereRequete = null;

before(() => {
  globalThis.fetch = async (url, options) => {
    derniereRequete = { url: String(url), options };
    return reponseSimulee();
  };
});
after(() => {
  globalThis.fetch = fetchOrigine;
});

const { default: surahs } = await import(new URL("surahs.mjs", RACINE));
const { default: check } = await import(new URL("check.mjs", RACINE));

function requeteCheck(champs = {}) {
  const donnees = new FormData();
  donnees.append("audio", new Blob([new Uint8Array([1, 2, 3])], { type: "audio/webm" }), "r.webm");
  donnees.append("surah", "112");
  for (const [cle, valeur] of Object.entries(champs)) {
    if (valeur === null) donnees.delete(cle);
    else donnees.set(cle, valeur);
  }
  return new Request("https://exemple.test/check", { method: "POST", body: donnees });
}

describe("fonction surahs", () => {
  it("liste les 114 sourates du corpus", async () => {
    const corps = await (await surahs(new Request("https://exemple.test/surahs"))).json();
    assert.equal(corps.surahs.length, 114);
    assert.deepEqual(
      corps.surahs.map((s) => s.number),
      Array.from({ length: 114 }, (_, i) => i + 1),
    );
    assert.equal(
      corps.surahs.reduce((total, s) => total + s.ayat, 0),
      6236,
    );
  });

  it("retourne le texte d'un passage", async () => {
    const reponse = await surahs(new Request("https://exemple.test/surahs/112?start=1&end=2"));
    const corps = await reponse.json();
    assert.equal(reponse.status, 200);
    assert.deepEqual(corps.ayat.map((a) => a.number), [1, 2]);
  });

  it("repond 404 pour une sourate inexistante", async () => {
    const reponse = await surahs(new Request("https://exemple.test/surahs/115"));
    assert.equal(reponse.status, 404);
    assert.match((await reponse.json()).detail, /114 sourates/);
  });
});

describe("fonction check", () => {
  it("repond 503 sans cle d'API", async () => {
    env.delete("RECITATION_API_KEY");
    const reponse = await check(requeteCheck());
    assert.equal(reponse.status, 503);
    assert.match((await reponse.json()).detail, /RECITATION_API_KEY/);
  });

  it("transcrit puis evalue la recitation", async () => {
    env.set("RECITATION_API_KEY", "cle-test");
    const reponse = await check(requeteCheck());
    const corps = await reponse.json();
    assert.equal(reponse.status, 200);
    assert.equal(corps.accuracy, 1);
    assert.equal(corps.ayat.length, 4);
    assert.equal(corps.surah, 112);
  });

  it("envoie la cle et le modele au service, jamais au navigateur", async () => {
    env.set("RECITATION_API_KEY", "cle-test");
    env.set("RECITATION_API_MODEL", "whisper-large-v3");
    const reponse = await check(requeteCheck());
    assert.equal(derniereRequete.options.headers.Authorization, "Bearer cle-test");
    assert.equal(derniereRequete.options.body.get("model"), "whisper-large-v3");
    assert.doesNotMatch(await reponse.text(), /cle-test/);
    env.delete("RECITATION_API_MODEL");
  });

  it("signale une erreur du service de transcription", async () => {
    env.set("RECITATION_API_KEY", "cle-test");
    reponseSimulee = () => new Response("quota depasse", { status: 429 });
    const reponse = await check(requeteCheck());
    assert.equal(reponse.status, 502);
    assert.match((await reponse.json()).detail, /429/);
    reponseSimulee = () => new Response(JSON.stringify({ text: IKHLAS }), { status: 200 });
  });

  it("refuse un audio vide", async () => {
    env.set("RECITATION_API_KEY", "cle-test");
    const donnees = new FormData();
    donnees.append("audio", new Blob([], { type: "audio/webm" }), "vide.webm");
    donnees.append("surah", "112");
    const reponse = await check(new Request("https://exemple.test/check", { method: "POST", body: donnees }));
    assert.equal(reponse.status, 400);
  });

  it("repond 404 pour une sourate inexistante", async () => {
    env.set("RECITATION_API_KEY", "cle-test");
    const reponse = await check(requeteCheck({ surah: "115" }));
    assert.equal(reponse.status, 404);
  });

  it("refuse les methodes autres que POST", async () => {
    const reponse = await check(new Request("https://exemple.test/check"));
    assert.equal(reponse.status, 405);
  });
});

// --- moteur de normalisation : rasm uthmani ---------------------------------
// Ces regles doivent rester identiques a src/recitation_coran/normalize.py ;
// test_parite_moteur_js.py verifie la parite sur l'ensemble du corpus.
const { normalize, tokenize } = await import(
  new URL("_shared/normalize.mjs", RACINE)
);

describe("normalisation du rasm uthmani", () => {
  const HAMZA_SOUSCRITE = "\u0655";
  const HAMZA_SUSCRITE = "\u0654";
  const ESPACE_FINE = "\u2009";

  it("assimile la hamza combinante sur support yaa a la forme precomposee", () => {
    const decompose = "\u0627\u0645\u0631\u0650\u064A" + HAMZA_SOUSCRITE;
    const precompose = "\u0627\u0645\u0631\u0650\u0626";
    assert.equal(normalize(decompose), "\u0627\u0645\u0631\u0621");
    assert.equal(normalize(decompose), normalize(precompose));
  });

  it("assimile la hamza combinante sur support waw a la forme precomposee", () => {
    assert.equal(
      normalize("\u0644\u0624\u0644\u0648" + HAMZA_SOUSCRITE),
      normalize("\u0644\u0624\u0644\u0624"),
    );
  });

  it("garde la hamza combinante posee sur un tatweel", () => {
    assert.equal(
      normalize("\u064A\u0633\u0640" + HAMZA_SUSCRITE + "\u0644"),
      "\u064A\u0633\u0621\u0644",
    );
  });

  it("fait converger le rasm uthmani et l'orthographe moderne", () => {
    assert.equal(
      normalize("\u0621\u0627\u0645\u0646\u0648\u0627"),
      normalize("\u0622\u0645\u0646\u0648\u0627"),
    );
    assert.equal(
      normalize("\u0627\u0644\u0642\u0631\u0621\u0627\u0646"),
      normalize("\u0627\u0644\u0642\u0631\u0622\u0646"),
    );
  });

  it("ne coupe pas un mot sur une espace fine", () => {
    assert.deepEqual(
      tokenize("\u0641\u0627\u062F\u0631" + ESPACE_FINE + "\u062A\u0645"),
      ["\u0641\u0627\u062F\u0631\u062A\u0645"],
    );
  });
});
