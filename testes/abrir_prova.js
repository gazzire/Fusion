// Abre a pagina de prova da skill da Muse e devolve o que ela mostrou. "fechado" imita um endereco que nao guarda dados.
const { chromium } = (() => { for (const n of ["playwright-core", "playwright"]) { try { return require(n); } catch (e) { /* proximo */ } } })();
const fs = require("fs");
(async () => {
  const c = process.env.GIFT_FUSION_CHROME, b = await chromium.launch(c ? { executablePath: c } : { channel: "chrome" });
  const p = await b.newPage({ viewport: { width: 412, height: 900 } });
  if (process.argv[3] === "fechado") {
    const corpo = fs.readFileSync(process.argv[2], "utf8");
    await p.route("http://fechado.teste/", (r) => r.fulfill({ contentType: "text/html; charset=utf-8", headers: { "Content-Security-Policy": "sandbox allow-scripts" }, body: corpo }));
    await p.goto("http://fechado.teste/");
  } else await p.goto("file://" + process.argv[2]);
  await p.waitForSelector("#fim:not([hidden])", { timeout: 60000 });
  console.log(JSON.stringify({ estado: await p.textContent("#estado"), detalhe: await p.textContent("#detalhe"), codigo: await p.inputValue("#codigo") }));
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
