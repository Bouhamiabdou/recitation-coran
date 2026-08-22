// Port du coeur de difflib.SequenceMatcher (CPython), sans junk ni autojunk,
// afin que l'alignement JavaScript soit identique a celui de la version Python.

function buildB2J(b) {
  const b2j = new Map();
  b.forEach((element, index) => {
    const indices = b2j.get(element);
    if (indices) indices.push(index);
    else b2j.set(element, [index]);
  });
  return b2j;
}

function findLongestMatch(a, b, b2j, alo, ahi, blo, bhi) {
  let besti = alo;
  let bestj = blo;
  let bestsize = 0;
  let j2len = new Map();

  for (let i = alo; i < ahi; i += 1) {
    const newj2len = new Map();
    for (const j of b2j.get(a[i]) ?? []) {
      if (j < blo) continue;
      if (j >= bhi) break;
      const k = (j2len.get(j - 1) ?? 0) + 1;
      newj2len.set(j, k);
      if (k > bestsize) {
        besti = i - k + 1;
        bestj = j - k + 1;
        bestsize = k;
      }
    }
    j2len = newj2len;
  }

  // Etendre le bloc aux elements identiques adjacents (difflib fait de meme
  // pour privilegier le plus long bloc "naturel").
  while (besti > alo && bestj > blo && a[besti - 1] === b[bestj - 1]) {
    besti -= 1;
    bestj -= 1;
    bestsize += 1;
  }
  while (besti + bestsize < ahi && bestj + bestsize < bhi
         && a[besti + bestsize] === b[bestj + bestsize]) {
    bestsize += 1;
  }

  return [besti, bestj, bestsize];
}

function getMatchingBlocks(a, b) {
  const b2j = buildB2J(b);
  const queue = [[0, a.length, 0, b.length]];
  const blocs = [];

  while (queue.length) {
    const [alo, ahi, blo, bhi] = queue.pop();
    const [i, j, k] = findLongestMatch(a, b, b2j, alo, ahi, blo, bhi);
    if (!k) continue;
    blocs.push([i, j, k]);
    if (alo < i && blo < j) queue.push([alo, i, blo, j]);
    if (i + k < ahi && j + k < bhi) queue.push([i + k, ahi, j + k, bhi]);
  }

  blocs.sort((x, y) => x[0] - y[0] || x[1] - y[1] || x[2] - y[2]);

  // Fusionner les blocs adjacents, puis ajouter la sentinelle finale.
  const fusionnes = [];
  let [i1, j1, k1] = [0, 0, 0];
  for (const [i2, j2, k2] of blocs) {
    if (i1 + k1 === i2 && j1 + k1 === j2) {
      k1 += k2;
    } else {
      if (k1) fusionnes.push([i1, j1, k1]);
      [i1, j1, k1] = [i2, j2, k2];
    }
  }
  if (k1) fusionnes.push([i1, j1, k1]);
  fusionnes.push([a.length, b.length, 0]);
  return fusionnes;
}

export function getOpcodes(a, b) {
  let i = 0;
  let j = 0;
  const opcodes = [];

  for (const [ai, bj, size] of getMatchingBlocks(a, b)) {
    let tag = "";
    if (i < ai && j < bj) tag = "replace";
    else if (i < ai) tag = "delete";
    else if (j < bj) tag = "insert";
    if (tag) opcodes.push([tag, i, ai, j, bj]);
    i = ai + size;
    j = bj + size;
    if (size) opcodes.push(["equal", ai, i, bj, j]);
  }

  return opcodes;
}
