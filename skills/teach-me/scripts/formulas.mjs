#!/usr/bin/env node
// Prerenderiza fórmulas LaTeX a HTML estático con KaTeX para usarlas en una
// composición de Hyperframes (sin red ni JS en el render).
//
// Uso:
//   node formulas.mjs <composition-dir> <formulas.json | guion.json>
//
// formulas.json: { "id": "LaTeX", ... }  o  { "id": { "tex": "...", "display": true } }
//
// Escribe:
//   <composition-dir>/assets/katex/katex.min.css  (+ fonts/)
//   <composition-dir>/assets/katex/formulas.json  { id: "<span class=katex>…</span>" }
//
// En cada escena que use fórmulas: <link rel="stylesheet" href="assets/katex/katex.min.css">
// dentro del <template>, y pegá el HTML de la fórmula en el elemento que la muestra.
// Para animar término por término, envolvé partes con \htmlId{nombre}{...}
// (se habilita trust para \htmlId y \htmlClass).

import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const [compDir, archivo] = process.argv.slice(2);
if (!compDir || !archivo) {
  console.error("Uso: node formulas.mjs <composition-dir> <formulas.json>");
  process.exit(2);
}

function cargarKatex() {
  const intentos = [process.cwd(), path.join(os.homedir(), ".cache", "teach-me")];
  for (const base of intentos) {
    try {
      const req = createRequire(path.join(base, "noop.js"));
      return { katex: req("katex"), dir: path.dirname(req.resolve("katex/package.json")) };
    } catch {}
  }
  const cache = path.join(os.homedir(), ".cache", "teach-me");
  fs.mkdirSync(cache, { recursive: true });
  console.error(`Instalando katex en ${cache} (una sola vez)…`);
  execFileSync("npm", ["install", "--silent", "--no-audit", "--no-fund", "--prefix", cache, "katex@0.16"], {
    stdio: "inherit",
  });
  const req = createRequire(path.join(cache, "noop.js"));
  return { katex: req("katex"), dir: path.dirname(req.resolve("katex/package.json")) };
}

const { katex, dir } = cargarKatex();
let entrada = JSON.parse(fs.readFileSync(archivo, "utf8"));
// Acepta también un guion.json: junta los campos "formulas" de todas sus escenas.
if (Array.isArray(entrada.escenas)) {
  const junt = {};
  for (const e of entrada.escenas) Object.assign(junt, e.formulas || {});
  entrada = junt;
}
const destino = path.join(compDir, "assets", "katex");
fs.mkdirSync(path.join(destino, "fonts"), { recursive: true });
fs.copyFileSync(path.join(dir, "dist", "katex.min.css"), path.join(destino, "katex.min.css"));
for (const f of fs.readdirSync(path.join(dir, "dist", "fonts"))) {
  if (f.endsWith(".woff2")) fs.copyFileSync(path.join(dir, "dist", "fonts", f), path.join(destino, "fonts", f));
}
// dejar solo woff2 en el CSS para que no busque archivos que no copiamos
const cssPath = path.join(destino, "katex.min.css");
fs.writeFileSync(
  cssPath,
  fs
    .readFileSync(cssPath, "utf8")
    .replace(/,url\(fonts\/[^)]+\.woff\) format\("woff"\)/g, "")
    .replace(/,url\(fonts\/[^)]+\.ttf\) format\("truetype"\)/g, ""),
);

const salida = {};
let errores = 0;
for (const [id, v] of Object.entries(entrada)) {
  const tex = typeof v === "string" ? v : v.tex;
  const display = typeof v === "string" ? true : v.display !== false;
  try {
    salida[id] = katex.renderToString(tex, {
      displayMode: display,
      output: "html",
      throwOnError: true,
      trust: (ctx) => ctx.command === "\\htmlId" || ctx.command === "\\htmlClass",
      strict: "ignore",
    });
  } catch (e) {
    errores++;
    console.error(`ERROR en ${id}: ${e.message}`);
  }
}
fs.writeFileSync(path.join(destino, "formulas.json"), JSON.stringify(salida, null, 2));
console.log(`${Object.keys(salida).length} fórmulas → ${path.join(destino, "formulas.json")}`);
process.exit(errores ? 1 : 0);
