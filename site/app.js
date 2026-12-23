(function () {
  "use strict";
  var G = window.Graficos, esc = G.esc;
  var $ = function (id) { return document.getElementById(id); };
  var todos = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };
  var LETRA = { n: "A fazer", f: "Em andamento", c: "Aguardando cliente", k: "Concluído" };
  var TIPO = { entrega: "Entrega", solicitacao: "Solicitação", acao: "Comitê" };
  var NIVEIS = ["Muito alta", "Alta", "Média", "Baixa"];
  var DIAS = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
  var LIMITE = 8; // cartões por coluna antes do "Ver mais"
  var dados, squads = [], pessoas = [], donoDo = {};
  var estado = { semana: 0, m: 0, pessoa: "", vista: "dias", mostrar: "todos", busca: "", dono: "", nivel: "", abertas: {} };
  var P; // páginas de paginas.js

  // ---------- Texto e datas ----------
  function pct(parte, todo) { return todo ? Math.round(100 * parte / todo) + "%" : "sem itens"; }
  function plural(n, um, varios) { return n + " " + (n === 1 ? um : varios); }
  function dia(iso) { return iso ? iso.slice(8, 10) + "/" + iso.slice(5, 7) : "sem prazo"; }
  function hora(iso) { return +iso.slice(11, 13) + "h"; }
  function utc(iso) { return Date.UTC(+iso.slice(0, 4), iso.slice(5, 7) - 1, +iso.slice(8, 10)); }
  function diaSemana(iso) { return DIAS[new Date(utc(iso)).getUTCDay()]; }
  function somarDias(iso, n) { return new Date(utc(iso) + n * 864e5).toISOString().slice(0, 10); }
  function soma(lista, campo) { return lista.reduce(function (t, x) { return t + x[campo]; }, 0); }
  function conta(lista, f) { return lista.filter(f).length; }
  function slug(t) { return t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
  function iniciais(nome) { return nome ? nome.slice(0, 2).toUpperCase() : "?"; }

  function somarMinutos(iso, n) { return new Date(Date.UTC(+iso.slice(0, 4), iso.slice(5, 7) - 1, +iso.slice(8, 10), +iso.slice(11, 13), +iso.slice(14, 16) + n)).toISOString().slice(0, 16); }
  function mes(iso) { return ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"][iso.slice(5, 7) - 1]; }

  // ---------- O que se vê no momento escolhido ----------
  function semana() { return dados.semanas[estado.semana]; }
  function momento() { return semana().momentos[estado.m]; }
  function noMomento(i) {
    var letra = i.andamento[estado.m];
    if (letra === "-") return null;
    var prazo = i.prazos ? i.prazos[estado.m] : i.prazo, dono = i.donos ? i.donos[estado.m] : i.responsavel;
    var hoje = momento().slice(0, 10), aberto = letra !== "k";
    return { base: i, id: i.id, prioridade: i.prioridade, falas: conversa(i.id).length, tipo: i.tipo, titulo: i.titulo, empresa: i.empresa, squad: i.squad, comite: i.comite, letra: letra, aberto: aberto,
      prazo: prazo, dono: dono, depois: i.origem !== "planejado", atraso: aberto && prazo && prazo < hoje ? Math.round((utc(hoje) - utc(prazo)) / 864e5) : 0 };
  }
  function conversa(id) { return (dados.comentarios[id] || []).filter(function (c) { return c[2] <= momento(); }); }
  function itens(filtro) { return semana().itens.map(noMomento).filter(function (i) { return i && (!filtro || filtro(i)); }); }
  function acoesDe(comite) {
    var agora = momento(), hoje = agora.slice(0, 10);
    return dados.acoes.filter(function (a) { return (!comite || a.comite === comite) && a.criada <= agora; }).map(function (a) {
      var letra = a.concluida && a.concluida <= agora ? "k" : a.iniciada && a.iniciada <= agora ? "f" : "n", aberto = letra !== "k";
      return { id: a.id, falas: conversa(a.id).length, tipo: "acao", titulo: a.titulo, empresa: "Interno", squad: a.squad, comite: a.comite, letra: letra, aberto: aberto,
        prazo: a.prazo, dono: a.responsavel, atraso: aberto && a.prazo < hoje ? Math.round((utc(hoje) - utc(a.prazo)) / 864e5) : 0, acao: a };
    });
  }
  function comitePor(id) { return dados.comites.filter(function (c) { return c.id === id; })[0]; }

  // ---------- Peças ----------
  function indicador(nome, valor, nota, tom) {
    return '<div class="indicador' + (tom ? " " + tom : "") + '"><p>' + nome + "</p><b>" + valor + "</b><small>" + nota + "</small></div>";
  }
  function cartao(titulo, corpo, extra) {
    return '<section class="cartao"><header><h2>' + titulo + "</h2>" + (extra || "") + "</header>" + corpo + "</section>";
  }
  function tabela(cabecalho, linhas) {
    return '<div class="rolavel"><table><thead><tr>' + cabecalho.map(function (c, n) { return "<th" + (n ? ' class="n"' : "") + ">" + c + "</th>"; }).join("") +
      "</tr></thead><tbody>" + linhas.map(function (l) {
        return "<tr>" + l.map(function (c, n) { return "<td" + (n ? ' class="n"' : "") + ">" + esc(c) + "</td>"; }).join("") + "</tr>";
      }).join("") + "</tbody></table></div>";
  }
  function emTabela(cabecalho, linhas) { return "<details><summary>Ver em tabela</summary>" + tabela(cabecalho, linhas) + "</details>"; }
  function legenda(pares) {
    return '<p class="legenda">' + pares.map(function (p) { return '<span><i class="marca ' + p[0] + '"></i>' + p[1] + "</span>"; }).join("") + "</p>";
  }
  function pessoa(nome) {
    return '<span class="pessoa' + (nome ? "" : " vaga") + '"><i aria-hidden="true">' + esc(iniciais(nome)) + "</i>" + esc(nome || "Sem responsável") + "</span>";
  }
  function selo(letra) { return '<span class="selo s-' + letra + '">' + LETRA[letra] + "</span>"; }
  function atraso(i) { return i.atraso ? '<span class="atraso">' + plural(i.atraso, "dia", "dias") + " de atraso</span>" : ""; }
  function prioridade(p) { return p ? '<span class="nivel n-' + slug(p).replace(" ", "-") + '"><i aria-hidden="true"></i>' + p + "</span>" : ""; }
  function falas(n) { return n ? '<span class="falas" title="' + plural(n, "comentário", "comentários") + '"><i aria-hidden="true"></i>' + n + '<span class="so-leitor"> ' + (n === 1 ? "comentário" : "comentários") + "</span></span>" : ""; }
  function cartaoItem(i) {
    return '<button type="button" class="item t-' + i.tipo + (i.aberto ? "" : " feito") + '" data-id="' + i.id + '">' +
      '<span class="linha"><span class="tipo">' + TIPO[i.tipo] + "</span>" + (i.depois ? '<span class="novo">Entrou depois</span>' : "") + "</span>" +
      "<b>" + esc(i.titulo) + "</b><small>" + esc(i.comite ? comitePor(i.comite).nome : i.empresa) + "</small>" +
      '<span class="selos">' + selo(i.letra) + atraso(i) + prioridade(i.aberto && i.prioridade) + "</span>" +
      '<span class="linha">' + pessoa(i.dono) + '<span class="fim">' + falas(i.falas) + "<small>" + dia(i.prazo) + "</small></span></span></button>";
  }
  function linhas(lista, vazio) {
    return lista.length ? '<ul class="linhas">' + lista.map(function (i) {
      return '<li><button type="button" data-id="' + i.id + '"><span><b>' + esc(i.titulo) + "</b><small>" + esc(i.empresa) + " · " + esc(i.dono || "sem responsável") +
        "</small></span>" + (atraso(i) || "<small>" + dia(i.prazo) + "</small>") + "</button></li>";
    }).join("") + "</ul>" : '<p class="vazio">' + vazio + "</p>";
  }
  function porAtraso(a, b) { return b.atraso - a.atraso || (a.prazo || "9") .localeCompare(b.prazo || "9") || a.id.localeCompare(b.id); }
  function abas(base, atual, lista) {
    return '<nav class="abas" aria-label="Partes da página">' + lista.map(function (a) {
      return '<a href="#/' + base + "/" + a[0] + '"' + (a[0] === atual ? ' aria-current="page"' : "") + ">" + a[1] + "</a>";
    }).join("") + "</nav>";
  }
  function cabeca(titulo, texto) { return '<header class="cabeca"><h1>' + esc(titulo) + "</h1>" + (texto ? "<p>" + texto + "</p>" : "") + "</header>"; }
  function quando(m, comMinutos) {
    m = m || momento();
    return ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"][new Date(utc(m)).getUTCDay()] + ", " + dia(m) + " às " + (comMinutos ? m.slice(11, 16) : hora(m));
  }

  // ---------- Quadro da semana ----------
  function colunasDoQuadro(lista) {
    if (estado.vista === "situacao") {
      return ["n", "f", "c", "k"].map(function (l) { return { id: l, nome: LETRA[l], itens: lista.filter(function (i) { return i.letra === l; }) }; });
    }
    if (estado.vista === "pessoas") {
      var nomes = [];
      lista.forEach(function (i) { var d = i.dono || ""; if (nomes.indexOf(d) < 0) nomes.push(d); });
      return nomes.sort().map(function (d) {
        var dela = lista.filter(function (i) { return (i.dono || "") === d; });
        return { id: "p-" + d, nome: esc(d || "Sem responsável"), nota: conta(dela, function (i) { return i.aberto; }) + " em aberto", alerta: !d, itens: dela };
      });
    }
    var seg = semana().id, sex = somarDias(seg, 4), hoje = momento().slice(0, 10);
    var cols = [{ id: "antes", nome: "De antes", nota: "prazo vencido", alerta: true, itens: lista.filter(function (i) { return i.prazo && i.prazo < seg; }) }];
    for (var n = 0; n < 5; n++) {
      (function (data) {
        cols.push({ id: data, nome: diaSemana(data), nota: dia(data), hoje: data === hoje, itens: lista.filter(function (i) { return i.prazo === data; }) });
      })(somarDias(seg, n));
    }
    cols.push({ id: "sem", nome: "Sem prazo", itens: lista.filter(function (i) { return !i.prazo; }) });
    var fora = lista.filter(function (i) { return i.prazo > sex; });
    if (fora.length) cols.push({ id: "depois", nome: "Depois", nota: "reprogramados", itens: fora });
    return cols;
  }
  function desenharQuadro(origem) {
    var alvo = $("quadro"), busca = slug(estado.busca.trim());
    var lista = origem.filter(function (i) {
      return (!estado.dono || (i.dono || "-") === estado.dono) && (!estado.nivel || i.prioridade === estado.nivel) &&
        (!busca || slug(i.titulo + " " + i.empresa + " " + (i.dono || "") + " " + i.id).indexOf(busca) >= 0) &&
        ({ todos: true, abertos: i.aberto, atrasados: i.atraso > 0, depois: i.depois })[estado.mostrar];
    }).sort(function (a, b) { return (a.letra === "k") - (b.letra === "k") || porAtraso(a, b); });
    $("contagem").textContent = plural(lista.length, "item", "itens") + ", " + plural(conta(lista, function (i) { return !i.aberto; }), "concluído", "concluídos");
    if (!lista.length) { alvo.className = ""; alvo.innerHTML = '<p class="vazio">Nenhum item com esse filtro neste momento.</p>'; return; }
    if (estado.vista === "lista") {
      alvo.className = "cartao";
      alvo.innerHTML = '<div class="rolavel"><table class="itens"><thead><tr><th>Item</th><th>Empresa</th><th>Responsável</th><th>Prazo</th><th>Prioridade</th><th>Situação</th></tr></thead><tbody>' +
        lista.map(function (i) {
          return '<tr><td><button type="button" class="ligacao" data-id="' + i.id + '">' + esc(i.titulo) + "</button>" + (i.depois ? ' <span class="novo">Entrou depois</span>' : "") + "</td><td>" + esc(i.empresa) +
            "</td><td>" + pessoa(i.dono) + "</td><td>" + (atraso(i) || dia(i.prazo)) + "</td><td>" + prioridade(i.prioridade) + "</td><td>" + selo(i.letra) + "</td></tr>";
        }).join("") + "</tbody></table></div>";
      return;
    }
    alvo.className = "quadro";
    alvo.innerHTML = colunasDoQuadro(lista).map(function (c) {
      var tudo = estado.abertas[c.id], mostra = tudo ? c.itens : c.itens.slice(0, LIMITE), resto = c.itens.length - mostra.length;
      return '<section class="coluna' + (c.hoje ? " hoje" : "") + (c.alerta && c.itens.some(function (i) { return i.aberto; }) ? " alerta" : "") + '"><h3>' + c.nome + (c.nota ? " <small>" + c.nota + "</small>" : "") +
        "<b>" + c.itens.length + "</b></h3>" + mostra.map(cartaoItem).join("") +
        (resto ? '<button type="button" class="mais" data-coluna="' + c.id + '">Ver mais ' + resto + "</button>" : "") + "</section>";
    }).join("");
  }
  function opcoes(nome, atual, lista) {
    return '<div class="opcoes" role="group" aria-label="' + nome + '">' + lista.map(function (o) {
      return '<button type="button" data-' + (nome === "Ver como" ? "vista" : "mostrar") + '="' + o[0] + '" aria-pressed="' + (o[0] === atual) + '">' + o[1] + "</button>";
    }).join("") + "</div>";
  }
  function quadro(origem, semDono) {
    var donos = [];
    origem.forEach(function (i) { var d = i.dono || "-"; if (donos.indexOf(d) < 0) donos.push(d); });
    if (donos.indexOf(estado.dono) < 0) estado.dono = "";
    if (semDono && estado.vista === "pessoas") estado.vista = "dias";
    return { html: '<div class="ferramentas"><input type="search" id="busca" placeholder="Buscar item, empresa ou pessoa" aria-label="Buscar" value="' + esc(estado.busca) + '">' +
      (semDono ? "" : '<select id="f-dono" aria-label="Responsável"><option value="">Todos os responsáveis</option>' + donos.sort().map(function (d) {
        return '<option value="' + esc(d) + '"' + (d === estado.dono ? " selected" : "") + ">" + (d === "-" ? "Sem responsável" : esc(d)) + "</option>";
      }).join("") + "</select>") +
      '<select id="f-nivel" aria-label="Prioridade"><option value="">Toda prioridade</option>' + NIVEIS.map(function (n) { return "<option" + (n === estado.nivel ? " selected" : "") + ">" + n + "</option>"; }).join("") + "</select>" +
      opcoes("Mostrar", estado.mostrar, [["todos", "Todos"], ["abertos", "Abertos"], ["atrasados", "Atrasados"], ["depois", "Entraram depois"]]) +
      opcoes("Ver como", estado.vista, [["dias", "Dias"], ["situacao", "Situação"]].concat(semDono ? [] : [["pessoas", "Pessoas"]], [["lista", "Lista"]])) +
      '</div><p class="contagem" id="contagem" role="status"></p><div id="quadro"></div>',
    depois: function () {
      var refazer = function () { desenharQuadro(origem); };
      $("busca").addEventListener("input", function () { estado.busca = this.value; refazer(); });
      if ($("f-dono")) $("f-dono").addEventListener("change", function () { estado.dono = this.value; refazer(); });
      $("f-nivel").addEventListener("change", function () { estado.nivel = this.value; refazer(); });
      ["mostrar", "vista"].forEach(function (campo) {
        var botoes = todos("[data-" + campo + "]");
        botoes.forEach(function (b) {
          b.addEventListener("click", function () {
            estado[campo] = b.dataset[campo];
            botoes.forEach(function (o) { o.setAttribute("aria-pressed", o === b); });
            refazer();
          });
        });
      });
      $("quadro").addEventListener("click", function (e) {
        var mais = e.target.closest("[data-coluna]");
        if (mais) { estado.abertas[mais.dataset.coluna] = true; refazer(); }
      });
      refazer();
    } };
  }

  // ---------- Páginas ----------
  function inicio() {
    var lista = itens(), abertos = lista.filter(function (i) { return i.aberto; }), atrasados = abertos.filter(function (i) { return i.atraso; });
    var feitos = lista.length - abertos.length;
    return { html: cabeca("Visão geral", "Como a semana estava em " + quando() + ".") +
      '<div class="indicadores">' +
      indicador("Saiu até agora", pct(feitos, lista.length), feitos + " de " + plural(lista.length, "item", "itens")) +
      indicador("Em aberto", abertos.length, conta(abertos, function (i) { return i.letra === "f"; }) + " em andamento") +
      indicador("Atrasados", atrasados.length, "abertos com prazo vencido", atrasados.length ? "ruim" : "") +
      indicador("Aguardando cliente", conta(abertos, function (i) { return i.letra === "c"; }), "dependem de resposta") +
      indicador("Entraram depois", conta(lista, function (i) { return i.depois; }), "não estavam no plano") + "</div>" +
      '<div class="duas larga"><div><h2 class="solto">Squads</h2><div class="squads">' + squads.map(function (s) {
        var l = lista.filter(function (i) { return i.squad === s; }), f = conta(l, function (i) { return !i.aberto; }), a = conta(l, function (i) { return i.atraso; });
        return '<a class="cartao squad" href="#/squad/' + slug(s) + '/painel">' + G.anel(f, l.length) + "<span><b>" + s + "</b><small>" + f + " de " + plural(l.length, "concluído", "concluídos") +
          "</small><small>" + conta(l, function (i) { return i.letra === "c"; }) + " aguardando cliente</small>" + (a ? '<span class="atraso">' + plural(a, "atrasado", "atrasados") + "</span>" : '<span class="emdia">Em dia</span>') + "</span></a>";
      }).join("") + "</div>" + cartao("Comitês", '<ul class="linhas">' + dados.comites.map(function (c) {
        var a = acoesDe(c.id), ab = conta(a, function (x) { return x.aberto; }), at = conta(a, function (x) { return x.atraso; });
        return '<li><a href="#/comite/' + c.id + '/painel"><span><b>' + c.nome + "</b><small>" + plural(ab, "ação aberta", "ações abertas") + "</small></span>" +
          (at ? '<span class="atraso">' + plural(at, "atrasada", "atrasadas") + "</span>" : "") + "</a></li>";
      }).join("") + "</ul>") + "</div><div>" +
      cartao("Mais atrasados", linhas(atrasados.sort(porAtraso).slice(0, 8), "Nada atrasado neste momento.")) + "</div></div>" };
  }

  function paginaSquad(s, aba) {
    var lista = itens(function (i) { return i.squad === s; }), base = "squad/" + slug(s);
    var topo = cabeca(s, "Como estava em " + quando() + ".") +
      abas(base, aba, [["painel", "Painel"], ["semana", "Kick-off da semana"], ["solicitacoes", "Solicitações"], ["entregas", "Entregas"]]);
    if (aba !== "painel") {
      var tipo = { solicitacoes: "solicitacao", entregas: "entrega" }[aba];
      var q = quadro(tipo ? lista.filter(function (i) { return i.tipo === tipo; }) : lista);
      return { html: topo + q.html, depois: q.depois };
    }
    var abertos = lista.filter(function (i) { return i.aberto; }), hoje = momento().slice(0, 10), carga = {};
    abertos.forEach(function (i) { var d = i.dono || "Sem responsável"; carga[d] = carga[d] || { t: 0, a: 0 }; carga[d].t++; if (i.atraso) carga[d].a++; });
    var por = function (tipo) {
      var l = lista.filter(function (i) { return i.tipo === tipo; });
      return { l: l, f: conta(l, function (i) { return !i.aberto; }), a: conta(l, function (i) { return i.atraso; }) };
    };
    var numeros = function (nome, tipo, destino) {
      var p = por(tipo);
      return cartao(nome, '<div class="com-anel">' + G.anel(p.f, p.l.length) + "<p>" + (p.l.length ? p.f + " de " + plural(p.l.length, "concluída", "concluídas") : "Nenhuma na semana") + "<br>" +
        (p.a ? '<span class="atraso">' + plural(p.a, "atrasada", "atrasadas") + "</span>" : '<span class="emdia">Em dia</span>') + "</p></div>",
        '<a class="ver" href="#/' + base + "/" + destino + '">Abrir</a>');
    };
    var r = semana().squads.filter(function (x) { return x.squad === s; })[0];
    var esquecidas = semana().paradas.filter(function (p) { return p.squad === s && p.esquecida; });
    return { html: topo + '<div class="tres">' + numeros("Solicitações", "solicitacao", "solicitacoes") + numeros("Entregas", "entrega", "entregas") + numeros("Ações de comitê", "acao", "semana") + "</div>" +
      '<div class="tres">' +
      cartao("Vencem neste dia", linhas(abertos.filter(function (i) { return i.prazo === hoje; }).slice(0, 8), "Nada aberto com prazo neste dia.")) +
      cartao("Atrasados", linhas(abertos.filter(function (i) { return i.atraso; }).sort(porAtraso).slice(0, 8), "Nada atrasado. Tudo em dia.")) +
      cartao("Carga por pessoa", Object.keys(carga).length ? legenda([["plano", "No prazo"], ["depois", "Atrasado"]]) + G.barras(Object.keys(carga).sort(function (a, b) { return carga[b].t - carga[a].t; }).map(function (d) {
        return { nome: d, partes: [{ c: "plano", v: carga[d].t - carga[d].a }, { c: "depois", v: carga[d].a }], texto: String(carga[d].t) };
      })) : '<p class="vazio">Nada em aberto.</p>') + "</div>" +
      cartao("Como a semana terminou", '<div class="indicadores">' +
        indicador("Planejado que saiu", pct(r.planejado_concluido, r.planejado), r.planejado_concluido + " de " + r.planejado) +
        indicador("Entrou depois e saiu", pct(r.depois_concluido, r.depois), r.depois_concluido + " de " + r.depois) +
        indicador("Vieram da semana anterior", r.veio_da_anterior, "itens carregados") +
        indicador("Solicitações esquecidas", esquecidas.length, "mais de 5 dias úteis sem atualização", esquecidas.length ? "ruim" : "") + "</div>") };
  }

  function meu() {
    var q = quadro(itens(function (i) { return i.dono === estado.pessoa; }), true);
    return { html: cabeca("Meu kick-off", "Tudo o que está com uma pessoa, de squad e de comitê, em " + quando() + ".") +
      '<p class="de-quem"><label>Ver como <select id="f-pessoa">' + pessoas.map(function (p) { return "<option" + (p === estado.pessoa ? " selected" : "") + ">" + esc(p) + "</option>"; }).join("") + "</select></label></p>" + q.html,
    depois: function () {
      q.depois();
      $("f-pessoa").addEventListener("change", function () { estado.pessoa = this.value; desenhar(); $("f-pessoa").focus(); });
    } };
  }

  function paginaComite(c, aba) {
    var atasDo = dados.atas.filter(function (a) { return a.grupo === c.id && a.duracao && somarMinutos(a.inicio, a.duracao) <= momento(); }).reverse();
    var lista = acoesDe(c.id).sort(porAtraso), abertas = lista.filter(function (a) { return a.aberto; }), feitas = lista.filter(function (a) { return !a.aberto; });
    var noPrazo = conta(feitas, function (a) { return a.acao.concluida.slice(0, 10) <= a.prazo; }), topo = cabeca("Comitê de " + c.nome, esc(c.objetivo)) +
      abas("comite/" + c.id, aba, [["painel", "Painel"], ["tarefas", "Tarefas"], ["membros", "Membros"]]) + (atasDo.length ? '<p class="nota">Última reunião: <a href="#/atas/' + atasDo[0].id + '">' + dia(atasDo[0].inicio) + ", com " + plural(atasDo[0].pautas.length, "pauta", "pautas") + "</a></p>" : "");
    if (aba === "tarefas") {
      return { html: topo + '<div class="duas">' + cartao("Abertas", linhas(abertas, "Nenhuma ação aberta neste momento."), "<b>" + abertas.length + "</b>") +
        cartao("Concluídas", linhas(feitas.reverse(), "Nenhuma ação concluída até aqui."), "<b>" + feitas.length + "</b>") + "</div>" };
    }
    if (aba === "membros") {
      return { html: topo + '<div class="membros">' + c.membros.map(function (m) {
        var dele = lista.filter(function (a) { return a.dono === m; });
        return '<div class="cartao">' + pessoa(m) + "<p><b>" + conta(dele, function (a) { return a.aberto; }) + "</b> abertas, <b>" + conta(dele, function (a) { return !a.aberto; }) + "</b> concluídas</p></div>";
      }).join("") + "</div>" };
    }
    var atrasadas = conta(abertas, function (a) { return a.atraso; });
    return { html: topo + '<div class="indicadores">' + indicador("Ações abertas", abertas.length, "em " + quando()) +
      indicador("Atrasadas", atrasadas, "abertas com prazo vencido", atrasadas ? "ruim" : "") +
      indicador("Concluídas", feitas.length, "desde o começo do período") + indicador("Concluídas no prazo", pct(noPrazo, feitas.length), noPrazo + " de " + feitas.length) + "</div>" +
      '<div class="duas">' + cartao("Próximas ações", linhas(abertas.slice(0, 6), "Nenhuma ação aberta neste momento.")) +
      cartao("Quem está no comitê", '<p class="time">' + c.membros.map(pessoa).join("") + "</p>") + "</div>" };
  }

  // ---------- Dashboards ----------
  function dashboards(aba) {
    var topo = cabeca("Dashboards", aba === "fila" ? "Soma das oito semanas." : aba === "mes" ? "O mês até " + dia(semana().fechamento) + "." : "Semana de " + semana().rotulo + ", no fechamento.") +
      abas("dashboards", aba, [["geral", "Visão geral"], ["comparar", "Comparar"], ["mes", "Mês"], ["atencao", "Atenção"], ["fila", "SLA e fila"], ["relatorio", "Relatório de sexta"]]);
    var pagina = { geral: dashGeral, comparar: dashComparar, mes: dashMes, atencao: dashAtencao, fila: dashFila, relatorio: dashRelatorio }[aba]();
    return { html: topo + pagina.html, depois: pagina.depois };
  }
  function totais(s) {
    return { p: soma(s.squads, "planejado"), pc: soma(s.squads, "planejado_concluido"), d: soma(s.squads, "depois"), dc: soma(s.squads, "depois_concluido") };
  }
  function dashGeral() {
    var s = semana(), t = totais(s), volta = soma(s.squads, "veio_da_anterior"), resumo = dados.semanas.map(totais), motivos = {};
    s.itens.forEach(function (i) { if (!i.concluido) motivos[i.situacao] = (motivos[i.situacao] || 0) + 1; });
    var ritmo = s.momentos.map(function (m, n) {
      return { nome: diaSemana(m) + " " + hora(m), t: conta(s.itens, function (i) { return i.andamento[n] !== "-"; }), k: conta(s.itens, function (i) { return i.andamento[n] === "k"; }) };
    });
    return { html: '<div class="indicadores">' + indicador("Planejado que saiu", pct(t.pc, t.p), t.pc + " de " + plural(t.p, "item", "itens")) +
      indicador("Entrou depois e saiu", pct(t.dc, t.d), t.dc + " de " + plural(t.d, "item", "itens")) +
      indicador("Fora do plano", pct(t.d, t.p + t.d), "do trabalho da semana") + indicador("Vieram da anterior", volta, "itens carregados") + "</div>" +
      '<div class="duas">' + cartao("As oito semanas", legenda([["plano", "Planejado"], ["depois", "Entrou depois"]]) + '<div id="g-semanas"></div>' +
        emTabela(["Semana", "Planejado", "Saiu", "%", "Entrou depois", "Saiu", "%"], resumo.map(function (r, n) {
          return [dados.semanas[n].rotulo, r.p, r.pc, pct(r.pc, r.p), r.d, r.dc, pct(r.dc, r.d)];
        }))) + "<div>" +
      cartao("Saiu do planejado, por squad", G.barras(s.squads.map(function (q) {
        return { nome: q.squad, href: "#/squad/" + slug(q.squad) + "/painel", partes: [{ c: "plano", v: q.planejado_concluido }, { c: "falta", v: q.planejado - q.planejado_concluido }],
          texto: q.planejado_concluido + " de " + q.planejado };
      }))) +
      cartao("Por que não saiu", Object.keys(motivos).length ? G.barras(Object.keys(motivos).sort(function (a, b) { return motivos[b] - motivos[a]; }).map(function (m) {
        return { nome: m[0].toUpperCase() + m.slice(1), partes: [{ c: "depois", v: motivos[m] }], texto: String(motivos[m]) };
      })) : '<p class="vazio">Nada ficou para trás.</p>') + "</div></div>" +
      cartao("Como a semana andou", legenda([["total", "Itens da semana"], ["plano", "Concluídos"]]) + '<div id="g-ritmo"></div>' + emTabela(["Momento", "Itens", "Concluídos", "%"], ritmo.map(function (r) { return [r.nome, r.t, r.k, pct(r.k, r.t)]; }))),
    depois: function () {
      G.linhas($("g-ritmo"), ritmo.map(function (r) { return r.nome; }), [{ c: "total", v: ritmo.map(function (r) { return r.t; }) }, { c: "plano", v: ritmo.map(function (r) { return r.k; }) }],
        ritmo.map(function (r) { return r.nome + "\n" + r.k + " de " + r.t + " concluídos (" + pct(r.k, r.t) + ")"; }), { largura: innerWidth < 700 ? 420 : 1100, rotulo: "Itens da semana e concluídos em cada momento" });
      G.colunas($("g-semanas"), resumo.map(function (r, n) {
        var w = dados.semanas[n];
        return { nome: dia(w.id), atual: n === estado.semana, partes: [{ c: "plano", v: r.p }, { c: "depois", v: r.d }],
          dica: "Semana de " + w.rotulo + "\nPlanejado: " + r.pc + " de " + r.p + " saíram\nEntrou depois: " + r.dc + " de " + r.d + " saíram",
          botao: function () { mudarSemana(n); } };
      }), { rotulo: "Itens planejados e que entraram depois, por semana" });
    } };
  }
  function dashComparar() {
    var s = semana(), pessoas = [];
    s.itens.forEach(function (i) {
      var nome = i.responsavel || "Sem responsável", p = pessoas.filter(function (x) { return x.nome === nome && x.squad === i.squad; })[0];
      if (!p) pessoas.push(p = { nome: nome, squad: i.squad, p: 0, pc: 0, d: 0, dc: 0 });
      var c = i.origem === "planejado" ? "p" : "d";
      p[c]++;
      if (i.concluido) p[c + "c"]++;
    });
    pessoas.sort(function (a, b) { return a.squad.localeCompare(b.squad) || a.nome.localeCompare(b.nome); });
    var celula = function (parte, todo, atual) {
      return '<td' + (atual ? ' class="atual"' : "") + ' style="--n:' + (todo ? Math.round(45 * parte / todo) : 0) + '%" title="' + parte + " de " + todo + '">' + (todo ? pct(parte, todo) : "") + "</td>";
    };
    return { html: cartao("Do planejado, quanto saiu", '<p class="nota">Percentual por squad em cada semana. Quanto mais forte a cor, maior a parte que saiu.</p><div class="rolavel"><table class="calor"><thead><tr><th>Squad</th>' +
        dados.semanas.map(function (w, n) { return "<th" + (n === estado.semana ? ' class="atual"' : "") + ">" + dia(w.id) + "</th>"; }).join("") + "</tr></thead><tbody>" + squads.map(function (q) {
          return '<tr><th scope="row"><a href="#/squad/' + slug(q) + '/painel">' + q + "</a></th>" + dados.semanas.map(function (w, n) {
            var r = w.squads.filter(function (x) { return x.squad === q; })[0];
            return celula(r.planejado_concluido, r.planejado, n === estado.semana);
          }).join("") + "</tr>";
        }).join("") + '</tbody><tfoot><tr><th scope="row">Todos</th>' + dados.semanas.map(function (w, n) { var t = totais(w); return celula(t.pc, t.p, n === estado.semana); }).join("") + "</tr></tfoot></table></div>") +
      cartao("Por pessoa, na semana", '<p class="nota">Em ordem de squad e nome. Não é ranking: cada pessoa cuida de carteiras de tamanhos diferentes.</p>' +
        tabela(["Pessoa", "Planejado", "Saiu", "%", "Entrou depois", "Saiu", "Em aberto"], pessoas.map(function (p) {
          return [p.nome + ", " + p.squad, p.p, p.pc, pct(p.pc, p.p), p.d, p.dc, p.p + p.d - p.pc - p.dc];
        }))) };
  }
  function dashMes() {
    var hoje = semana().fechamento.slice(0, 10), chave = hoje.slice(0, 7), linhasMes = dados.dias.filter(function (d) { return d[0].slice(0, 7) === chave; });
    var total = function (n, squad, ate) { return linhasMes.reduce(function (t, d) { return t + ((!squad || d[1] === squad) && (!ate || d[0] <= hoje) ? d[n] : 0); }, 0); };
    var dias = linhasMes.map(function (d) { return d[0]; }).filter(function (d, n, l) { return l.indexOf(d) === n; }), prev = 0, feito = 0;
    var acumulado = dias.map(function (d) {
      linhasMes.forEach(function (l) { if (l[0] === d) { prev += l[2]; feito += l[3]; } });
      return { d: d, p: prev, e: d <= hoje ? feito : null };
    });
    var nomeMes = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"][+chave.slice(5) - 1];
    var devidas = total(2, "", true), feitas = total(3, "", true), abertas = total(4, "", true), fechadas = total(5, "", true);
    return { html: '<div class="indicadores">' + indicador("Entregas do mês", total(2), "com prazo em " + nomeMes) + indicador("Já saíram", feitas, pct(feitas, total(2)) + " do mês") +
      indicador("Venceram até aqui", devidas, feitas >= devidas ? "o que saiu cobre esse total" : (devidas - feitas) + " a mais do que saiu") + indicador("Solicitações abertas", abertas, "chegaram no mês") + indicador("Solicitações resolvidas", fechadas, "finalizadas no mês") + "</div>" +
      cartao("Entregas de " + nomeMes, '<p class="nota">Soma dia a dia. O que saiu antes de o mês começar conta no primeiro dia útil.</p>' + legenda([["total", "Previstas pelo prazo"], ["plano", "Entregues"]]) + '<div id="g-mes"></div>' +
        emTabela(["Dia", "Previstas", "Entregues"], acumulado.map(function (a) { return [dia(a.d), a.p, a.e === null ? "" : a.e]; }))) +
      '<div class="duas">' + cartao("Entregas por squad", legenda([["plano", "Entregues"], ["falta", "Falta no mês"]]) + G.barras(squads.filter(function (q) { return total(2, q); }).map(function (q) {
        var t = total(2, q), e = total(3, q, true);
        return { nome: q, href: "#/squad/" + slug(q) + "/entregas", partes: [{ c: "plano", v: e }, { c: "falta", v: t - e }], texto: e + " de " + t };
      }))) + cartao("Solicitações por squad", tabela(["Squad", "Abertas", "Resolvidas", "Saldo"], squads.map(function (q) {
        var a = total(4, q, true), f = total(5, q, true);
        return [q, a, f, (a > f ? "+" : "") + (a - f)];
      }))) + "</div>",
    depois: function () {
      G.linhas($("g-mes"), acumulado.map(function (a) { return dia(a.d); }), [{ c: "total", v: acumulado.map(function (a) { return a.p; }) }, { c: "plano", v: acumulado.map(function (a) { return a.e; }) }],
        acumulado.map(function (a) { return dia(a.d) + "\nPrevistas: " + a.p + (a.e === null ? "" : "\nEntregues: " + a.e); }), { largura: innerWidth < 700 ? 420 : 1100, rotulo: "Entregas previstas e feitas, somadas por dia" });
    } };
  }
  function dashAtencao() {
    var p = semana().paradas, esq = p.filter(function (x) { return x.esquecida; }), empresas = {}, sent = {};
    esq.forEach(function (x) { empresas[x.empresa] = true; });
    semana().sentimentos.forEach(function (x) { sent[x.sentimento] = (sent[x.sentimento] || 0) + x.conversas; });
    var ordem = ["positivo", "neutro", "negativo", "crítico"], conversas = ordem.reduce(function (t, k) { return t + (sent[k] || 0); }, 0);
    var ruins = (sent.negativo || 0) + (sent["crítico"] || 0);
    var faixas = [["até 2", 0, 2], ["3 a 5", 3, 5], ["6 a 10", 6, 10], ["11 a 20", 11, 20], ["mais de 20", 21, 999]];
    return { html: '<div class="indicadores">' + indicador("Solicitações abertas", p.length, "no fechamento") +
      indicador("Esquecidas", esq.length, "mais de 5 dias úteis sem atualização", esq.length ? "ruim" : "") +
      indicador("Mais antiga", p.length ? p[0].dias : 0, "dias úteis sem atualização") +
      indicador("Empresas afetadas", Object.keys(empresas).length, "com solicitação esquecida") +
      indicador("Conversas em alerta", ruins, "negativas ou críticas na semana", ruins ? "ruim" : "") + "</div>" +
      '<div class="duas">' + cartao("Há quanto tempo ninguém mexe", legenda([["plano", "Até 5 dias úteis"], ["depois", "Esquecida"]]) + '<div id="g-faixas"></div>') +
      cartao("Esquecidas por squad", esq.length ? G.barras(squads.map(function (s) {
        var n = conta(esq, function (x) { return x.squad === s; });
        return { nome: s, href: "#/squad/" + slug(s) + "/solicitacoes", partes: [{ c: "depois", v: n }], texto: String(n) };
      }).sort(function (a, b) { return b.partes[0].v - a.partes[0].v; })) : '<p class="vazio">Nenhuma solicitação esquecida.</p>') + "</div>" +
      '<div class="duas">' + cartao("As mais antigas sem atualização", '<div class="rolavel"><table class="itens"><thead><tr><th class="n">Dias</th><th>Solicitação</th><th>Empresa</th><th>Squad</th><th>Responsável</th></tr></thead><tbody>' +
        p.slice(0, 10).map(function (x) {
          return '<tr><td class="n"><b>' + x.dias + "</b></td><td>" + esc(x.titulo) + "</td><td>" + esc(x.empresa) + "</td><td>" + esc(x.squad) + "</td><td>" + pessoa(x.responsavel) + "</td></tr>";
        }).join("") + "</tbody></table></div>") +
      cartao("Como as conversas terminaram", conversas ? '<div class="humor">' + ordem.map(function (k) {
        return sent[k] ? '<i class="h-' + slug(k) + '" style="flex:' + sent[k] + '"></i>' : "";
      }).join("") + '</div><ul class="barras humores">' + ordem.map(function (k) {
        return '<li><span><i class="marca h-' + slug(k) + '"></i>' + k[0].toUpperCase() + k.slice(1) + "</span><b>" + (sent[k] || 0) + " (" + pct(sent[k] || 0, conversas) + ")</b></li>";
      }).join("") + '</ul><p class="nota">Leitura sorteada pelo gerador, sem modelo de IA. O projeto <a href="/index.html#projetos">de sentimento no atendimento</a> trata disso de verdade.</p>'
        : '<p class="vazio">Nenhuma conversa encerrada na semana.</p>') + "</div>",
    depois: function () {
      G.colunas($("g-faixas"), faixas.map(function (f) {
        var n = conta(p, function (x) { return x.dias >= f[1] && x.dias <= f[2]; });
        return { nome: f[0], valor: n ? String(n) : "", partes: [{ c: f[1] > 5 ? "depois" : "plano", v: n }], dica: plural(n, "solicitação", "solicitações") + "\n" + f[0] + " dias úteis sem atualização" };
      }), { rotulo: "Solicitações abertas por dias úteis sem atualização" });
    } };
  }
  function dashFila() {
    var tipo = function (t) { return dados.sla.filter(function (x) { return x.tipo === t; }); };
    var res = function (l, r) { return conta(l, function (x) { return x.resultado === r; }); };
    var a = tipo("atendimento"), s = tipo("solicitacao"), andamento = res(s, "em andamento"), fechadas = s.length - andamento, horas = [];
    for (var h = 7; h < 20; h++) {
      var nela = a.filter(function (x) { return x.hora === h; });
      if (nela.length) horas.push({ h: h, n: nela.length, fora: nela.length - res(nela, "cumpriu") });
    }
    // hora com poucos atendimentos oscila demais para ser apontada como a pior
    var pior = horas.filter(function (x) { return x.n >= 20; }).sort(function (x, y) { return y.fora / y.n - x.fora / x.n; })[0];
    return { html: '<div class="indicadores">' +
      indicador("Atendidos em até 15 minutos úteis", pct(res(a, "cumpriu"), a.length), res(a, "cumpriu") + " de " + plural(a.length, "atendimento", "atendimentos")) +
      indicador("Desistiram na fila", res(a, "sem atendimento"), "antes de alguém responder") +
      indicador("Resolvidas em até 30 horas úteis", pct(res(s, "cumpriu"), fechadas), res(s, "cumpriu") + " de " + plural(fechadas, "solicitação", "solicitações")) +
      indicador("Ainda no prazo", andamento, "solicitações abertas") + "</div>" +
      cartao("Quando a fila aperta", '<p class="nota">Parte dos atendimentos que esperou mais de 15 minutos úteis, ou desistiu, pela hora de chegada. Horas com poucos atendimentos variam muito; a contagem está na tabela.</p><div id="g-fila"></div>' +
        emTabela(["Chegada", "Atendimentos", "Acima da meta", "%"], horas.map(function (x) { return [x.h + "h", x.n, x.fora, pct(x.fora, x.n)]; }))) +
      '<div class="duas">' + [["Atendimento em até 15 minutos úteis", a], ["Solicitação em até 30 horas úteis", s]].map(function (x) {
        return cartao(x[0], legenda([["plano", "Na meta"], ["falta", "Fora da meta"]]) + G.barras(squads.map(function (q) {
          var l = x[1].filter(function (i) { return i.squad === q && i.resultado !== "em andamento"; }), ok = res(l, "cumpriu");
          return { nome: q, partes: [{ c: "plano", v: l.length ? 100 * ok / l.length : 0 }, { c: "falta", v: l.length ? 100 - 100 * ok / l.length : 0 }], texto: pct(ok, l.length) };
        })));
      }).join("") + "</div>",
    depois: function () {
      G.colunas($("g-fila"), horas.map(function (x) {
        return { nome: x.h + "h", partes: [{ c: "plano", v: 100 * x.fora / x.n }], valor: x === pior ? pct(x.fora, x.n) : "",
          dica: "Chegaram às " + x.h + "h\n" + x.fora + " de " + x.n + " acima da meta (" + pct(x.fora, x.n) + ")" };
      }), { largura: innerWidth < 700 ? 480 : 1000, unidade: "%", minimo: 10, rotulo: "Atendimentos acima da meta por hora de chegada" });
    } };
  }
  function dashRelatorio() {
    return { html: '<div class="duas">' + cartao("A mensagem de sexta", '<p class="nota">Prévia do texto que iria para o chat da liderança. Montado por regra, sem IA.</p><div class="mensagem">' + esc(semana().relatorio) + "</div>") +
      cartao("Por squad", tabela(["Squad", "Planejado", "Saiu", "%", "Entrou depois", "Saiu", "%"], semana().squads.map(function (q) {
        return [q.squad, q.planejado, q.planejado_concluido, pct(q.planejado_concluido, q.planejado), q.depois, q.depois_concluido, pct(q.depois_concluido, q.depois)];
      }))) + "</div>" };
  }

  function como() {
    var regra = function (t, d) { return "<div><dt>" + t + "</dt><dd>" + d + "</dd></div>"; };
    return { html: cabeca("Como foi feito", "Do gerador de dados até esta página.") + '<div class="duas">' +
      cartao("O caminho do dado", '<ol class="caminho"><li><b>Gerador</b> cria 40 empresas, 12 pessoas e oito semanas de trabalho, sempre iguais, a partir de uma semente fixa.</li>' +
        "<li><b>APIs simuladas</b> respondem como as documentações do Acessórias e da Huggy descrevem. Uma terceira, inventada, guarda comitês, atas, processos e comentários.</li>" +
        "<li><b>Bronze</b> guarda cada resposta como veio, em 71 cargas.</li><li><b>Silver</b> registra cada mudança de estado, com a hora em que foi vista.</li>" +
        "<li><b>Gold</b> remonta o quadro em cada momento da semana e compara o corte com o fechamento.</li></ol><p class=\"nota\">O código está no GitHub, com o link no fim do menu.</p>") + "<div>" +
      cartao("As regras", '<dl class="regras">' + regra("Corte", "9h do primeiro dia útil. Com feriado na segunda, passa para a terça.") + regra("Fechamento", "16h do último dia útil.") +
        regra("Planejado", "O que estava aberto no corte com prazo até sexta, ou solicitação sem prazo. Não muda depois.") +
        regra("Entrou depois", "O que apareceu, ou teve o prazo trazido para a semana, entre o corte e o fechamento.") +
        regra("Esquecida", "Solicitação aberta há mais de 5 dias úteis sem atualização.") +
        regra("Metas", "30 horas úteis por solicitação e 15 minutos úteis até o primeiro atendimento. São inventadas.") + "</dl>") +
      cartao("O que isto não mostra", '<ul class="caminho"><li>Os números descrevem o gerador, não um escritório de verdade.</li><li>Os prazos das obrigações são ilustrativos. Não use como calendário fiscal.</li>' +
        "<li>Trabalho adiantado, com prazo em semana futura, não entra no percentual.</li><li>Nada do que se clica aqui é gravado.</li></ul>") + "</div></div>" };
  }

  // ---------- Detalhe do item ----------
  function abrirDetalhe(id) {
    var base = semana().itens.filter(function (i) { return i.id === id; })[0];
    var i = base ? noMomento(base) : acoesDe().filter(function (a) { return a.id === id; })[0];
    if (!i) return;
    var linha = function (n, v) { return "<div><dt>" + n + "</dt><dd>" + v + "</dd></div>"; }, c = conversa(i.id);
    gaveta('<p class="linha"><span class="tipo t-' + i.tipo + '">' + TIPO[i.tipo] + "</span><small>" + i.id + '</small></p><h2 id="detalhe-titulo">' + esc(i.titulo) + "</h2>" +
      '<p class="linha">' + selo(i.letra) + atraso(i) + "</p><dl class=\"regras\">" + linha(i.comite ? "Comitê" : "Empresa", esc(i.comite ? comitePor(i.comite).nome : i.empresa)) + linha("Squad", esc(i.squad)) +
      linha("Responsável", pessoa(i.dono)) + linha("Prazo", dia(i.prazo)) + (i.prioridade ? linha("Prioridade", prioridade(i.prioridade)) : "") +
      (base ? linha("Origem", i.depois ? "Entrou depois, visto em " + dia(base.entrou_em) + " às " + hora(base.entrou_em) : "Planejado no corte" + (base.veio_da_anterior ? ", veio da semana anterior" : "")) + linha("No fechamento", esc(base.situacao)) : "") + "</dl>" +
      (base ? "<h3>Durante a semana</h3><ol class=\"trilha\">" + semana().momentos.map(function (m, n) {
        var l = base.andamento[n];
        return '<li class="' + (n === estado.m ? "atual" : "") + '"><span>' + diaSemana(m) + " " + hora(m) + "</span>" + (l === "-" ? "<small>ainda não estava aqui</small>" : selo(l)) + "</li>";
      }).join("") + "</ol>" : "") + "<h3>Conversa do time</h3>" + (c.length ? '<ol class="conversa">' + c.map(function (f) {
        return "<li>" + pessoa(f[0]) + "<small>" + dia(f[2]) + " às " + f[2].slice(11, 16) + "</small><p>" + esc(f[1]) + "</p></li>";
      }).join("") + "</ol>" : '<p class="vazio">Ninguém comentou até este momento.</p>'));
  }
  function gaveta(html) {
    var d = $("detalhe");
    d.innerHTML = '<div class="gaveta"><button type="button" class="icone" id="fechar" aria-label="Fechar">×</button>' + html + "</div>";
    if (!d.open) d.showModal();
    d.scrollTop = 0;
    $("fechar").addEventListener("click", function () { d.close(); });
  }

  // ---------- Menu, relógio e rotas ----------
  function menu(rota) {
    var ponto = function (href, nome, n, cor, oque) {
      oque = oque || "atrasados";
      var ativo = rota.split("/").slice(0, href.split("/")[0] === "squad" || href.split("/")[0] === "comite" ? 2 : 1).join("/");
      var alvo = href.split("/").slice(0, ativo.split("/").length).join("/");
      return '<li><a href="#/' + href + '"' + (ativo === alvo ? ' aria-current="page"' : "") + ">" + (cor !== undefined ? '<i class="ponto p' + cor + '" aria-hidden="true"></i>' : "") + nome +
        (n ? '<b title="' + oque + '" aria-label="' + n + " " + oque + '">' + n + "</b>" : "") + "</a></li>";
    };
    var lista = itens(), secao = function (t, c) { return "<h2>" + t + "</h2><ul>" + c + "</ul>"; };
    $("navegacao").innerHTML = secao("Geral", ponto("inicio", "Visão geral") + ponto("dashboards/geral", "Dashboards") + ponto("meu", "Meu kick-off") + ponto("planejamento", "Planejamento") + ponto("atas", "Central de Atas") +
        ponto("processos/painel", "Gestão de Processos", P.parados(), undefined, "parados") + ponto("wiki", "Wiki")) +
      secao("Squads", squads.map(function (s, n) { return ponto("squad/" + slug(s) + "/semana", s, conta(lista, function (i) { return i.squad === s && i.atraso; }), n); }).join("")) +
      secao("Comitês", dados.comites.map(function (c) { return ponto("comite/" + c.id + "/painel", c.nome, conta(acoesDe(c.id), function (a) { return a.atraso; })); }).join("")) + secao("Sobre", ponto("como", "Como foi feito"));
    $("relogio").textContent = quando(/^(dashboards|planejamento)/.test(rota) ? semana().fechamento : null);
  }
  function relogio(rota) {
    var mostra = !/^(como|wiki|dashboards\/fila)/.test(rota), dash = /^(dashboards|planejamento)/.test(rota);
    $("tempo").hidden = !mostra;
    $("f-semana").value = estado.semana;
    $("momentos").hidden = dash;
    $("momentos").innerHTML = semana().momentos.map(function (m, n) {
      var rotulo = n === 0 ? diaSemana(m) + " 9h" : n === semana().momentos.length - 1 ? diaSemana(m) + " 16h" : diaSemana(m) + " 18h";
      return '<button type="button" data-m="' + n + '" aria-pressed="' + (n === estado.m) + '">' + rotulo + "</button>";
    }).join("");
  }
  function mudarSemana(n) {
    estado.semana = n;
    estado.m = Math.min(estado.m, semana().momentos.length - 1);
    estado.abertas = {};
    desenhar();
  }
  function rotaAtual() {
    var p = location.hash.replace(/^#\/?/, "").split("/"), aba = p[2];
    var valida = function (lista, padrao) { return lista.indexOf(aba) < 0 ? padrao : aba; };
    if (p[0] === "squad" && squads.some(function (s) { return slug(s) === p[1]; })) return "squad/" + p[1] + "/" + valida(["painel", "semana", "solicitacoes", "entregas"], "painel");
    if (p[0] === "comite" && comitePor(p[1])) return "comite/" + p[1] + "/" + valida(["painel", "tarefas", "membros"], "painel");
    if (p[0] === "dashboards") return "dashboards/" + (["geral", "comparar", "mes", "atencao", "fila", "relatorio"].indexOf(p[1]) < 0 ? "geral" : p[1]);
    if (p[0] === "processos") return "processos/" + (["painel", "quadro", "encerrados"].indexOf(p[1]) < 0 ? "painel" : p[1]);
    if (p[0] === "atas" || p[0] === "wiki") return p[0] + (p[1] ? "/" + p[1] : "");
    return ["meu", "como", "planejamento"].indexOf(p[0]) < 0 ? "inicio" : p[0];
  }
  function desenhar() {
    var rota = rotaAtual(), p = rota.split("/"), pagina;
    if (p[0] === "squad") pagina = paginaSquad(squads.filter(function (s) { return slug(s) === p[1]; })[0], p[2]);
    else if (p[0] === "comite") pagina = paginaComite(comitePor(p[1]), p[2]);
    else if (p[0] === "dashboards") pagina = dashboards(p[1]);
    else if (P[p[0]]) pagina = P[p[0]](p[1]);
    else pagina = { inicio: inicio, meu: meu, como: como }[p[0]]();
    G.esconder();
    menu(rota);
    relogio(rota);
    $("conteudo").innerHTML = pagina.html;
    if (pagina.depois) pagina.depois();
    document.title = document.querySelector("#conteudo h1").textContent + " | Planejado x realizado";
  }
  function alternarMenu(abrir) {
    var gaveta = matchMedia("(max-width: 899px)").matches, h = $("hub").classList;
    if (gaveta) h.toggle("aberto", abrir); else h.toggle("recolhido");
    $("abrir-menu").setAttribute("aria-expanded", gaveta ? h.contains("aberto") : !h.contains("recolhido"));
  }

  $("abrir-menu").addEventListener("click", function () { alternarMenu(true); });
  $("fechar-menu").addEventListener("click", function () { alternarMenu(false); $("abrir-menu").focus(); });
  $("veu").addEventListener("click", function () { alternarMenu(false); });
  $("trocar-tema").addEventListener("click", function () {
    var r = document.documentElement, novo = r.dataset.tema === "grafite" ? "papel" : "grafite";
    r.dataset.tema = novo;
    try { localStorage.setItem("tema", novo); } catch (e) { /* sem armazenamento: só não lembra */ }
  });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && $("hub").classList.contains("aberto")) alternarMenu(false); });
  $("detalhe").addEventListener("click", function (e) { if (e.target === this) this.close(); });
  $("conteudo").addEventListener("click", function (e) { var b = e.target.closest("[data-id]"); if (b) abrirDetalhe(b.dataset.id); b = e.target.closest("[data-processo]"); if (b) P.abrirProcesso(b.dataset.processo); });
  $("f-semana").addEventListener("change", function () { mudarSemana(+this.value); });
  $("momentos").addEventListener("click", function (e) {
    var b = e.target.closest("[data-m]");
    if (!b) return;
    estado.m = +b.dataset.m;
    desenhar();
    todos("[data-m]")[estado.m].focus();
  });

  fetch("dados.json").then(function (r) {
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }).then(function (d) {
    dados = d;
    squads = d.semanas[0].squads.map(function (s) { return s.squad; });
    d.semanas.forEach(function (s) { s.itens.forEach(function (i) { if (i.responsavel && pessoas.indexOf(i.responsavel) < 0) { pessoas.push(i.responsavel); donoDo[i.responsavel] = i.squad; } }); });
    estado.pessoa = pessoas.sort()[0];
    estado.semana = d.semanas.length - 1;
    estado.m = Math.min(3, semana().momentos.length - 1); // quarta-feira: a semana no meio do caminho
    $("f-semana").innerHTML = d.semanas.map(function (s, n) { return '<option value="' + n + '">' + esc(s.rotulo) + "</option>"; }).join("");
    P = window.Paginas({ estado: estado, dados: function () { return dados; }, semana: semana, momento: momento, squads: function () { return squads; }, desenhar: desenhar, gaveta: gaveta,
      timeDe: function (s) { return pessoas.filter(function (p) { return donoDo[p] === s; }); }, comitePor: comitePor, acoesDe: acoesDe, porAtraso: porAtraso,
      dia: dia, mes: mes, diaSemana: diaSemana, somarDias: somarDias, somarMinutos: somarMinutos, quando: quando, plural: plural, conta: conta, slug: slug, TIPO: TIPO,
      cabeca: cabeca, abas: abas, cartao: cartao, indicador: indicador, legenda: legenda, linhas: linhas, pessoa: pessoa, selo: selo, prioridade: prioridade });
    desenhar();
    addEventListener("hashchange", function () {
      if (location.hash === "#conteudo") return;
      estado.abertas = {};
      estado.busca = "";
      $("hub").classList.remove("aberto");
      desenhar();
      $("conteudo").focus({ preventScroll: true });
      $("conteudo").scrollIntoView({ block: "end" });
      scrollTo(0, 0);
    });
  }).catch(function () {
    $("conteudo").innerHTML = '<p class="vazio">Não foi possível carregar os dados. Recarregue a página para tentar de novo.</p>';
  });
})();
