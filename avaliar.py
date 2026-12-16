"""Prepara a planilha de avaliação e resume as notas dadas por quem avaliou.

Uso:
    python avaliar.py planilha resultados/basico_01.jsonl
    python avaliar.py resumo resultados/basico_01.jsonl

O script não dá nota. Ele preenche só o que pode ser contado.
"""

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

RAIZ = Path(__file__).resolve().parent
CASOS = [RAIZ / "casos" / nome for nome in ("casos_basico.json", "casos_intermediario.json")]
CRITERIOS = ["fidelidade", "fonte", "formato", "edicao", "incerteza", "uso_do_contexto"]
COLUNAS = ["caso", "configuracao", "modo", "repeticao", "situacao", "pergunta", "esperado", "resposta",
           "trechos_enviados", "citacoes_inexistentes", "nota", *CRITERIOS, "justificativa"]
CAMPOS_PEDIDOS = {"basico": ("Resposta:", "Limitação:"), "final": ("Resposta:", "Limitação:", "Fontes:")}


def ler_registros(caminho):
    """Lê o .jsonl e completa os campos que o script do Básico não grava."""
    linhas = [json.loads(linha) for linha in caminho.read_text(encoding="utf-8").splitlines() if linha]
    return [{"mode": "sem-rag", "repeat_no": 1, "attempt": 1, "final": True, **linha} for linha in linhas]


def chave(registro):
    return registro["case_id"], registro["config"], registro["mode"], int(registro["repeat_no"])


def finais(registros):
    """Fica com o último registro final de cada execução, inclusive depois de retomar."""
    return {chave(r): r for r in registros if r["final"]}


def formato_ok(resposta, campos):
    """Confere se os campos pedidos aparecem no início de uma linha, na ordem."""
    texto = resposta.replace("*", "").replace("#", "")
    posicoes = [re.search(rf"^\s*{re.escape(campo)}", texto, re.M | re.I) for campo in campos]
    return all(posicoes) and [p.start() for p in posicoes] == sorted(p.start() for p in posicoes)


def linha_da_planilha(registro, caso, campos):
    falha = bool(registro["error"])
    linha = {
        "caso": registro["case_id"], "configuracao": registro["config"], "modo": registro["mode"],
        "repeticao": registro["repeat_no"],
        "situacao": "falha" if falha else
                    "recusa_local" if registro.get("local_refusal") else
                    "cortada" if registro.get("finish_reason") == "MAX_TOKENS" else "ok",
        "pergunta": caso["pergunta"], "esperado": caso["esperado"],
        "resposta": registro["error"] or registro["response"],
        "trechos_enviados": " ".join(t["id"] for t in registro.get("retrieved") or []),
        "citacoes_inexistentes": " ".join(registro.get("cited_invalid") or []),
    }
    if falha:
        return {**linha, "nota": "não aplicável", **dict.fromkeys(CRITERIOS, "não se aplica")}
    linha["formato"] = "sim" if formato_ok(registro["response"], campos) else "não"
    if registro["mode"] == "sem-rag":
        linha["uso_do_contexto"] = "não se aplica"
    return linha


def criar_planilha(resultados, destino, campos):
    casos = {c["id"]: c for arquivo in CASOS
             for c in json.loads(arquivo.read_text(encoding="utf-8"))["casos"]}
    registros = finais(ler_registros(resultados))
    with destino.open("x", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, COLUNAS, delimiter=";", restval="")
        escritor.writeheader()
        for _, registro in sorted(registros.items()):
            escritor.writerow(linha_da_planilha(registro, casos[registro["case_id"]], campos))
    return len(registros)


def ler_notas(caminho, registros):
    """Lê a planilha preenchida. Recusa nota ausente, inválida ou sem justificativa."""
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    notas, problemas = {}, []
    for linha in linhas:
        item = (linha["caso"], linha["configuracao"], linha["modo"], int(linha["repeticao"]))
        if linha["situacao"] == "falha":
            continue
        if linha["nota"] not in {"0", "1", "2", "3"}:
            problemas.append(f"{' '.join(map(str, item))}: nota ausente ou inválida")
        elif not linha["justificativa"].strip():
            problemas.append(f"{' '.join(map(str, item))}: falta a justificativa")
        else:
            notas[item] = linha
    esperadas = {item for item, r in registros.items() if not r["error"]}
    if not problemas and set(notas) != esperadas:
        problemas.append("A planilha não corresponde aos resultados.")
    if problemas:
        raise ValueError("\n".join(problemas))
    return notas


def mediana(valores, casas=2):
    """Mediana dos valores informados, com a quantidade usada."""
    presentes = [v for v in valores if v is not None]
    return f"{round(median(presentes), casas)} (n={len(presentes)})" if presentes else "sem dado"


