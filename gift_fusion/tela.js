// Roda um site ou app web num navegador de verdade, como uma pessoa usaria.
// Entra pela entrada padrao: {logica, html, testes, cenas, pular, vazias}. Sai um JSON.
// O codigo gerado so roda dentro do navegador, sem internet e sem acesso ao computador.
const { chromium } = (() => {
  for (const nome of ["playwright-core", "playwright"]) { try { return require(nome); } catch (e) { /* tenta o proximo */ } }
  console.log(JSON.stringify({ semNavegador: "falta o playwright-core" })); process.exit(0);
})();
const fs = require("fs");
const ORIGEM = "http://app.teste/";
const HOJE = new Date("2026-03-10T12:00:00");
const ESTRAGADO = "{estragado";
const TEMPO = 1500;
// arquivos pequenos e verdadeiros para as cenas que escolhem foto, musica ou texto
const PNG = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==", "base64");
const SOM = (() => { const n = 8000, b = Buffer.alloc(44 + n, 128); b.write("RIFF", 0); b.writeUInt32LE(36 + n, 4); b.write("WAVEfmt ", 8); b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(8000, 24); b.writeUInt32LE(8000, 28); b.writeUInt16LE(1, 32); b.writeUInt16LE(8, 34); b.write("data", 36); b.writeUInt32LE(n, 40); return b; })();
function arquivoDe(nome) {
  const ext = String(nome).toLowerCase().split(".").pop();
  if (["png", "jpg", "jpeg", "webp", "gif"].includes(ext)) return { name: nome, mimeType: ext === "png" ? "image/png" : "image/jpeg", buffer: PNG };
  if (["mp3", "wav", "m4a", "ogg", "aac", "flac"].includes(ext)) return { name: nome, mimeType: ext === "wav" ? "audio/wav" : "audio/mpeg", buffer: SOM };
  return { name: nome, mimeType: ext === "pdf" ? "application/pdf" : ext === "json" ? "application/json" : "text/plain", buffer: Buffer.from(ext === "json" ? "{}" : "texto de teste") };
}

const ARREIO = `
window.__casos = []; window.__resultado = {};
function teste(nome, f) { window.__casos.push([String(nome), f]); }
function __txt(v) { try { return JSON.stringify(v) + ""; } catch (e) { return String(v); } }
function __igual(a, b) {
  if (Object.is(a, b)) return true;
  if (typeof a !== "object" || typeof b !== "object" || !a || !b || Array.isArray(a) !== Array.isArray(b)) return false;
  const k = Object.keys(a), l = Object.keys(b);
  return k.length === l.length && k.every((x) => Object.prototype.hasOwnProperty.call(b, x) && __igual(a[x], b[x]));
}
function igual(veio, esperado) { if (!__igual(veio, esperado)) throw new Error("esperava " + __txt(esperado) + ", veio " + __txt(veio)); }
function verdade(v) { if (!v) throw new Error("esperava verdadeiro, veio " + __txt(v)); }
function lanca(f, trecho) {
  let e = null; try { f(); } catch (x) { e = x; }
  if (!e) throw new Error("devia recusar com erro e aceitou");
  if (trecho && !String(e.message || e).includes(trecho)) throw new Error("esperava erro com '" + trecho + "', veio '" + (e.message || e) + "'");
}`;

