// Pagina de prova da Gift FUSION. Usa o app como uma pessoa usaria, dentro do proprio navegador.
// Nao precisa de Chrome instalado nem de biblioteca. O app roda num quadro separado, com
// armazenamento de mentira e data fixa, e so conversa com esta pagina por mensagens.
(function () {
  "use strict";
  var DADOS = window.FUSION_DADOS, TEMPO = 1500, ESTRAGADO = "{estragado";

  // ------------------------------------------------ roda dentro do quadro do app, antes do codigo do app
  function noQuadro(P) {
    var erros = [], fora = [];
    window.addEventListener("error", function (e) { erros.push(String((e.error && e.error.stack) || e.message).slice(0, 400)); });
    window.addEventListener("unhandledrejection", function (e) { erros.push(String((e.reason && e.reason.message) || e.reason).slice(0, 400)); });
    document.addEventListener("securitypolicyviolation", function (e) { fora.push(e.blockedURI); });
    function caixa(inicio) {
      var d = Object.assign(Object.create(null), inicio), m = {
        getItem: function (k) { return k in d ? d[k] : null; }, setItem: function (k, v) { d[k] = String(v); },
        removeItem: function (k) { delete d[k]; }, clear: function () { Object.keys(d).forEach(function (k) { delete d[k]; }); },
        key: function (i) { var k = Object.keys(d)[i]; return k === undefined ? null : k; } };
      return { dados: d, vista: new Proxy(m, {
        get: function (t, k) { return k === "length" ? Object.keys(d).length : k in t ? t[k] : d[k]; },
        set: function (t, k, v) { d[k] = String(v); return true; }, has: function (t, k) { return k in t || k in d; },
        deleteProperty: function (t, k) { delete d[k]; return true; }, ownKeys: function () { return Object.keys(d); },
        getOwnPropertyDescriptor: function (t, k) { return k in d ? { value: d[k], enumerable: true, configurable: true, writable: true } : undefined; } }) };
    }
    var local = caixa(P.guardado || {}), sessao = caixa({});
    Object.defineProperty(window, "localStorage", { value: local.vista, configurable: true });
    Object.defineProperty(window, "sessionStorage", { value: sessao.vista, configurable: true });
    window.alert = function () {}; window.confirm = function () { return true; }; window.prompt = function () { return ""; };
    window.open = function () { return null; }; window.print = function () {};
    var Real = Date, FIXA = new Real(2026, 2, 10, 12, 0, 0).getTime(), relogio = Real.now.bind(Real);
    function Falsa() { if (!(this instanceof Falsa)) return new Real(FIXA).toString(); return arguments.length ? Reflect.construct(Real, arguments, new.target) : Reflect.construct(Real, [FIXA], new.target); }
    Falsa.prototype = Real.prototype; Falsa.now = function () { return FIXA; }; Falsa.parse = Real.parse; Falsa.UTC = Real.UTC;
    window.Date = Falsa;
    document.addEventListener("click", function (e) { var a = e.target.closest && e.target.closest("a[href]"); if (a && !/^#/.test(a.getAttribute("href"))) e.preventDefault(); }, true);
    document.addEventListener("submit", function (e) { setTimeout(function () { if (!e.defaultPrevented) erros.push("o formulario recarrega a pagina: falta preventDefault"); }, 0); }, true);

    var espera = function (ms) { return new Promise(function (ok) { setTimeout(ok, ms); }); };
    var limpo = function (t) { return String(t || "").replace(/\s+/g, " ").trim().toLowerCase(); };
    var rotulo = function (t) { return limpo(t).replace(/\s*[*:]+\s*$/, ""); };
    var visivel = function (e) {
      if (!e.isConnected || !e.getClientRects().length) return false;
      var s = getComputedStyle(e), r = e.getBoundingClientRect();
      return s.visibility !== "hidden" && s.display !== "none" && r.width > 0 && r.height > 0;
    };
    var tela = function () { return limpo(document.body.innerText); };
    async function ate(f) { var fim = relogio() + P.tempo; for (;;) { var v = f(); if (v || relogio() > fim) return v; await espera(40); } }
    function nomeDe(e) {
      var por = e.getAttribute("aria-labelledby");
      if (por) return por.split(/\s+/).map(function (i) { var x = document.getElementById(i); return x ? x.textContent : ""; }).join(" ");
      if (e.getAttribute("aria-label")) return e.getAttribute("aria-label");
      if (e.labels && e.labels.length) return Array.from(e.labels).map(function (l) {
        var c = l.cloneNode(true); c.querySelectorAll("input,select,textarea").forEach(function (x) { x.remove(); }); return c.textContent; }).join(" ");
      return "";
    }
    function campo(onde, nome, arquivo) {
      var todos = Array.from(onde.querySelectorAll("input,select,textarea")).filter(function (e) { return e.type !== "hidden" && (arquivo ? e.type === "file" : visivel(e)); });
      return todos.find(function (e) { return rotulo(nomeDe(e)) === rotulo(nome); }) || todos.find(function (e) { return limpo(nomeDe(e)).includes(rotulo(nome)); });
    }
    function botao(onde, nome) {
      var todos = Array.from(onde.querySelectorAll("button,[role=button],[role=tab],[role=menuitem],a[href],input[type=submit],input[type=button],summary,label[for]")).filter(visivel);
      var texto = function (e) { return rotulo(e.getAttribute("aria-label") || e.innerText || e.value); };
      var naoRotulo = todos.filter(function (e) { return e.tagName !== "LABEL"; });
      return naoRotulo.find(function (e) { return texto(e) === rotulo(nome); }) || naoRotulo.find(function (e) { return texto(e).includes(rotulo(nome)); }) ||
        todos.find(function (e) { return texto(e) === rotulo(nome) && document.getElementById(e.htmlFor) && document.getElementById(e.htmlFor).type === "file"; });
    }
    function por(e, valor) {
      var dono = e.tagName === "TEXTAREA" ? HTMLTextAreaElement : HTMLInputElement;
      e.focus(); Object.getOwnPropertyDescriptor(dono.prototype, "value").set.call(e, valor);
      e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true })); e.blur();
    }
    function opcao(e, i) { e.selectedIndex = i; e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true })); }
    function arquivoDe(nome) {
      var ext = String(nome).toLowerCase().split(".").pop(), tipo = "text/plain", corpo = "texto de teste";
      if (/^(png|jpe?g|webp|gif)$/.test(ext)) { tipo = ext === "png" ? "image/png" : "image/jpeg"; corpo = Uint8Array.from(atob("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="), function (c) { return c.charCodeAt(0); }); }
      else if (/^(mp3|wav|m4a|ogg|aac|flac)$/.test(ext)) { tipo = ext === "wav" ? "audio/wav" : "audio/mpeg"; corpo = new Uint8Array(2000).fill(128); }
      else if (ext === "json") { tipo = "application/json"; corpo = "{}"; } else if (ext === "csv") tipo = "text/csv"; else if (ext === "pdf") tipo = "application/pdf";
      return new File([corpo], nome, { type: tipo });
    }
    function anexar(e, nomes) { var t = new DataTransfer(); nomes.forEach(function (n) { t.items.add(arquivoDe(n)); }); e.files = t.files; e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true })); }

    async function passo(s) {
      var onde = document.body;
      if (s.na_linha) {
        onde = await ate(function () { return Array.from(document.querySelectorAll("li,tr")).filter(visivel).find(function (e) { return limpo(e.innerText).includes(limpo(s.na_linha)); }); });
        if (!onde) throw new Error('nenhum item de lista (li ou tr) mostra "' + s.na_linha + '"');
      }
      if (s.acao === "anexar") {
        var f = await ate(function () { return campo(onde, s.campo, true); });
        if (!f) throw new Error('nao ha campo de arquivo com o rotulo "' + s.campo + '"');
        return anexar(f, [].concat(s.arquivos));
      }
      if (s.acao === "preencher" || s.acao === "escolher" || s.acao === "marcar") {
        var c = await ate(function () { return campo(onde, s.campo); });
        if (!c) throw new Error('nao ha campo visivel com o rotulo "' + s.campo + '"');
        if (c.disabled) throw new Error('o campo "' + s.campo + '" esta desligado');
        if (c.tagName === "SELECT") {
          var i = Array.from(c.options).findIndex(function (o) { return limpo(o.textContent) === limpo(s.valor); });
          if (i < 0) throw new Error('"' + s.campo + '" nao tem a opcao "' + s.valor + '"');
          return opcao(c, i);
        }
        if (c.type === "checkbox" || c.type === "radio") { if (!c.checked) c.click(); return; }
        var v = String(s.valor), d = v.match(/^(\d\d)\/(\d\d)\/(\d{4})$/);
        if (c.type === "date" && d) v = d[3] + "-" + d[2] + "-" + d[1];
        if (c.type === "number") v = v.replace(",", ".");
        por(c, v); if (v && c.value === "" ) throw new Error('o campo "' + s.campo + '" nao aceita "' + s.valor + '"');
        return;
      }
      if (s.acao === "clicar") {
        var b = await ate(function () { return botao(onde, s.botao); });
        if (!b) throw new Error('nao ha botao visivel "' + s.botao + '"');
        if (b.disabled) throw new Error('o botao "' + s.botao + '" esta desligado');
        b.scrollIntoView({ block: "center" }); await espera(20);
        var r = b.getBoundingClientRect(), alvo = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        if (alvo && !b.contains(alvo) && !alvo.contains(b)) throw new Error('o botao "' + s.botao + '" esta coberto por outra coisa');
        if (b.tagName !== "LABEL") b.click();
        return espera(20);
      }
      if (s.acao === "ver") { if (!(await ate(function () { return (s.na_linha ? limpo(onde.innerText) : tela()).includes(limpo(s.texto)); }))) throw new Error('devia aparecer "' + s.texto + '"' + (s.na_linha ? ' no item "' + s.na_linha + '"' : "")); return; }
      if (s.acao === "nao_ver") { if (!(await ate(function () { return !tela().includes(limpo(s.texto)); }))) throw new Error('nao devia aparecer "' + s.texto + '"'); return; }
      if (s.acao === "link") {
        var l = await ate(function () { return Array.from(onde.querySelectorAll("a[href]")).filter(visivel).find(function (e) { return limpo(e.getAttribute("aria-label") || e.innerText).includes(limpo(s.nome)); }); });
        if (!l) throw new Error('nao ha link visivel "' + s.nome + '"');
        var h = l.getAttribute("href"); try { h = decodeURIComponent(h); } catch (e) { /* fica como esta */ }
        if (!h.includes(s.contem)) throw new Error('o link "' + s.nome + '" devia conter "' + s.contem + '", leva a "' + h + '"');
        return;
      }
      throw new Error("acao desconhecida: " + s.acao);
    }
    async function mexer(texto) {
      Array.from(document.querySelectorAll("input,textarea,select")).filter(visivel).slice(0, 25).forEach(function (c) {
        try {
          if (c.disabled || c.readOnly) return;
          if (c.tagName === "SELECT") { if (c.options.length > 1) opcao(c, 1); }
          else if (c.type === "checkbox" || c.type === "radio") { if (!c.checked) c.click(); }
          else if (c.type === "file") anexar(c, [/image/.test(c.accept) ? "a.png" : "a.mp3"]);
          else por(c, { date: "2026-03-12", time: "10:00", month: "2026-03", number: "3", range: "3", email: "ana@exemplo.com", tel: "31999990000" }[c.type] || texto);
        } catch (e) { erros.push(String(e)); }
      });
      await espera(20);
      var pega = function () { return Array.from(document.querySelectorAll("button")).filter(visivel).filter(function (b) { return !/estragad/i.test(b.innerText) && !b.disabled; }); };
      for (var i = 0, n = Math.min(pega().length, 25); i < n; i++) { var b = pega()[i]; if (b) { b.click(); await espera(15); } }
    }
    async function geral() {
      var largura = function () { return document.documentElement.scrollWidth; };
      var sem = Array.from(document.querySelectorAll("input:not([type=hidden]),select,textarea")).filter(function (e) { return !limpo(nomeDe(e)); });
      if (!tela()) return "a pagina abre em branco";
      if (erros.length) return "erro ao abrir: " + erros[0];
      if (largura() > innerWidth + 1) return "no celular (" + innerWidth + " px) a pagina passa da tela: tem " + largura() + " px";
      if (sem.length) return "campo sem rotulo (label): " + sem.map(function (e) { return e.outerHTML.slice(0, 100); }).join(" ");
      await mexer(""); await mexer("Ana"); await mexer("<b>x</b> \"'& muito comprido " + "x".repeat(60)); await espera(150);
      if (erros.length) return "ao usar os botoes a pagina quebrou: " + erros[0];
      if (largura() > innerWidth + 1) return "com texto comprido, no celular a pagina passa da tela: tem " + largura() + " px";
      if (Array.from(document.querySelectorAll("b")).some(function (e) { return e.textContent === "x"; })) return "texto digitado virou HTML na pagina; use textContent";
      return fora.length ? "a pagina pede arquivo de fora e nao funcionaria sem internet: " + fora[0] : "";
    }
    async function estragada() {
      await espera(150); await mexer("Ana"); await espera(100);
      if (erros.length) return "com os dados guardados estragados a pagina quebrou em vez de avisar: " + erros[0];
      if (Object.keys(P.guardado).some(function (k) { return local.dados[k] !== P.guardado[k]; })) return "com os dados guardados estragados, a pagina gravou por cima deles; precisa avisar e nao gravar";
      return "";
    }
    async function logica() {
      var casos = [], nomes = {}, falhas = {}, total = 0;
      var txt = function (v) { try { return JSON.stringify(v) + ""; } catch (e) { return String(v); } };
      var mesmo = function (a, b) {
        if (Object.is(a, b)) return true;
        if (typeof a !== "object" || typeof b !== "object" || !a || !b || Array.isArray(a) !== Array.isArray(b)) return false;
        var k = Object.keys(a); return k.length === Object.keys(b).length && k.every(function (x) { return Object.prototype.hasOwnProperty.call(b, x) && mesmo(a[x], b[x]); });
      };
      window.teste = function (n, f) { if (nomes[n]) throw new Error("dois testes chamados " + n); nomes[n] = 1; casos.push([String(n), f]); };
      window.igual = function (veio, esperado) { if (!mesmo(veio, esperado)) throw new Error("esperava " + txt(esperado) + ", veio " + txt(veio)); };
      window.verdade = function (v) { if (!v) throw new Error("esperava verdadeiro, veio " + txt(v)); };
      window.lanca = function (f, trecho) { var e = null; try { f(); } catch (x) { e = x; } if (!e) throw new Error("devia recusar com erro e aceitou"); if (trecho && !String(e.message || e).includes(trecho)) throw new Error("esperava erro com '" + trecho + "', veio '" + (e.message || e) + "'"); };
      if (erros.length) falhas["(logica.js)"] = erros[0];
      try { (0, eval)(P.testes); } catch (e) { falhas["(testes.js)"] = String(e); }
      for (var i = 0; i < casos.length; i++) { total++; try { await casos[i][1](); } catch (e) { falhas[casos[i][0]] = String((e && e.message) || e).slice(0, 500) || "falhou"; } }
      return { total: total, falhas: falhas };
    }
    window.addEventListener("load", async function () {
      var r = { id: P.id };
      try {
        await espera(30);
        if (P.modo === "logica") r.logica = await logica();
        else if (P.modo === "geral") r.defeito = await geral();
        else if (P.modo === "estragada") r.defeito = await estragada();
        else {
          for (var i = P.inicio || 0; i < P.passos.length; i++) {
            r.passo = i;
            if (P.passos[i].acao === "recarregar") { await espera(80); r.continua = i + 1; break; }
            await passo(P.passos[i]);
          }
          if (erros.length) throw new Error("erro no codigo da pagina: " + erros[0]);
        }
      } catch (e) { r.falha = String(e.message || e); r.tela = tela().slice(0, 500); if (erros.length && !r.falha.includes(erros[0])) r.falha += " | erro no codigo da pagina: " + erros[0]; }
      r.guardado = Object.assign({}, local.dados);
      parent.postMessage({ fusion: r }, "*");
    });
  }

  // ------------------------------------------------ esta pagina
  var palco = document.getElementById("palco"), conta = 0;
  var CSP = "default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' blob: data:; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; font-src data:; connect-src data: blob:; worker-src blob:";
  // sinal de menor seguido de script ou de comentario, dentro de codigo, confunde o navegador; x3c e o mesmo sinal
  function seguro(t) { return t.replace(/\x3c(?=\/?script|!--)/gi, "\\x3c"); }
  function pagina(P, html) {
    // funcoes sem corpo: teste que passa assim nao prova nada
    var ocas = P.vazias ? "\n;" + DADOS.funcoes.map(function (n) { return "try { window[" + JSON.stringify(n) + "] = function () { return undefined; }; } catch (e) {}"; }).join("") : "";
    var logica = "\x3cscript>" + seguro(DADOS.logica + ocas) + "\n\x3c/script>";
    var antes = '<meta http-equiv="Content-Security-Policy" content="' + CSP + '">\x3cscript>(' + seguro(noQuadro.toString()) + ")(" + seguro(JSON.stringify(P)) + ");\x3c/script>";
    html = html === null ? "<!doctype html><html><head></head><body>" + logica + "</body></html>"
      : html.replace(/\x3cscript\s+src=["'](?:\.\/)?logica\.js["']\s*>\s*\x3c\/script>/, function () { return logica; });
    return html.replace(/<head[^>]*>/i, function (h) { return h + antes; });
  }
  function rodar(P, html, limite) {
    P.id = ++conta; P.tempo = TEMPO;
    return new Promise(function (ok) {
      var q = document.createElement("iframe"), fim;
      function ouvir(e) { if (e.source !== q.contentWindow || !e.data || !e.data.fusion || e.data.fusion.id !== P.id) return; acabar(e.data.fusion); }
      function acabar(r) { clearTimeout(fim); window.removeEventListener("message", ouvir); q.remove(); ok(r); }
      window.addEventListener("message", ouvir);
      fim = setTimeout(function () { acabar({ falha: "a pagina nao respondeu (travou ou saiu do lugar)", defeito: "a pagina nao respondeu (travou ou saiu do lugar)", guardado: {} }); }, limite || 40000);
      q.width = 375; q.height = 740; q.title = "app em prova"; q.srcdoc = pagina(P, html); palco.appendChild(q);
    });
  }
  async function cena(c, vazias) {
    var guardado = {}, i = 0;
    for (;;) {
      var r = await rodar({ modo: "cena", passos: c.passos, inicio: i, guardado: guardado, vazias: vazias }, DADOS.html);
      if (r.falha) return "passo " + ((r.passo || i) + 1) + " " + JSON.stringify(c.passos[r.passo || i]) + ": " + r.falha + (r.tela ? " | na tela estava: " + r.tela : "");
      if (!r.continua) return "";
      guardado = r.guardado; i = r.continua;
    }
  }
  async function bateria(vazias, avisa) {
    var l = await rodar({ modo: "logica", testes: DADOS.testes, vazias: vazias }, null, 20000), r = { total: 0, falhas: {} };
    if (l.logica) { r.total = l.logica.total; r.falhas = l.logica.falhas; } else r.falhas["(logica.js)"] = l.falha;
    for (var i = 0; i < DADOS.cenas.length; i++) {
      avisa("cena " + (i + 1) + " de " + DADOS.cenas.length); r.total++;
      var f = await cena(DADOS.cenas[i], vazias); if (f) r.falhas[DADOS.cenas[i].nome] = f.slice(0, 900);
    }
    return r;
  }
  function soma(t) { for (var h = 2166136261, i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(16); }
  function mostrar(estado, texto) { document.getElementById("estado").textContent = estado; document.getElementById("detalhe").textContent = texto; document.title = estado; }
  (async function () {
    var avisa = function (t) { mostrar("TESTANDO, AGUARDE", t); };
    avisa("abrindo o app");
    var r = await bateria(false, avisa);
    avisa("uso geral no celular");
    var g = await rodar({ modo: "geral", guardado: {} }, DADOS.html), defeito = g.defeito || g.falha || "";
    if (!defeito && Object.keys(g.guardado).length) {
      avisa("dados estragados");
      var ruim = {}; Object.keys(g.guardado).forEach(function (k) { ruim[k] = ESTRAGADO; });
      var e = await rodar({ modo: "estragada", guardado: ruim }, DADOS.html); defeito = e.defeito || e.falha || "";
    }
    if (defeito) r.falhas["(uso geral no celular)"] = defeito;
    var provam = 0;
    if (!Object.keys(r.falhas).length) {
      var v = await bateria(true, function (t) { avisa("conferindo se os testes pegam um app vazio: " + t); });
      provam = Object.keys(v.falhas).filter(function (n) { return n[0] !== "("; }).length;
    }
    var guarda = true; try { localStorage.setItem("__fusion", "1"); localStorage.removeItem("__fusion"); } catch (x) { guarda = false; }
    var falhas = Object.keys(r.falhas), corpo = JSON.stringify({ app: DADOS.app, trava: DADOS.trava, total: r.total, provam: provam, falhas: r.falhas, guarda: guarda });
    var codigo = "FUSION1." + btoa(unescape(encodeURIComponent(corpo))) + "." + soma(corpo);
    mostrar(falhas.length ? "FALHOU" : "PASSOU EM TODOS", r.total + " testes, " + falhas.length + " falhas" + falhas.map(function (n) { return "\n\n" + n + "\n" + r.falhas[n]; }).join(""));
    document.getElementById("codigo").value = codigo; document.getElementById("fim").hidden = false;
  })();
})();
