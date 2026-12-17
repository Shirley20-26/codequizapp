// Mismo filtro que app/filtros.py (las reglas vienen de filtros_datos.json, generado por herramientas/exportar_filtros.py)
const D = require("./filtros_datos.json");

const LEET = {"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"};
const MALAS = new Set(D.malas);
const TEMAS = Object.entries(D.temas).map(([k, v]) => [k, new RegExp(v)]);
const BIENESTAR = new RegExp(D.bienestar);

function quitarTildes(t) {
  return t.normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
}

function normalizar(texto) {
  const t = quitarTildes(texto.toLowerCase());
  return (t.match(/[a-z0-9@$]+/g) || []).map((p) => (/[a-z]/.test(p) && /[0-9@$]/.test(p)
    ? p.replace(/[0-9@$]/g, (c) => LEET[c]) : p)).join(" ");
}

function variantes(p) {
  return [p, p.replace(/(.)\1{2,}/g, "$1"), p.replace(/(.)\1+/g, "$1")];
}

function tieneMalaPalabra(texto) {
  const crudo = new Set(texto.toLowerCase().match(/[\wñ]+/g) || []);
  if (D.crudas.some((c) => crudo.has(c))) return true;
  const norm = " " + normalizar(texto) + " ";
  if (D.frases.some((f) => norm.includes(" " + f + " "))) return true;
  return norm.trim().split(" ").some((p) => variantes(p).some((v) => MALAS.has(v)));
}

function revisarMensaje(texto, etapa) {
  if (BIENESTAR.test(normalizar(texto))) return ["bienestar", null];
  if (tieneMalaPalabra(texto)) return ["lenguaje", null];
  if (etapa === "escuela" || etapa === "colegio") {
    const n = normalizar(texto);
    for (const [cat, re] of TEMAS) if (re.test(n)) return ["tema", cat];
  }
  return ["ok", null];
}

module.exports = {revisarMensaje, normalizar};
