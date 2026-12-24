/* Español (seseo latino) → fonemas IPA del vocabulario de Kokoro. Código propio: el español se lee por reglas, sin diccionario. */
const V = "aeiouáéíóúü", STRONG = "aeoáéó", ACUTE = { á: "a", é: "e", í: "i", ó: "o", ú: "u" };
/* Palabras átonas: se apoyan en la siguiente y no llevan acento propio. */
const WEAK = new Set("a al ante aunque bajo como con cuando de del desde donde e el en entre hacia hasta la las le les lo los me mi mis ni nos o os para pero por porque pues que se según si sin sino sobre su sus tan te tras tu tus u un y".split(" "));
const ODD = { méxico: "méjico", mexicano: "mejicano", mexicana: "mejicana", mexicanos: "mejicanos", mexicanas: "mejicanas", texas: "tejas", oaxaca: "oajaca", ximena: "jimena" };

const UNIT = "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve".split(" ");
const TENS = ",,,treinta,cuarenta,cincuenta,sesenta,setenta,ochenta,noventa".split(","), HUND = ",ciento,doscientos,trescientos,cuatrocientos,quinientos,seiscientos,setecientos,ochocientos,novecientos".split(",");
export function number(n) {
  if (n < 30) return UNIT[n];
  if (n < 100) return TENS[Math.floor(n / 10)] + (n % 10 ? " y " + UNIT[n % 10] : "");
  if (n === 100) return "cien";
  if (n < 1000) return HUND[Math.floor(n / 100)] + (n % 100 ? " " + number(n % 100) : "");
  const cut = (s) => s.replace(/veintiuno$/, "veintiún").replace(/uno$/, "un");
  if (n < 1e6) { const k = Math.floor(n / 1000); return (k === 1 ? "mil" : cut(number(k)) + " mil") + (n % 1000 ? " " + number(n % 1000) : ""); }
  const m = Math.floor(n / 1e6); return (m === 1 ? "un millón" : cut(number(m)) + " millones") + (n % 1e6 ? " " + number(n % 1e6) : "");
}
const SHORT = [["dra.", "doctora"], ["dr.", "doctor"], ["sra.", "señora"], ["sr.", "señor"], ["srta.", "señorita"], ["ud.", "usted"], ["uds.", "ustedes"], ["etc.", "etcétera"], ["p. ej.", "por ejemplo"], ["aprox.", "aproximadamente"], ["núm.", "número"]];
const UNITS = { "µm": "micras", mm: "milímetros", cm: "centímetros", km: "kilómetros", mg: "miligramos", kg: "kilogramos", ml: "mililitros", "°c": "grados", "%": "por ciento", "€": "euros" };
const LETTER = { b: "be", c: "ce", d: "de", f: "efe", g: "ge", h: "hache", j: "jota", k: "ca", l: "ele", m: "eme", n: "ene", p: "pe", q: "cu", r: "erre", s: "ese", t: "te", v: "uve", w: "uve doble", x: "equis", y: "ye", z: "ceta", a: "a", e: "e", i: "i", o: "o", u: "u", ñ: "eñe" };
export function normalize(text) {
  let t = " " + text.normalize("NFC").replace(/μ/g, "µ").replace(/\s+/g, " ") + " ";
  // siglas sin vocales pronunciables o de dos y tres letras: ADN, ATP, ECG. Un texto escrito todo en mayúsculas no son siglas.
  if (/\p{Ll}/u.test(t)) t = t.replace(/(?<!\p{L})\p{Lu}{2,4}(?!\p{L})/gu, (w) => (!/^(?:[^AEIOUÁÉÍÓÚ]?[AEIOUÁÉÍÓÚ][^AEIOUÁÉÍÓÚ]?)+$/.test(w) || ["ADN", "ARN", "ATP", "UCI", "OMS", "IRM", "IA"].includes(w) ? [...w.toLowerCase()].map((c) => LETTER[c] || c).join(" ") : w));
  t = t.toLowerCase();
  for (const [a, b] of SHORT) t = t.replaceAll(" " + a, " " + b);
  t = t.replace(/(\d)\.(?=\d{3}(?!\d))/g, "$1").replace(/(\d)\s?(µm|mm|cm|km|mg|kg|ml|°c|%|€)(?!\p{L})/gu, (_, d, u) => d + " " + UNITS[u]).replace(/(\d)\s?[–-]\s?(?=\d)/g, "$1 a ");
  t = t.replace(/(\d{1,2}):(\d{2})(?!\d)/g, (_, h, m) => number(+h) + (+m ? " y " + number(+m) : "")).replace(/(\d+)[.,](\d+)/g, (_, a, b) => a + " coma " + (b[0] === "0" ? [...b].join(" ") : b));
  t = t.replace(/\d+( \p{L}+s(?!\p{L}))?/gu, (all, noun = "") => { const d = all.slice(0, all.length - noun.length), w = d.length > 9 ? [...d].map((x) => UNIT[+x]).join(" ") : number(+d); return (noun ? w.replace(/veintiuno$/, "veintiún").replace(/uno$/, "un") : w) + noun; }); // 21 años: «veintiún»
  return t.replace(/&/g, " y ").replace(/\+/g, " más ").replace(/=/g, " igual a ").replace(/\s+/g, " ").trim();
}