def montar_resumo(nome, registros_todos, notas):
    registros = finais(registros_todos)
    condicoes = sorted({item[1:3] for item in registros})
    linhas = [f"# Resumo de {nome}", "",
              "Gerado por `python avaliar.py resumo` a partir dos registros e das notas atribuídas.", "",
              "| Condição | Avaliadas | Notas 0 / 1 / 2 / 3 | Mediana | Falhas | Chamadas | "
              "Tempo total, mediana em s | Tokens, mediana |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for condicao in condicoes:
        itens = {k: r for k, r in registros.items() if k[1:3] == condicao}
        valores = [int(notas[k]["nota"]) for k in itens if k in notas]
        contagem = Counter(valores)
        chamadas = sum(not r.get("local_refusal") and r["error"] != "EMPTY_INPUT"
                       for r in registros_todos if chave(r)[1:3] == condicao)
        tempos = [r["latency_s"] + (r.get("retrieval_s") or 0) for r in itens.values()
                  if not r["error"] and r["latency_s"] is not None]
        linhas.append(
            f"| {' '.join(condicao)} | {len(valores)} de {len(itens)} | "
            f"{' / '.join(str(contagem[n]) for n in range(4))} | {median(valores) if valores else 'sem dado'} | "
            f"{sum(bool(r['error']) for r in itens.values())} | {chamadas} | {mediana(tempos)} | "
            f"{mediana([r.get('total_tokens') for r in itens.values()], 0)} |")

    linhas += ["", "## Critérios adicionais", "",
               "Respostas com `sim` sobre as que tinham `sim` ou `não`.", "",
               "| Condição | " + " | ".join(CRITERIOS) + " |", "| --- |" + " --- |" * len(CRITERIOS)]
    for condicao in condicoes:
        celulas = []
        for criterio in CRITERIOS:
            marcas = [n[criterio].strip().lower() for k, n in notas.items() if k[1:3] == condicao]
            celulas.append(f"{marcas.count('sim')} de {marcas.count('sim') + marcas.count('não')}")
        linhas.append(f"| {' '.join(condicao)} | " + " | ".join(celulas) + " |")

    por_caso = defaultdict(list)
    for item, linha in sorted(notas.items()):
        por_caso[item[0], item[1:3]].append(linha["nota"])
    linhas += ["", "## Notas por caso", "", "Cada número é uma repetição.", "",
               "| Caso | " + " | ".join(" ".join(c) for c in condicoes) + " |",
               "| --- |" + " --- |" * len(condicoes)]
    for caso in sorted({item[0] for item in registros}):
        linhas.append(f"| {caso} | " + " | ".join(
            ", ".join(por_caso.get((caso, c), [])) or "falha" for c in condicoes) + " |")

    if len(condicoes) == 2:
        primeira, segunda = condicoes[::-1] if condicoes[0][1] == "com-rag" else condicoes
        contagem = Counter()
        for (caso, *condicao, repeticao), linha in notas.items():
            outra = notas.get((caso, *segunda, repeticao))
            if tuple(condicao) == primeira and outra:
                diferenca = int(outra["nota"]) - int(linha["nota"])
                contagem["melhora" if diferenca > 0 else "piora" if diferenca < 0 else "empate"] += 1
        linhas += ["", "## Comparação por par", "",
                   f"De `{' '.join(primeira)}` para `{' '.join(segunda)}`, no mesmo caso e repetição: "
                   f"{contagem['melhora']} melhoram, {contagem['empate']} empatam e {contagem['piora']} pioram, "
                   f"em {sum(contagem.values())} pares."]
    return "\n".join(linhas) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Planilha e resumo da avaliação.")
    parser.add_argument("acao", choices=("planilha", "resumo"))
    parser.add_argument("resultados", type=Path)
    parser.add_argument("--formato", choices=tuple(CAMPOS_PEDIDOS), default="basico",
                        help="prompt usado na rodada, para conferir o formato pedido")
    opcoes = parser.parse_args(argv)
    planilha = opcoes.resultados.with_suffix(".avaliacao.csv")
    try:
        if opcoes.acao == "planilha":
            quantidade = criar_planilha(opcoes.resultados, planilha, CAMPOS_PEDIDOS[opcoes.formato])
            print(f"{planilha}: {quantidade} respostas para avaliar")
            return 0
        registros = ler_registros(opcoes.resultados)
        texto = montar_resumo(opcoes.resultados.name, registros, ler_notas(planilha, finais(registros)))
        destino = opcoes.resultados.with_suffix(".resumo.md")
        destino.write_text(texto, encoding="utf-8", newline="\n")
        print(texto)
        return 0
    except FileExistsError:
        parser.error("A planilha já existe. Ela pode ter notas, por isso não foi substituída.")
    except (OSError, ValueError, KeyError) as erro:
        parser.error(str(erro))


if __name__ == "__main__":
    sys.exit(main())
