// Gráficos em SVG próprio, sem biblioteca.
window.Graficos = (function () {
  "use strict";
  var dica = document.getElementById("dica");

  function esc(t) {
    return String(t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }
  function esconder() { dica.hidden = true; }
  function comDica(g, texto) {
    function mostrar() {
      var q = g.getBoundingClientRect();
      dica.textContent = texto;
      dica.hidden = false;
      dica.style.left = Math.max(8, Math.min(innerWidth - dica.offsetWidth - 8, q.left + q.width / 2 - dica.offsetWidth / 2)) + "px";
      dica.style.top = Math.max(8, q.top - dica.offsetHeight - 6) + "px";
    }
    g.addEventListener("mouseenter", mostrar);
    g.addEventListener("focus", mostrar);
    g.addEventListener("mouseleave", esconder);
    g.addEventListener("blur", esconder);
  }

  /** Colunas empilhadas. itens: [{nome, partes: [{c, v}], dica, valor, atual, botao}] */
  function colunas(alvo, itens, op) {
    var largura = op.largura || 620, alt = 230, base = 190, esq = 36, unidade = op.unidade || "";
    var maior = Math.max.apply(null, itens.map(function (i) { return i.partes.reduce(function (t, p) { return t + p.v; }, 0); }).concat(op.minimo || 4));
    var passo = [1, 2, 5, 10, 20, 50, 100].filter(function (p) { return maior / p <= 5; })[0] || 200;
    var topo = Math.ceil(maior / passo) * passo, faixa = (largura - esq) / itens.length, barra = Math.min(28, faixa * .55);
    var y = function (v) { return base - (base - 22) * v / topo; };
    var svg = '<svg class="grafico" viewBox="0 0 ' + largura + " " + alt + '" role="group" aria-label="' + esc(op.rotulo) + '">';
    for (var g = 0; g <= topo; g += passo) {
      svg += '<line class="grade" x1="' + esq + '" x2="' + largura + '" y1="' + y(g) + '" y2="' + y(g) + '"/>' +
        '<text x="' + (esq - 8) + '" y="' + (y(g) + 4) + '" text-anchor="end">' + g + unidade + "</text>";
    }
    itens.forEach(function (it, n) {
      var x = esq + n * faixa, bx = x + (faixa - barra) / 2, de = 0;
      svg += '<g tabindex="0" data-n="' + n + '" class="' + (it.atual ? "atual " : "") + (it.botao ? "clicavel" : "") + '" role="' + (it.botao ? "button" : "img") +
        '" aria-label="' + esc(it.dica.replace(/\n/g, ". ")) + '"><rect class="alvo" x="' + (x + 1) + '" y="8" width="' + (faixa - 2) +
        '" height="' + (alt - 8) + '" rx="8"/>';
      var partes = it.partes.filter(function (p) { return p.v > 0; });
      partes.forEach(function (p, k) {
        var ultimo = k === partes.length - 1, y1 = y(de) - (k ? 2 : 0), y2 = y(de + p.v), r = ultimo ? Math.max(0, Math.min(4, y1 - y2)) : 0;
        svg += '<path class="' + p.c + '" d="M' + bx + " " + y1 + "V" + (y2 + r) + "q0 " + -r + " " + r + " " + -r + "h" + (barra - 2 * r) +
          "q" + r + " 0 " + r + " " + r + "V" + y1 + 'z"/>';
        de += p.v;
      });
      if (it.valor) svg += '<text class="forte" x="' + (x + faixa / 2) + '" y="' + (y(de) - 6) + '" text-anchor="middle">' + esc(it.valor) + "</text>";
      svg += '<text x="' + (x + faixa / 2) + '" y="' + (base + 20) + '" text-anchor="middle"' + (it.atual ? ' class="forte"' : "") + ">" + esc(it.nome) + "</text></g>";
    });
    alvo.innerHTML = svg + "</svg>";
    Array.prototype.forEach.call(alvo.querySelectorAll("g[data-n]"), function (g) {
      var it = itens[+g.dataset.n];
      comDica(g, it.dica);
      if (!it.botao) return;
      g.addEventListener("click", function () { esconder(); it.botao(); });
      g.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); esconder(); it.botao(); } });
    });
  }

  /** Linhas. nomes: rótulos do eixo; series: [{c, nome, v: [número ou null]}]; dicas: um texto por ponto. */
  function linhas(alvo, nomes, series, dicas, op) {
    var largura = op.largura || 620, alt = 240, base = 200, esq = 40, dir = 16;
    var maior = Math.max.apply(null, series.reduce(function (t, s) { return t.concat(s.v.filter(function (v) { return v !== null; })); }, [4]));
    var passo = [1, 2, 5, 10, 20, 50, 100, 200].filter(function (p) { return maior / p <= 5; })[0] || 500, topo = Math.ceil(maior / passo) * passo;
    var faixa = (largura - esq - dir) / nomes.length, x = function (n) { return esq + faixa * (n + .5); }, y = function (v) { return base - (base - 16) * v / topo; };
    var cada = Math.ceil(nomes.length / (largura / 62));
    var svg = '<svg class="grafico" viewBox="0 0 ' + largura + " " + alt + '" role="group" aria-label="' + esc(op.rotulo) + '">';
    for (var g = 0; g <= topo; g += passo) {
      svg += '<line class="grade" x1="' + esq + '" x2="' + largura + '" y1="' + y(g) + '" y2="' + y(g) + '"/><text x="' + (esq - 8) + '" y="' + (y(g) + 4) + '" text-anchor="end">' + g + "</text>";
    }
    nomes.forEach(function (nome, n) {
      svg += '<g tabindex="0" data-n="' + n + '" role="img" aria-label="' + esc(dicas[n].replace(/\n/g, ". ")) + '"><rect class="alvo" x="' + (esq + faixa * n) + '" y="8" width="' + faixa + '" height="' + (alt - 8) + '" rx="6"/>' +
        (n % cada ? "" : '<text x="' + x(n) + '" y="' + (base + 22) + '" text-anchor="middle">' + esc(nome) + "</text>") + "</g>";
    });
    series.forEach(function (s) {
      var pontos = s.v.map(function (v, n) { return v === null ? null : [x(n), y(v)]; }).filter(Boolean), fim = pontos[pontos.length - 1];
      if (!fim) return;
      svg += '<polyline class="traco ' + s.c + '" points="' + pontos.map(function (p) { return p.join(","); }).join(" ") + '"/><circle class="ponta ' + s.c + '" cx="' + fim[0] + '" cy="' + fim[1] + '" r="5"/>';
    });
    alvo.innerHTML = svg + "</svg>";
    Array.prototype.forEach.call(alvo.querySelectorAll("g[data-n]"), function (g) { comDica(g, dicas[+g.dataset.n]); });
  }

  /** Barras deitadas, em HTML: [{nome, partes: [{c, v}], texto, href}] */
  function barras(itens) {
    var maior = Math.max.apply(null, itens.map(function (i) { return i.partes.reduce(function (t, p) { return t + p.v; }, 0); }).concat(1));
    return '<ul class="barras">' + itens.map(function (i) {
      var trilho = '<span class="faixa">' + i.partes.filter(function (p) { return p.v > 0; }).map(function (p) {
        return '<i class="' + p.c + '" style="width:' + 100 * p.v / maior + '%"></i>';
      }).join("") + "</span>";
      var nome = i.href ? '<a href="' + i.href + '">' + esc(i.nome) + "</a>" : "<span>" + esc(i.nome) + "</span>";
      return "<li>" + nome + trilho + "<b>" + esc(i.texto) + "</b></li>";
    }).join("") + "</ul>";
  }

  /** Anel de progresso com o percentual no meio. */
  function anel(parte, todo) {
    var p = todo ? parte / todo : 0, volta = 2 * Math.PI * 24;
    return '<svg class="anel" viewBox="0 0 60 60" aria-hidden="true"><circle cx="30" cy="30" r="24"/>' +
      (p ? '<circle class="cheio" cx="30" cy="30" r="24" stroke-dasharray="' + volta * p + " " + volta + '" transform="rotate(-90 30 30)"/>' : "") +
      '<text x="30" y="35" text-anchor="middle">' + (todo ? Math.round(100 * p) + "%" : "0") + "</text></svg>";
  }

  addEventListener("scroll", esconder, { passive: true, capture: true });
  return { esc: esc, colunas: colunas, linhas: linhas, barras: barras, anel: anel, esconder: esconder };
})();
