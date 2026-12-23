(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var todos = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };
  var dados, estado = { semana: 0, squad: "", mostrar: "todos" };
  var ABAS = ["semana", "relatorio", "sla", "como"];

  function esc(t) {
    return String(t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }
  function pct(parte, todo) { return todo ? Math.round(100 * parte / todo) + "%" : "sem itens"; }
  function dia(iso) { return iso ? iso.slice(8, 10) + "/" + iso.slice(5, 7) : "sem prazo"; }
  function momento(iso) { return dia(iso) + " às " + (+iso.slice(11, 13)) + "h"; }
  function soma(lista, campo) { return lista.reduce(function (t, x) { return t + x[campo]; }, 0); }
  function doSquad(lista) { return lista.filter(function (x) { return !estado.squad || x.squad === estado.squad; }); }
  function plural(n, um, varios) { return n + " " + (n === 1 ? um : varios); }

  function cartao(classe, nome, valor, parte, todo, detalhe) {
    return '<div class="cartao ' + classe + '"><p class="nome"><i class="marca ' + classe + '"></i>' + nome +
      '</p><p class="valor">' + valor + '</p><div class="trilho"><i style="width:' + (todo ? 100 * parte / todo : 0) +
      '%"></i></div><p class="nota">' + detalhe + "</p></div>";
  }

  // ---------- Semana ----------
  function desenharSemana() {
    var s = dados.semanas[estado.semana], r = doSquad(s.squads);
    var p = soma(r, "planejado"), pc = soma(r, "planejado_concluido"), d = soma(r, "depois"), dc = soma(r, "depois_concluido");
    var volta = soma(r, "veio_da_anterior");
    $("placar").innerHTML =
      cartao("plano", "Planejado que saiu", pct(pc, p), pc, p, pc + " de " + plural(p, "item", "itens") +
        (volta ? ". " + plural(volta, "já vinha", "já vinham") + " da semana anterior" : "")) +
      cartao("depois", "Entrou depois e saiu", pct(dc, d), dc, d, dc + " de " + plural(d, "item", "itens") +
        ". " + pct(d, p + d) + " do trabalho da semana não estava no plano");

    var filtro = { todos: function () { return true; }, pendentes: function (i) { return !i.concluido; },
      depois: function (i) { return i.origem !== "planejado"; } }[estado.mostrar];
    var html = r.map(function (squad) {
      var itens = s.itens.filter(function (i) { return i.squad === squad.squad && filtro(i); });
      if (!itens.length) return "";
      return '<details class="squad"' + (estado.squad ? " open" : "") + "><summary><b>" + esc(squad.squad) + "</b>" +
        '<span><i class="marca plano"></i>' + squad.planejado_concluido + " de " + squad.planejado + " do plano</span>" +
        '<span><i class="marca depois"></i>' + squad.depois_concluido + " de " + squad.depois + " que entraram depois</span></summary>" +
        '<div class="rolavel"><table><thead><tr><th>Item</th><th>Empresa</th><th>Responsável</th><th>Prazo</th><th>Origem</th><th>No fechamento</th></tr></thead><tbody>' +
        itens.map(function (i) {
          var plano = i.origem === "planejado";
          return "<tr><td>" + esc(i.titulo) + "</td><td>" + esc(i.empresa) + "</td><td>" + esc(i.responsavel || "sem responsável") +
            "</td><td>" + dia(i.prazo) + '</td><td><span class="selo"><i class="marca ' + (plano ? "plano" : "depois") + '"></i>' +
            esc(i.origem) + "</span></td><td" + (i.concluido ? "" : ' class="pendente"') + ">" + esc(i.situacao) + "</td></tr>";
        }).join("") + "</tbody></table></div></details>";
    }).join("");
    $("lista").innerHTML = html || '<p class="vazio">Nenhum item com esse filtro.</p>';
  }

  // ---------- Gráficos ----------
  function colunas(alvo, largura, itens, topo, passo, unidade, rotulo) {
    var alt = 230, base = 190, esq = 36, faixa = (largura - esq) / itens.length, barra = Math.min(24, faixa * .55);
    var y = function (v) { return base - (base - 22) * v / topo; };
    var svg = '<svg class="grafico" viewBox="0 0 ' + largura + " " + alt + '" role="group" aria-label="' + esc(rotulo) + '">';
    for (var g = 0; g <= topo; g += passo) {
      svg += '<line class="grade" x1="' + esq + '" x2="' + largura + '" y1="' + y(g) + '" y2="' + y(g) + '"/>' +
        '<text x="' + (esq - 8) + '" y="' + (y(g) + 4) + '" text-anchor="end">' + g + unidade + "</text>";
    }
    itens.forEach(function (it, n) {
      var x = esq + n * faixa, bx = x + (faixa - barra) / 2, de = 0;
      svg += '<g tabindex="0" data-n="' + n + '" class="' + (it.atual ? "atual" : "") + '" role="' + (it.botao ? "button" : "img") +
        '" aria-label="' + esc(it.dica.replace(/\n/g, ". ")) + '"><rect class="alvo" x="' + (x + 1) + '" y="8" width="' + (faixa - 2) +
        '" height="' + (alt - 8) + '" rx="8"/>';
      var partes = it.partes.filter(function (p) { return p.v > 0; });
      partes.forEach(function (p, k) {
        var ultimo = k === partes.length - 1, y1 = y(de) - (k ? 2 : 0), y2 = y(de + p.v), r = ultimo ? Math.min(4, y1 - y2) : 0;
        svg += '<path class="' + p.c + '" d="M' + bx + " " + y1 + "V" + (y2 + r) + "q0 " + -r + " " + r + " " + -r + "h" + (barra - 2 * r) +
          "q" + r + " 0 " + r + " " + r + "V" + y1 + 'z"/>';
        de += p.v;
      });
      if (it.valor) svg += '<text class="forte" x="' + (x + faixa / 2) + '" y="' + (y(de) - 6) + '" text-anchor="middle">' + it.valor + "</text>";
      svg += '<text x="' + (x + faixa / 2) + '" y="' + (base + 20) + '" text-anchor="middle"' + (it.atual ? ' class="forte"' : "") + ">" + it.nome + "</text></g>";
    });
    alvo.innerHTML = svg + "</svg>";
    todos("g[data-n]", alvo).forEach(function (g) {
      var it = itens[+g.dataset.n];
      var mostrar = function () {
        var q = g.getBoundingClientRect(), dica = $("dica");
        dica.textContent = it.dica;
        dica.hidden = false;
        dica.style.left = Math.max(8, Math.min(innerWidth - dica.offsetWidth - 8, q.left + q.width / 2 - dica.offsetWidth / 2)) + "px";
        dica.style.top = Math.max(8, q.top - dica.offsetHeight - 6) + "px";
      };
      g.addEventListener("mouseenter", mostrar);
      g.addEventListener("focus", mostrar);
      g.addEventListener("mouseleave", esconder);
      g.addEventListener("blur", esconder);
      if (it.botao) {
        g.addEventListener("click", it.botao);
        g.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); it.botao(); } });
      }
    });
  }
  function esconder() { $("dica").hidden = true; }
  function largura() { return innerWidth < 640 ? 400 : 620; }
  function tabela(cabecalho, linhas) {
    return '<div class="rolavel"><table><thead><tr>' + cabecalho.map(function (c, n) { return "<th" + (n ? ' class="n"' : "") + ">" + c + "</th>"; }).join("") +
      "</tr></thead><tbody>" + linhas.map(function (l) {
        return "<tr>" + l.map(function (c, n) { return "<td" + (n ? ' class="n"' : "") + ">" + esc(c) + "</td>"; }).join("") + "</tr>";
      }).join("") + "</tbody></table></div>";
  }

  // ---------- Relatório ----------
  function desenharRelatorio() {
    $("mensagem").textContent = dados.semanas[estado.semana].relatorio;
    var resumo = dados.semanas.map(function (s) {
      var r = doSquad(s.squads);
      return { s: s, p: soma(r, "planejado"), pc: soma(r, "planejado_concluido"), d: soma(r, "depois"), dc: soma(r, "depois_concluido") };
    });
    var maior = Math.max.apply(null, resumo.map(function (r) { return r.p + r.d; }));
    var passo = maior > 120 ? 50 : maior > 50 ? 20 : maior > 20 ? 10 : 5, topo = Math.ceil(maior / passo) * passo || passo;
    colunas($("grafico-semanas"), largura(), resumo.map(function (r, n) {
      return { nome: dia(r.s.id), atual: n === estado.semana, partes: [{ c: "plano", v: r.p }, { c: "depois", v: r.d }],
        dica: "Semana de " + r.s.rotulo + "\nPlanejado: " + r.pc + " de " + r.p + " saíram\nEntrou depois: " + r.dc + " de " + r.d + " saíram",
        botao: function () { estado.semana = n; $("f-semana").value = n; esconder(); desenhar(); } };
    }), topo, passo, "", "Itens planejados e que entraram depois, por semana");
    $("grafico-semanas").insertAdjacentHTML("afterbegin", '<div class="legenda"><span><i class="marca plano"></i>Planejado</span><span><i class="marca depois"></i>Entrou depois</span></div>');
    $("tabela-semanas").innerHTML = tabela(["Semana", "Planejado", "Saiu", "%", "Entrou depois", "Saiu", "%"], resumo.map(function (r) {
      return [r.s.rotulo, r.p, r.pc, pct(r.pc, r.p), r.d, r.dc, pct(r.dc, r.d)];
    }));
  }

  // ---------- SLA ----------
  function desenharSla() {
    var lista = doSquad(dados.sla), tipo = function (t) { return lista.filter(function (x) { return x.tipo === t; }); };
    var conta = function (l, r) { return l.filter(function (x) { return x.resultado === r; }).length; };
    var a = tipo("atendimento"), s = tipo("solicitacao"), andamento = conta(s, "em andamento"), fechadas = s.length - andamento;
    var desistiu = conta(a, "sem atendimento");
    $("placar-sla").innerHTML =
      cartao("plano", "Atendidos em até 15 minutos úteis", pct(conta(a, "cumpriu"), a.length), conta(a, "cumpriu"), a.length,
        conta(a, "cumpriu") + " de " + plural(a.length, "atendimento", "atendimentos") + ". " + plural(desistiu, "pessoa desistiu", "pessoas desistiram") + " na fila") +
      cartao("plano", "Solicitações resolvidas em até 30 horas úteis", pct(conta(s, "cumpriu"), fechadas), conta(s, "cumpriu"), fechadas,
        conta(s, "cumpriu") + " de " + plural(fechadas, "solicitação", "solicitações") + (andamento ? ". Outras " + andamento + " ainda estavam no prazo" : ""));

    var horas = [];
    for (var h = 7; h < 20; h++) {
      var nela = a.filter(function (x) { return x.hora === h; });
      if (nela.length) horas.push({ h: h, n: nela.length, fora: nela.length - conta(nela, "cumpriu") });
    }
    // hora com poucos atendimentos oscila demais para ser apontada como a pior
    var pior = horas.filter(function (x) { return x.n >= 20; }).sort(function (x, y) { return y.fora / y.n - x.fora / x.n; })[0];
    var maior = Math.max.apply(null, horas.map(function (x) { return 100 * x.fora / x.n; }).concat(10));
    var passo = maior > 50 ? 20 : 10;
    colunas($("grafico-fila"), innerWidth < 640 ? 400 : 1000, horas.map(function (x) {
      return { nome: x.h + "h", partes: [{ c: "plano", v: 100 * x.fora / x.n }], valor: x === pior ? pct(x.fora, x.n) : "",
        dica: "Chegaram às " + x.h + "h\n" + x.fora + " de " + x.n + " acima da meta (" + pct(x.fora, x.n) + ")" };
    }), Math.ceil(maior / passo) * passo, passo, "%", "Atendimentos acima da meta por hora de chegada");
    $("tabela-fila").innerHTML = tabela(["Chegada", "Atendimentos", "Acima da meta", "%"], horas.map(function (x) {
      return [x.h + "h", x.n, x.fora, pct(x.fora, x.n)];
    }));
  }

  // ---------- Navegação ----------
  function aba() { var h = location.hash.slice(1); return ABAS.indexOf(h) < 0 ? "semana" : h; }
  function desenhar() {
    var atual = aba(), s = dados.semanas[estado.semana];
    ABAS.forEach(function (n) {
      var sel = n === atual;
      $("painel-" + n).hidden = !sel;
      $("aba-" + n).setAttribute("aria-selected", sel);
      $("aba-" + n).tabIndex = sel ? 0 : -1;
    });
    $("filtros").hidden = atual === "como";
    $("filtro-semana").hidden = atual === "sla";
    $("janela").textContent = atual === "sla" ? "" : "Corte em " + momento(s.corte) + ", fechamento em " + momento(s.fechamento);
    ({ semana: desenharSemana, relatorio: desenharRelatorio, sla: desenharSla, como: function () {} })[atual]();
  }
  function ir(nome) { history.replaceState(null, "", "#" + nome); desenhar(); }

  ABAS.forEach(function (n, i) {
    $("aba-" + n).addEventListener("click", function () { ir(n); });
    $("aba-" + n).addEventListener("keydown", function (e) {
      var passo = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!passo) return;
      var outra = ABAS[(i + passo + ABAS.length) % ABAS.length];
      ir(outra);
      $("aba-" + outra).focus();
    });
  });
  todos("[data-mostrar]").forEach(function (b) {
    b.addEventListener("click", function () {
      estado.mostrar = b.dataset.mostrar;
      todos("[data-mostrar]").forEach(function (o) { o.setAttribute("aria-pressed", o === b); });
      desenharSemana();
    });
  });
  $("f-semana").addEventListener("change", function () { estado.semana = +this.value; desenhar(); });
  $("f-squad").addEventListener("change", function () { estado.squad = this.value; desenhar(); });

  fetch("dados.json").then(function (r) {
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }).then(function (d) {
    dados = d;
    estado.semana = d.semanas.length - 1;
    $("f-semana").innerHTML = d.semanas.map(function (s, n) { return '<option value="' + n + '">' + esc(s.rotulo) + "</option>"; }).join("");
    $("f-semana").value = estado.semana;
    $("f-squad").innerHTML = '<option value="">Todos</option>' + d.semanas[0].squads.map(function (s) { return "<option>" + esc(s.squad) + "</option>"; }).join("");
    $("carregando").hidden = true;
    desenhar();
    addEventListener("hashchange", desenhar);
    addEventListener("scroll", esconder, { passive: true });
    matchMedia("(max-width: 639px)").addEventListener("change", desenhar);
  }).catch(function () {
    $("carregando").textContent = "Não foi possível carregar os dados. Recarregue a página para tentar de novo.";
  });
})();