/** Palabra → { ph: [fonema…], nuclei: [índices de vocal nuclear], stress } */
function word(w0) {
  const w = (ODD[w0] || w0).replace(/ü/g, "ü"), p = [], syl = []; let acute = -1;
  const at = (i) => w[i] || "", vow = (c) => c !== "" && V.includes(c), front = (c) => c !== "" && "eiéí".includes(c);
  const push = (...x) => p.push(...x);
  for (let i = 0; i < w.length; i++) {
    const c = at(i), n = at(i + 1), b = at(i - 1);
    if (vow(c)) {
      const base = ACUTE[c] || (c === "ü" ? "u" : c), glide = c === "i" || c === "u" || c === "ü";
      if (glide && vow(n) && !(c === n) && !(vow(b) && !STRONG.includes(n))) { // semiconsonante: tierra, agua
        if (c === "i" && (i === 0 || (i === 1 && b === "h"))) push("ʝ"); else { const cluster = "ɾl".includes(p.at(-1) || "-") && "pbtdkɡf".includes(p.at(-2) || "-"); push(c === "i" ? (cluster ? "i" : "j") : cluster ? "u" : "w"); } continue;
      }
      if (glide && vow(b) && b !== c && !(b === "í" || b === "ú") && p.length && syl.at(-1) === p.length - 1) { push(c === "i" ? "ɪ" : "ʊ"); continue; } // semivocal: aire, causa
      if (c in ACUTE) acute = syl.length;
      syl.push(p.length); push(base); continue;
    }
    switch (c) {
      case "b": case "v": push("b"); break;
      case "c": if (n === "h") { push("t", "ʃ"); i++; } else push(front(n) ? (b === "s" ? "" : "s") : "k"); break;
      case "ç": case "z": push("s"); break;
      case "d": push("d"); break;
      case "g": if (n === "u" && front(at(i + 2))) { push("ɡ"); i++; } else push(front(n) ? "x" : "ɡ"); break;
      case "h": break;
      case "j": push("x"); break;
      case "l": if (n === "l") { push("ʝ"); i++; } else push("l"); break;
      case "ñ": push("ɲ"); break;
      case "q": push("k"); if (n === "u") i++; break;
      case "r": if (n === "r") { push("r"); i++; } else push(i === 0 || "nls".includes(b) ? "r" : "ɾ"); break;
      case "s": if (n === "h") { push("ʃ"); i++; } else push("s"); break;
      case "p": if (n === "h") { push("f"); i++; } else if (!(i === 0 && n === "s")) push("p"); break;
      case "x": if (i) push("k"); push("s"); break;
      case "y": push(vow(n) ? "ʝ" : vow(b) ? (b === "u" ? "j" : "ɪ") : "i"); if (!vow(n) && !vow(b)) syl.push(p.length - 1); break;
      default: if ("fkmntw".includes(c)) push(c);
    }
  }
  const ph = []; const map = p.map((x) => (x ? ph.push(x) - 1 : -1)), nuclei = syl.map((k) => map[k]), last = w.at(-1) || "";
  const stress = acute >= 0 ? acute : nuclei.length > 1 && (vow(last) || last === "n" || last === "s") ? nuclei.length - 2 : nuclei.length - 1;
  return { ph, nuclei, stress };
}

/** Texto → cadena de fonemas con acentos y puntuación, como la espera el modelo. */
export function phonemes(text) {
  const parts = normalize(text).match(/[\p{L}\p{M}]+|[.,;:!?…—()"“”]+|[-–]/gu) || []; let out = "", prev = ""; // prev: último sonido, para suavizar b d g entre palabras
  for (const t of parts) {
    if (!/\p{L}/u.test(t)) { const q = t.replace(/\.{2,}/g, "…").replace(/[-–]/g, ""); if (q && out) { out = out.trimEnd() + q[0] + " "; prev = ""; } continue; }
    const { ph, nuclei, stress } = word(t);
    if (!ph.length) continue;
    const tonic = !(WEAK.has(t)) && stress >= 0 ? nuclei[stress] : -1;
    ph.forEach((x, i) => {
      const before = i ? ph[i - 1] : prev, next = ph[i + 1] || "";
      let y = x;
      if ("bdɡ".includes(x)) { const hard = before === "" || !next || (x !== "d" && !"aeiouɾljwɪʊ".includes(next)) || "nmŋɲ".includes(before) || (x === "d" && before === "l"); if (!hard) y = { b: "β", d: "ð", ɡ: "ɣ" }[x]; }
      else if (x === "n" && "ɡx".includes(next) && next) y = "ŋ";
      else if (x === "n" && "bp".includes(next) && next) y = "m";
      if (i === tonic) { let k = out.length; if (/[jw]/.test(out.at(-1)) && i) k--; out = out.slice(0, k) + out.slice(k) + "ˈ"; }
      out += y;
    });
    prev = ph.at(-1); out += " ";
  }
  return out.trim();
}