async function main() {
  const p = JSON.parse(fs.readFileSync(0, "utf8"));
  const pular = new Set(p.pular || []);
  const opcoes = process.env.GIFT_FUSION_CHROME ? { executablePath: process.env.GIFT_FUSION_CHROME } : { channel: "chrome" };
  let navegador;
  try { navegador = await chromium.launch(opcoes); } catch (e) {
    console.log(JSON.stringify({ semNavegador: String(e.message).slice(0, 200) })); return;
  }
  const r = { total: 0, falhas: {}, defeito: "" };
  const vazias = "\n;" + (p.vazias || []).map((n) => `try { window[${JSON.stringify(n)}] = () => undefined; } catch (e) {}`).join("");

  async function abrir(html) {
    const ctx = await navegador.newContext({ viewport: { width: 375, height: 740 }, locale: "pt-BR", timezoneId: "America/Sao_Paulo", serviceWorkers: "block" });
    const erros = [], fora = [];
    await ctx.route("**/*", (rota) => {
      const url = rota.request().url();
      if (url === ORIGEM) return rota.fulfill({ contentType: "text/html; charset=utf-8", body: html });
      if (url === ORIGEM + "logica.js") return rota.fulfill({ contentType: "text/javascript; charset=utf-8", body: p.logica + vazias });
      if (url === ORIGEM + "favicon.ico") return rota.fulfill({ status: 204, body: "" });
      if (!rota.request().isNavigationRequest()) fora.push(url);
      return rota.abort();
    });
    const pag = await ctx.newPage();
    pag.setDefaultTimeout(TEMPO);
    pag.on("pageerror", (e) => erros.push(String(e.stack || e).slice(0, 500)));
    pag.on("dialog", (d) => d.accept().catch(() => {}));
    ctx.on("page", (outra) => { if (outra !== pag) outra.close().catch(() => {}); });
    await pag.clock.setFixedTime(HOJE);
    await pag.goto(ORIGEM, { waitUntil: "load", timeout: 8000 });
    return { ctx, pag, erros, fora };
  }
  const exato = (t) => new RegExp("^\\s*" + String(t).replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\s*[*:]?\\s*$", "i");
  const visivel = async (loc) => { const n = await loc.count(); for (let i = 0; i < n; i++) if (await loc.nth(i).isVisible()) return loc.nth(i); return null; };
  const limpo = (t) => t.replace(/\s+/g, " ").toLowerCase();
  // o texto que a pessoa ve, inclusive o que esta escrito nos campos fora de edicao nao conta
  const naTela = async (pag) => limpo(await pag.evaluate(() => document.body.innerText));
  const espere = async (f) => { const fim = Date.now() + TEMPO; for (;;) { const v = await f(); if (v || Date.now() > fim) return v; await new Promise((ok) => setTimeout(ok, 60)); } };

  async function escopo(pag, passo) {
    if (!passo.na_linha) return pag;
    const linha = await espere(() => visivel(pag.locator("li, tr").filter({ hasText: passo.na_linha })));
    if (!linha) throw new Error(`nenhum item de lista (li ou tr) mostra "${passo.na_linha}"`);
    return linha;
  }
  async function passo(pag, s) {
    const onde = await escopo(pag, s);
    if (s.acao === "preencher" || s.acao === "escolher" || s.acao === "marcar") {
      const campo = await espere(() => visivel(onde.getByLabel(exato(s.campo)))) || await visivel(onde.getByLabel(s.campo));
      if (!campo) throw new Error(`nao ha campo visivel com o rotulo "${s.campo}"`);
      const tipo = await campo.evaluate((e) => e.tagName === "SELECT" ? "select" : e.type);
      if (tipo === "select") return campo.selectOption({ label: String(s.valor) });
      if (tipo === "checkbox" || tipo === "radio") return campo.check();
      let valor = String(s.valor);
      const d = valor.match(/^(\d\d)\/(\d\d)\/(\d{4})$/);
      if (tipo === "date" && d) valor = `${d[3]}-${d[2]}-${d[1]}`;
      if (tipo === "number") valor = valor.replace(",", ".");
      return campo.fill(valor);
    }
    if (s.acao === "anexar") {
      let campo = onde.getByLabel(exato(s.campo));
      if (!(await campo.count())) campo = onde.getByLabel(s.campo);
      if (!(await campo.count())) throw new Error(`nao ha campo de arquivo com o rotulo "${s.campo}"`);
      return campo.first().setInputFiles([].concat(s.arquivos).map(arquivoDe));
    }
    if (s.acao === "clicar") {
      const achar = async (nome) => { for (const papel of ["button", "tab", "link", "menuitem"]) { const b = await visivel(onde.getByRole(papel, { name: nome })); if (b) return b; } return null; };
      const b = await espere(() => achar(exato(s.botao))) || await achar(s.botao);
      if (!b) throw new Error(`nao ha botao visivel "${s.botao}"`);
      return b.click();
    }
    if (s.acao === "ver") {
      const ler = async () => limpo(s.na_linha ? await onde.innerText() : await pag.evaluate(() => document.body.innerText)).includes(limpo(String(s.texto)));
      if (!(await espere(ler))) throw new Error(`devia aparecer "${s.texto}"` + (s.na_linha ? ` no item "${s.na_linha}"` : ""));
      return;
    }
    if (s.acao === "nao_ver") {
      if (!(await espere(async () => !(await naTela(pag)).includes(limpo(String(s.texto)))))) throw new Error(`nao devia aparecer "${s.texto}"`);
      return;
    }
    if (s.acao === "link") {
      const l = await espere(() => visivel(onde.getByRole("link", { name: s.nome })));
      if (!l) throw new Error(`nao ha link visivel "${s.nome}"`);
      const href = decodeURIComponent(await l.getAttribute("href") || "");
      if (!href.includes(s.contem)) throw new Error(`o link "${s.nome}" devia conter "${s.contem}", leva a "${href}"`);
      return;
    }
    if (s.acao === "recarregar") return pag.reload({ waitUntil: "load" });
    throw new Error("acao desconhecida: " + s.acao);
  }

  async function mexer(pag, texto) {
    const campos = await pag.locator("input:visible, textarea:visible, select:visible").all();
    for (const c of campos.slice(0, 25)) {
      try {
        const t = await c.evaluate((e) => e.tagName === "SELECT" ? "select" : e.type);
        if (t === "select") await c.selectOption({ index: 1 }, { timeout: 200 });
        else if (t === "checkbox" || t === "radio") await c.check({ timeout: 200 });
        else if (t === "file") await c.setInputFiles([arquivoDe(/image/.test(await c.getAttribute("accept") || "") ? "a.png" : "a.mp3")].concat([]));
        else await c.fill(t === "date" ? "2026-03-12" : t === "time" ? "10:00" : t === "month" ? "2026-03" : t === "number" || t === "range" ? "3" : t === "email" ? "ana@exemplo.com" : t === "tel" ? "31999990000" : texto, { timeout: 200 });
      } catch (e) { /* campo que nao aceita segue */ }
    }
    const botoes = pag.locator("button:visible").filter({ hasNotText: /estragad/i });
    const n = Math.min(await botoes.count(), 25);
    for (let i = 0; i < n; i++) { try { await botoes.nth(i).click({ timeout: 250 }); } catch (e) { /* sumiu */ } }
  }

  // 1. logica, dentro do navegador
  {
    const { ctx, pag } = await abrir("<!doctype html><meta charset=utf-8><body></body>");
    try {
      await pag.addScriptTag({ content: p.logica + vazias });
      await pag.addScriptTag({ content: ARREIO });
      const erro = await pag.evaluate((t) => { try { (0, eval)(t); return ""; } catch (e) { return String(e); } }, p.testes);
      if (erro) r.falhas["(arquivo de testes)"] = erro;
      const nomes = await pag.evaluate(() => window.__casos.map((c) => c[0]));
      for (let i = 0; i < nomes.length; i++) {
        if (pular.has(nomes[i])) continue;
        r.total++;
        const falha = await Promise.race([
          pag.evaluate(async (n) => { try { await window.__casos[n][1](); return ""; } catch (e) { return String((e && e.message) || e) || "falhou"; } }, i),
          new Promise((ok) => setTimeout(() => ok("nao terminou em 5 segundos"), 5000))]);
        if (falha) r.falhas[nomes[i]] = falha.slice(0, 700);
        if (falha.startsWith("nao terminou")) break;
      }
    } catch (e) { r.falhas["(logica.js)"] = String(e.message || e).slice(0, 700); }
    await ctx.close();
  }
  // 2. cenas: a pessoa usando a tela
  for (const cena of p.cenas) {
    if (pular.has(cena.nome)) continue;
    r.total++;
    const { ctx, pag, erros } = await abrir(p.html);
    let n = 0;
    try {
      for (const s of cena.passos) { n++; await passo(pag, s); }
      if (erros.length) throw new Error("erro no codigo da pagina: " + erros[0]);
    } catch (e) {
      const tela = await pag.evaluate(() => document.body.innerText).catch(() => "");
      r.falhas[cena.nome] = `passo ${n} ${JSON.stringify(cena.passos[n - 1])}: ${String(e.message || e).slice(0, 400)}` +
        (erros.length ? "\nerro no codigo da pagina: " + erros[0] : "") + "\nna tela estava: " + tela.replace(/\s+/g, " ").slice(0, 700);
    }
    await ctx.close();
  }
  // 3. o que todo app precisa aguentar
  if (!(p.vazias || []).length) {
    const { ctx, pag, erros, fora } = await abrir(p.html);
    try {
      const largura = () => pag.evaluate(() => document.documentElement.scrollWidth);
      const semRotulo = await pag.evaluate(() => [...document.querySelectorAll("input:not([type=hidden]), select, textarea")]
        .filter((e) => !(e.labels && e.labels.length) && !e.getAttribute("aria-label") && !e.getAttribute("aria-labelledby")).map((e) => e.outerHTML.slice(0, 120)));
      if (!(await naTela(pag)).trim()) r.defeito = "a pagina abre em branco";
      else if (erros.length) r.defeito = "erro ao abrir: " + erros[0];
      else if (await largura() > 376) r.defeito = "no celular (375 px de largura) a pagina passa da tela: tem " + (await largura()) + " px";
      else if (semRotulo.length) r.defeito = "campo sem rotulo (label): " + semRotulo.join(" ");
      else {
        await mexer(pag, ""); await mexer(pag, "Ana"); await mexer(pag, "<b>x</b> \"'& muito comprido " + "x".repeat(60));
        if (erros.length) r.defeito = "ao usar os botoes a pagina quebrou: " + erros[0];
        else if (await largura() > 376) r.defeito = "com texto comprido, no celular a pagina passa da tela: tem " + (await largura()) + " px";
        else if (await pag.evaluate(() => [...document.querySelectorAll("b")].some((e) => e.textContent === "x"))) r.defeito = "texto digitado pela pessoa virou HTML na pagina; use textContent";
      }
      if (!r.defeito) {
        const chaves = await pag.evaluate((ruim) => { const k = Object.keys(localStorage); k.forEach((c) => localStorage.setItem(c, ruim)); return k; }, ESTRAGADO);
        if (chaves.length) {
          await pag.reload({ waitUntil: "load" }); await mexer(pag, "Ana");
          const mudou = await pag.evaluate(([k, ruim]) => k.filter((c) => localStorage.getItem(c) !== ruim), [chaves, ESTRAGADO]);
          if (erros.length) r.defeito = "com os dados guardados estragados a pagina quebrou em vez de avisar: " + erros[0];
          else if (mudou.length) r.defeito = "com os dados guardados estragados, a pagina gravou por cima deles; precisa avisar e nao gravar";
        }
      }
      if (!r.defeito && fora.length) r.defeito = "a pagina pede arquivo de fora e nao funcionaria sem internet: " + fora[0];
    } catch (e) { r.defeito = r.defeito || "a pagina parou de responder: " + String(e.message || e).slice(0, 300); }
    if (p.foto) await pag.screenshot({ path: p.foto, fullPage: true }).catch(() => {});
    await ctx.close();
  }
  await navegador.close();
  console.log(JSON.stringify(r));
}
main().then(() => process.exit(0), (e) => { console.error(e); process.exit(1); });
