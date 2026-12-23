// Planejamento, Central de Atas, Gestão de Processos e Wiki. Recebe do app.js as peças comuns.
window.Paginas = function (h) {
  "use strict";
  var G = window.Graficos, esc = G.esc, plural = h.plural, conta = h.conta, slug = h.slug;
  var $ = function (id) { return document.getElementById(id); };
  var PARADO = 5, LIMITE = 12;
  var filtro = { ata: "", grupo: "", processo: "", tipo: "", por: "espera", wiki: "", squad: "", recorte: "todos", tudo: false };
  var mudancas = {}; // planejamento: só na memória desta visita

  function opcao(valor, nome, atual) { return '<option value="' + esc(valor) + '"' + (valor === atual ? " selected" : "") + ">" + esc(nome) + "</option>"; }
  function botoes(campo, nome, atual, lista) {
    return '<div class="opcoes" role="group" aria-label="' + nome + '">' + lista.map(function (o) {
      return '<button type="button" data-campo="' + campo + '" data-valor="' + o[0] + '" aria-pressed="' + (o[0] === atual) + '">' + o[1] + "</button>";
    }).join("") + "</div>";
  }
  function ligarBotoes(refazer) {
    Array.prototype.forEach.call(document.querySelectorAll("[data-campo]"), function (b) {
      b.addEventListener("click", function () {
        filtro[b.dataset.campo] = b.dataset.valor;
        Array.prototype.forEach.call(b.parentNode.children, function (o) { o.setAttribute("aria-pressed", o === b); });
        refazer();
      });
    });
  }
  function ligarCampo(id, campo, refazer) {
    $(id).addEventListener(id.indexOf("busca") === 0 ? "input" : "change", function () { filtro[campo] = this.value; refazer(); });
  }

  // ---------- Central de Atas ----------
  function fimDa(a) { return a.duracao ? h.somarMinutos(a.inicio, a.duracao) : "9"; }
  function atasVisiveis() {
    var agora = h.momento();
    return h.dados().atas.filter(function (a) { return h.somarDias(a.inicio, -7) <= agora.slice(0, 10); }).map(function (a) {
      return { a: a, feita: fimDa(a) <= agora, grupo: a.tipo === "comite" ? h.comitePor(a.grupo).nome : a.grupo };
    });
  }
  function linhaAta(v, atual) {
    var a = v.a;
    return '<li><a href="#/atas/' + a.id + '"' + (a.id === atual ? ' aria-current="true"' : "") + '><span class="data"><b>' + a.inicio.slice(8, 10) + "</b>" + h.mes(a.inicio) + "</span><span><b>" + esc(a.titulo) + "</b><small>" +
      h.diaSemana(a.inicio) + ", " + a.inicio.slice(11, 16) + (v.feita ? ", " + plural(a.pautas.length, "pauta", "pautas") : "") + "</small></span>" + (v.feita ? "" : '<span class="selo s-f">Agendada</span>') + "</a></li>";
  }
  function detalheAta(v) {
    if (!v) return '<p class="vazio">Nenhuma ata neste momento.</p>';
    var a = v.a, comite = a.tipo === "comite", semana = h.dados().semanas.filter(function (s) { return a.inicio.slice(0, 10) >= s.id && a.inicio.slice(0, 10) <= h.somarDias(s.id, 4); })[0];
    var ligacao = "";
    if (comite) {
      var acoes = h.acoesDe(a.grupo).filter(function (x) { return x.aberto; });
      ligacao = "<h3>Ações abertas do comitê</h3>" + h.linhas(acoes.sort(h.porAtraso).slice(0, 5), "Nenhuma ação aberta neste momento.") + '<p><a class="ver" href="#/comite/' + a.grupo + '/tarefas">Ver todas as ações</a></p>';
    } else if (semana && v.feita) {
      var r = semana.squads.filter(function (s) { return s.squad === a.grupo; })[0];
      ligacao = "<h3>A semana que saiu daqui</h3><p>" + plural(r.planejado, "item planejado", "itens planejados") + " para a semana de " + semana.rotulo + ', ' + r.veio_da_anterior + ' vindos da anterior. <a class="ver" href="#/squad/' + slug(a.grupo) + '/semana">Abrir o quadro do squad</a></p>';
    }
    return '<p class="linha"><span class="selo ' + (v.feita ? "s-k" : "s-f") + '">' + (v.feita ? "Realizada" : "Agendada") + "</span></p><h2>" + esc(a.titulo) + '</h2><p class="nota">' + h.quando(a.inicio, true) + (v.feita ? ", " + a.duracao + " minutos" : "") + "</p>" +
      "<h3>" + (v.feita ? "Quem participou" : "Convidados") + '</h3><p class="time">' + a.participantes.map(h.pessoa).join("") + "</p>" +
      "<h3>Pautas e decisões</h3>" + (v.feita ? '<ol class="pautas">' + a.pautas.map(function (p) {
        return "<li><b>" + esc(p.titulo) + "</b><p>" + esc(p.decisao) + "</p>" + h.pessoa(p.responsavel) + "</li>";
      }).join("") + "</ol>" : '<p class="vazio">A ata aparece aqui depois da reunião.</p>') + ligacao;
  }
  function atas(id) {
    var todas = atasVisiveis(), escolhida = todas.filter(function (v) { return String(v.a.id) === id; })[0];
    var grupos = todas.map(function (v) { return v.grupo; }).filter(function (g, n, l) { return l.indexOf(g) === n; }).sort();
    if (grupos.indexOf(filtro.grupo) < 0) filtro.grupo = "";
    var atual = escolhida || todas.filter(function (v) { return v.feita; }).slice(-1)[0] || todas[0];
    var lista = function () {
      var busca = slug(filtro.ata.trim());
      var l = todas.filter(function (v) {
        var texto = v.a.titulo + " " + v.a.participantes.join(" ") + (v.feita ? " " + v.a.pautas.map(function (p) { return p.titulo + " " + p.decisao; }).join(" ") : "");
        return (!filtro.grupo || v.grupo === filtro.grupo) && (!busca || slug(texto).indexOf(busca) >= 0);
      });
      var futuras = l.filter(function (v) { return !v.feita; }), feitas = l.filter(function (v) { return v.feita; }).reverse();
      var bloco = function (t, x) { return x.length ? "<h2>" + t + " <small>" + x.length + '</small></h2><ul class="fichas">' + x.map(function (v) { return linhaAta(v, atual.a.id); }).join("") + "</ul>" : ""; };
      $("lista-atas").innerHTML = bloco("Próximas", futuras) + bloco("Realizadas", feitas) || '<p class="vazio">Nenhuma ata com esse filtro.</p>';
    };
    return { html: h.cabeca("Central de Atas", "Kick-offs dos squads e reuniões dos comitês, até " + h.quando() + ".") +
      '<div class="ferramentas"><input type="search" id="busca-ata" placeholder="Buscar pauta, decisão ou pessoa" aria-label="Buscar nas atas" value="' + esc(filtro.ata) + '"><select id="f-grupo" aria-label="Squad ou comitê">' +
      opcao("", "Todos os squads e comitês", filtro.grupo) + grupos.map(function (g) { return opcao(g, g, filtro.grupo); }).join("") + "</select></div>" +
      '<div class="mestre' + (escolhida ? " aberto" : "") + '"><div class="lado cartao" id="lista-atas"></div><article class="cartao leitura"><a class="voltar" href="#/atas">Voltar para as atas</a>' + detalheAta(atual) + "</article></div>",
    depois: function () {
      ligarCampo("busca-ata", "ata", lista);
      ligarCampo("f-grupo", "grupo", lista);
      lista();
      var marcada = document.querySelector("#lista-atas [aria-current]");
      if (marcada) $("lista-atas").scrollTop = marcada.offsetTop - 80;
    } };
  }

  // ---------- Gestão de Processos ----------
  function processosAgora() {
    var agora = h.semana().processos;
    return h.dados().processos.map(function (p) {
      var v = (agora[p.id] || [])[h.estado.m];
      if (!v) return null;
      var etapa = p.passos[v[0] - 1];
      return { p: p, etapa: v[0], nome: etapa ? etapa[0] : "Concluído", espera: etapa ? etapa[1] : "Concluído", dias: v[1], ativo: !!etapa, parado: !!etapa && v[1] > PARADO };
    }).filter(Boolean);
  }
  function porParado(a, b) { return b.dias - a.dias || a.p.id - b.p.id; }
  function avisoParado(x) { return '<span class="' + (x.parado ? "atraso" : "tipo") + '">' + (x.dias ? plural(x.dias, "dia parado", "dias parados") : "Andou hoje") + "</span>"; }
  function progresso(x) {
    var n = x.p.passos.length, feito = x.ativo ? x.etapa - 1 : n;
    return '<span class="progresso" role="img" aria-label="' + feito + " de " + n + ' etapas concluídas">' + x.p.passos.map(function (_, i) { return "<i" + (i < feito ? ' class="ok"' : "") + "></i>"; }).join("") + "</span>";
  }
  function cartaoProcesso(x) {
    return '<button type="button" class="item' + (x.ativo ? "" : " feito") + '" data-processo="' + x.p.id + '"><span class="linha"><span class="tipo">' + esc(x.p.tipo) + "</span><small>P-" + x.p.id + "</small></span><b>" + esc(x.p.empresa) + "</b>" + progresso(x) +
      "<small>" + (x.ativo ? "Etapa " + x.etapa + " de " + x.p.passos.length + ": " + esc(x.nome) : "Todas as etapas concluídas") + "</small>" + '<span class="linha">' + h.pessoa(x.p.responsavel) + (x.ativo ? avisoParado(x) : "") + "</span></button>";
  }
  function linhasProcesso(l, vazio) {
    return l.length ? '<ul class="linhas">' + l.map(function (x) {
      return '<li><button type="button" data-processo="' + x.p.id + '"><span><b>' + esc(x.p.empresa) + "</b><small>" + esc(x.p.tipo) + ", etapa: " + esc(x.nome) + ", com " + esc(x.p.responsavel) + "</small></span>" + (x.ativo ? avisoParado(x) : "") + "</button></li>";
    }).join("") + "</ul>" : '<p class="vazio">' + vazio + "</p>";
  }
  function agrupar(lista, campo) {
    var g = {};
    lista.forEach(function (x) { var k = campo(x); (g[k] = g[k] || []).push(x); });
    return Object.keys(g).sort(function (a, b) { return g[b].length - g[a].length || a.localeCompare(b); }).map(function (k) { return { nome: k, l: g[k] }; });
  }
  function processos(aba) {
    var todos = processosAgora().sort(porParado), ativos = todos.filter(function (x) { return x.ativo; }), prontos = todos.filter(function (x) { return !x.ativo; });
    var topo = h.cabeca("Gestão de Processos", "Aberturas, alterações e encerramentos de empresas, em " + h.quando() + ".") +
      h.abas("processos", aba, [["painel", "Painel"], ["quadro", "Quadro"], ["encerrados", "Encerrados"]]);
    if (aba === "painel") {
      var barras = function (grupos) {
        return h.legenda([["plano", "Andando"], ["depois", "Parado há mais de 5 dias úteis"]]) + G.barras(grupos.map(function (g) {
          var p = conta(g.l, function (x) { return x.parado; });
          return { nome: g.nome, partes: [{ c: "plano", v: g.l.length - p }, { c: "depois", v: p }], texto: String(g.l.length) };
        }));
      };
      var parados = ativos.filter(function (x) { return x.parado; }), espera = function (q) { return conta(ativos, function (x) { return x.espera === q; }); };
      return { html: topo + '<div class="indicadores">' + h.indicador("Processos ativos", ativos.length, prontos.length + " já concluídos") +
        h.indicador("Parados", parados.length, "há mais de 5 dias úteis", parados.length ? "ruim" : "") + h.indicador("Com o escritório", espera("Escritório"), "dependem do time") +
        h.indicador("Com o cliente", espera("Cliente"), "esperam resposta") + h.indicador("Com um órgão", espera("Órgão"), "esperam análise") + "</div>" +
        (ativos.length ? '<div class="duas">' + h.cartao("Em que etapa estão", barras(agrupar(ativos, function (x) { return x.nome; }))) + h.cartao("Há mais tempo sem andar", linhasProcesso(ativos.slice(0, 6), "")) + "</div>" +
          '<div class="duas">' + h.cartao("Por tipo de processo", barras(agrupar(ativos, function (x) { return x.p.tipo; }))) + h.cartao("Por responsável", barras(agrupar(ativos, function (x) { return x.p.responsavel; }))) + "</div>"
          : '<p class="vazio">Nenhum processo ativo neste momento.</p>') };
    }
    if (aba === "encerrados") {
      return { html: topo + h.cartao("Concluídos até aqui", linhasProcesso(prontos.sort(function (a, b) { return a.dias - b.dias || a.p.id - b.p.id; }), "Nenhum processo concluído neste momento."), "<b>" + prontos.length + "</b>") };
    }
    var tipos = h.dados().processos.map(function (p) { return p.tipo; }).filter(function (t, n, l) { return l.indexOf(t) === n; }).sort();
    var refazer = function () {
      var busca = slug(filtro.processo.trim());
      var l = todos.filter(function (x) { return (!filtro.tipo || x.p.tipo === filtro.tipo) && (!busca || slug(x.p.empresa + " " + x.p.tipo + " " + x.p.responsavel + " p-" + x.p.id).indexOf(busca) >= 0); });
      var ativosAqui = l.filter(function (x) { return x.ativo; });
      var cols = filtro.por === "tipo" ? tipos.map(function (t) { return { nome: t, l: ativosAqui.filter(function (x) { return x.p.tipo === t; }) }; })
        : ["Escritório", "Cliente", "Órgão"].map(function (q) { return { nome: q, nota: "precisa agir", l: ativosAqui.filter(function (x) { return x.espera === q; }) }; });
      if (filtro.por === "espera") cols.push({ nome: "Concluídos", nota: "os mais recentes", l: l.filter(function (x) { return !x.ativo; }).sort(function (a, b) { return a.dias - b.dias; }), corta: 4 });
      $("contagem").textContent = plural(ativosAqui.length, "processo ativo", "processos ativos");
      $("quadro").innerHTML = cols.map(function (c) {
        return '<section class="coluna"><h3>' + esc(c.nome) + (c.nota ? " <small>" + c.nota + "</small>" : "") + "<b>" + c.l.length + "</b></h3>" + c.l.slice(0, c.corta || 99).map(cartaoProcesso).join("") + "</section>";
      }).join("");
    };
    return { html: topo + '<div class="ferramentas"><input type="search" id="busca-processo" placeholder="Buscar empresa, tipo ou pessoa" aria-label="Buscar processo" value="' + esc(filtro.processo) + '"><select id="f-tipo" aria-label="Tipo de processo">' +
      opcao("", "Todos os tipos", filtro.tipo) + tipos.map(function (t) { return opcao(t, t, filtro.tipo); }).join("") + "</select>" + botoes("por", "Agrupar por", filtro.por, [["espera", "Quem precisa agir"], ["tipo", "Tipo"]]) +
      '</div><p class="contagem" id="contagem" role="status"></p><div id="quadro" class="quadro"></div>',
    depois: function () { ligarCampo("busca-processo", "processo", refazer); ligarCampo("f-tipo", "tipo", refazer); ligarBotoes(refazer); refazer(); } };
  }
  function abrirProcesso(id) {
    var x = processosAgora().filter(function (y) { return y.p.id === +id; })[0];
    if (!x) return;
    var linha = function (n, v) { return "<div><dt>" + n + "</dt><dd>" + v + "</dd></div>"; };
    h.gaveta('<p class="linha"><span class="tipo">' + esc(x.p.tipo) + "</span><small>P-" + x.p.id + '</small></p><h2 id="detalhe-titulo">' + esc(x.p.empresa) + '</h2><p class="linha">' + (x.ativo ? '<span class="selo s-f">Em andamento</span>' + avisoParado(x) : '<span class="selo s-k">Concluído</span>') + "</p>" +
      '<dl class="regras">' + linha("Responsável", h.pessoa(x.p.responsavel)) + linha("Squad", esc(x.p.squad)) + linha("Começou em", h.dia(x.p.inicio)) + (x.ativo ? linha("Quem precisa agir", esc(x.espera)) : "") + "</dl>" +
      '<h3>Etapas</h3><ol class="trilha">' + x.p.passos.map(function (p, n) {
        var feita = !x.ativo || n < x.etapa - 1, aqui = x.ativo && n === x.etapa - 1;
        return '<li class="' + (aqui ? "atual" : "") + '"><span>' + esc(p[0]) + "<small> " + esc(p[1]) + "</small></span>" + (feita ? '<span class="selo s-k">Feita</span>' : aqui ? '<span class="selo s-f">Agora</span>' : "<small>Depois</small>") + "</li>";
      }).join("") + "</ol>");
  }

  // ---------- Planejamento ----------
  function planejamento() {
    var s = h.semana(), segunda = h.somarDias(s.id, 7), sexta = h.somarDias(s.id, 11), hoje = s.fechamento.slice(0, 10);
    var quantos = function (q) { return conta(s.proxima, function (i) { return i.squad === q; }); };
    if (!filtro.squad) filtro.squad = h.squads().slice().sort(function (a, b) { return quantos(b) - quantos(a); })[0];
    var nivel = { "Muito alta": 3, "Alta": 2 };
    var itens = s.proxima.filter(function (i) { return i.squad === filtro.squad; }).map(function (i) {
      var m = mudancas[s.id + i.id] || {};
      return { i: i, dono: m.dono === undefined ? i.responsavel : m.dono, dia: m.dia || i.prazo, mudou: !!mudancas[s.id + i.id], vencido: i.prazo && i.prazo <= hoje, alta: nivel[i.prioridade] || 0 };
    }).sort(function (a, b) {
      return (b.vencido ? 1 : 0) - (a.vencido ? 1 : 0) || b.alta - a.alta || (a.i.prazo || "9").localeCompare(b.i.prazo || "9") || a.i.id.localeCompare(b.i.id);
    });
    var time = h.timeDe(filtro.squad), dias = [0, 1, 2, 3, 4].map(function (n) { return h.somarDias(segunda, n); });
    var recortes = { todos: function () { return true; }, vencidos: function (x) { return x.vencido; }, alta: function (x) { return x.alta; }, "sem-dono": function (x) { return !x.dono; }, cliente: function (x) { return x.i.andamento === "c"; } };
    var nomes = [["todos", "Todos"], ["vencidos", "Vencidos"], ["alta", "Prioridade alta"], ["sem-dono", "Sem responsável"], ["cliente", "Aguardando cliente"]];
    var vistos = itens.filter(recortes[filtro.recorte]), mostra = filtro.tudo ? vistos : vistos.slice(0, LIMITE), feitas = conta(itens, function (x) { return x.mudou; });
    var colunas = [{ nome: "Antes", f: function (x) { return x.dia && x.dia < segunda; } }].concat(dias.map(function (d) {
      return { nome: h.diaSemana(d) + " " + h.dia(d), f: function (x) { return x.dia === d; } };
    })).concat({ nome: "Sem prazo", f: function (x) { return !x.dia; } });
    var gente = time.concat(itens.some(function (x) { return !x.dono; }) ? [null] : []);
    var maior = Math.max.apply(null, gente.map(function (p) { return Math.max.apply(null, colunas.map(function (c) { return conta(itens, function (x) { return x.dono === p && c.f(x); }); })); }).concat(1));
    var grade = '<div class="rolavel"><table class="calor"><thead><tr><th>Pessoa</th>' + colunas.map(function (c) { return "<th>" + c.nome + "</th>"; }).join("") + "<th>Total</th></tr></thead><tbody>" + gente.map(function (p) {
      var dela = itens.filter(function (x) { return x.dono === p; });
      return '<tr><th scope="row">' + h.pessoa(p) + "</th>" + colunas.map(function (c) {
        var n = conta(dela, c.f);
        return '<td style="--n:' + Math.round(45 * n / maior) + '%">' + (n || "") + "</td>";
      }).join("") + "<td><b>" + dela.length + "</b></td></tr>";
    }).join("") + "</tbody></table></div>";
    var seletor = function (x) {
      return '<select data-item="' + x.i.id + '" data-que="dono" aria-label="Responsável por ' + esc(x.i.titulo) + '">' + (x.i.responsavel ? "" : opcao("", "Sem responsável", x.dono || "")) +
        time.concat(x.i.responsavel && time.indexOf(x.i.responsavel) < 0 ? [x.i.responsavel] : []).map(function (p) { return opcao(p, p, x.dono); }).join("") + "</select>" +
        '<select data-item="' + x.i.id + '" data-que="dia" aria-label="Dia de ' + esc(x.i.titulo) + '">' + (dias.indexOf(x.dia) < 0 ? opcao("", x.dia ? h.dia(x.dia) : "Sem prazo", "") : "") +
        dias.map(function (d) { return opcao(d, h.diaSemana(d) + " " + h.dia(d), x.dia); }).join("") + "</select>";
    };
    return { html: h.cabeca("Planejamento", "A semana de " + h.dia(segunda) + " a " + h.dia(sexta) + ", com o que já se sabia no fechamento da anterior.") +
      '<div class="ferramentas"><select id="f-squad" aria-label="Squad">' + h.squads().map(function (q) { return opcao(q, q, filtro.squad); }).join("") + "</select>" + botoes("recorte", "Recorte", filtro.recorte, nomes) + "</div>" +
      '<div class="indicadores">' + h.indicador("Para a semana", itens.length, "itens abertos") + h.indicador("Já vencidos", conta(itens, recortes.vencidos), "começam a semana atrasados", conta(itens, recortes.vencidos) ? "ruim" : "") +
      h.indicador("Prioridade alta", conta(itens, recortes.alta), "alta ou muito alta") + h.indicador("Sem responsável", conta(itens, recortes["sem-dono"]), "precisam de dono") + "</div>" +
      h.cartao("Carga por pessoa e dia", '<p class="nota">Mude o responsável ou o dia de um item na lista abaixo e veja a carga se ajustar. É uma simulação: nada fica gravado.</p>' + grade, feitas ? '<button type="button" class="ver" id="desfazer">Desfazer ' + plural(feitas, "mudança", "mudanças") + "</button>" : "") +
      h.cartao("O que entra na semana", '<p class="nota">Ordem sugerida: primeiro o que venceu, depois a prioridade e o prazo.</p>' + (mostra.length ? '<ul class="linhas planejar">' + mostra.map(function (x) {
        return "<li" + (x.mudou ? ' class="mudou"' : "") + "><span><b>" + esc(x.i.titulo) + "</b><small>" + h.TIPO[x.i.tipo] + ", " + esc(x.i.comite ? h.comitePor(x.i.comite).nome : x.i.empresa) + '</small></span><span class="selos">' + (x.vencido ? '<span class="atraso">Venceu em ' + h.dia(x.i.prazo) + "</span>" : "") + h.prioridade(x.i.prioridade) + h.selo(x.i.andamento) + '</span><span class="escolhas">' + seletor(x) + "</span></li>";
      }).join("") + "</ul>" : '<p class="vazio">Nada neste recorte.</p>') + (vistos.length > mostra.length ? '<button type="button" class="mais" id="ver-tudo">Ver mais ' + (vistos.length - mostra.length) + "</button>" : ""), "<b>" + vistos.length + "</b>"),
    depois: function () {
      $("f-squad").addEventListener("change", function () { filtro.squad = this.value; filtro.tudo = false; h.desenhar(); $("f-squad").focus(); });
      ligarBotoes(function () { filtro.tudo = false; h.desenhar(); document.querySelector('[data-valor="' + filtro.recorte + '"]').focus(); });
      if ($("ver-tudo")) $("ver-tudo").addEventListener("click", function () { filtro.tudo = true; h.desenhar(); });
      if ($("desfazer")) $("desfazer").addEventListener("click", function () { itens.forEach(function (x) { delete mudancas[s.id + x.i.id]; }); h.desenhar(); $("conteudo").focus({ preventScroll: true }); });
      Array.prototype.forEach.call(document.querySelectorAll("[data-item]"), function (c) {
        c.addEventListener("change", function () {
          var m = mudancas[s.id + c.dataset.item] = mudancas[s.id + c.dataset.item] || {};
          m[c.dataset.que] = c.value || null;
          var y = scrollY;
          h.desenhar();
          scrollTo(0, y);
          var volta = document.querySelector('[data-item="' + c.dataset.item + '"][data-que="' + c.dataset.que + '"]');
          if (volta) volta.focus({ preventScroll: true });
        });
      });
    } };
  }

  // ---------- Wiki ----------
  function wiki(id) {
    var artigo = window.Wiki.filter(function (a) { return a.id === id; })[0], atual = artigo || window.Wiki[0];
    var lista = function () {
      var busca = slug(filtro.wiki.trim()), secao = "", html = "";
      window.Wiki.filter(function (a) { return !busca || slug(a.titulo + " " + a.html.replace(/<[^>]+>/g, " ")).indexOf(busca) >= 0; }).forEach(function (a) {
        if (a.secao !== secao) { html += (secao ? "</ul>" : "") + "<h2>" + a.secao + '</h2><ul class="fichas">'; secao = a.secao; }
        html += '<li><a href="#/wiki/' + a.id + '"' + (a === atual ? ' aria-current="true"' : "") + "><b>" + a.titulo + "</b></a></li>";
      });
      $("lista-wiki").innerHTML = html ? html + "</ul>" : '<p class="vazio">Nenhum texto com essa busca.</p>';
    };
    return { html: h.cabeca("Wiki", "Combinados e rotinas do escritório fictício.") +
      '<div class="ferramentas"><input type="search" id="busca-wiki" placeholder="Buscar na wiki" aria-label="Buscar na wiki" value="' + esc(filtro.wiki) + '"></div>' +
      '<div class="mestre' + (artigo ? " aberto" : "") + '"><div class="lado cartao" id="lista-wiki"></div><article class="cartao leitura texto"><a class="voltar" href="#/wiki">Voltar para os textos</a><p class="nota">' + atual.secao + "</p><h2>" + atual.titulo + "</h2>" + atual.html + "</article></div>",
    depois: function () { ligarCampo("busca-wiki", "wiki", lista); lista(); } };
  }

  return { atas: atas, processos: processos, planejamento: planejamento, wiki: wiki, abrirProcesso: abrirProcesso,
    parados: function () { return conta(processosAgora(), function (x) { return x.parado; }); } };
};
