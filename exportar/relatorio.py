"""Texto do relatório de sexta, como iria para o chat da liderança."""
from collections import Counter
from datetime import timedelta


def periodo(segunda):
    sexta = segunda + timedelta(days=4)
    return f"{segunda:%d}{f'/{segunda:%m}' if segunda.month != sexta.month else ''} a {sexta:%d/%m}"


def _pct(parte, todo):
    return f"{100 * parte / todo:.0f}%"


def _saiu(prontos, total):
    return f"{prontos} de {total} {'saiu' if prontos == 1 else 'saíram'} ({_pct(prontos, total)})"


def montar(segunda, itens):
    titulo = f"Fechamento da semana, {periodo(segunda)}"
    if not itens:
        return f"{titulo}\n\nNenhum item na semana."

    def separar(lista):
        plano = [i for i in lista if i["origem"] == "planejado"]
        fora = [i for i in lista if i["origem"] != "planejado"]
        return plano, sum(i["concluido"] for i in plano), fora, sum(i["concluido"] for i in fora)

    plano, plano_ok, fora, fora_ok = separar(itens)
    linhas = [titulo, ""]
    if plano:
        linhas.append(f"Planejado: {_saiu(plano_ok, len(plano))}")
    if fora:
        linhas += [f"Entrou depois: {_saiu(fora_ok, len(fora))}",
                   f"{_pct(len(fora), len(itens))} dos itens da semana entraram depois do corte"]

    linhas += ["", "Por squad"]
    for squad in sorted({i["squad"] for i in itens}):
        p, p_ok, f, f_ok = separar([i for i in itens if i["squad"] == squad])
        partes = [f"planejado {p_ok} de {len(p)}"] if p else []
        partes += [f"entrou depois {f_ok} de {len(f)}"] if f else []
        linhas.append(f"• {squad}: {', '.join(partes)}")

    faltou = Counter(i["situacao"] for i in itens if not i["concluido"])
    linhas += ["", "O que não saiu"] if faltou else ["", "Nada ficou para trás."]
    linhas += [f"• {situacao.capitalize()}: {n}" for situacao, n in sorted(faltou.items(), key=lambda x: (-x[1], x[0]))]
    return "\n".join(linhas)
