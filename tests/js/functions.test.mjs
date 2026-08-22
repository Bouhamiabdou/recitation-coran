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
  it("liste les sourates du corpus", async () => {
    const corps = await (await surahs(new Request("https://exemple.test/surahs"))).json();
    assert.deepEqual(corps.surahs.map((s) => s.number), [1, 103, 108, 110, 112, 113, 114]);
  });

  it("retourne le texte d'un passage", async () => {
    const reponse = await surahs(new Request("https://exemple.test/surahs/112?start=1&end=2"));
    const corps = await reponse.json();
    assert.equal(reponse.status, 200);
    assert.deepEqual(corps.ayat.map((a) => a.number), [1, 2]);
  });

  it("repond 404 pour une sourate absente", async () => {
    const reponse = await surahs(new Request("https://exemple.test/surahs/2"));
    assert.equal(reponse.status, 404);
    assert.match((await reponse.json()).detail, /absente du corpus/);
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

  it("repond 404 pour une sourate absente", async () => {
    env.set("RECITATION_API_KEY", "cle-test");
    const reponse = await check(requeteCheck({ surah: "2" }));
    assert.equal(reponse.status, 404);
  });

  it("refuse les methodes autres que POST", async () => {
    const reponse = await check(new Request("https://exemple.test/check"));
    assert.equal(reponse.status, 405);
  });
});
