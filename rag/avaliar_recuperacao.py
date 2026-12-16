"""Confere se a busca traz os trechos que cada caso precisa, sem chamar o modelo.

Uso:
    python -m rag.avaliar_recuperacao --saida resultados/recuperacao.md
"""

import argparse
import json
from fnmatch import fnmatch
from pathlib import Path

from executar import CASOS
from executar_basico import ler_casos
from rag.indexar import RAIZ
from rag.recuperar import Recuperador

ESPERADOS = RAIZ / "casos" / "trechos_esperados.json"


def avaliar(esperados, enviados):
    """Compara os trechos necessários com os enviados."""
    ids = [trecho["id"] for trecho in enviados]
    achados = [e for e in esperados if any(fnmatch(i, e) for i in ids)]
    uteis = [i for i in ids if any(fnmatch(i, e) for e in esperados)]
    return {"ids": ids, "faltando": [e for e in esperados if e not in achados],
            "achados": len(achados), "uteis": uteis,
            "primeiro": ids.index(uteis[0]) + 1 if uteis else None}


def main():
    parser = argparse.ArgumentParser(description="Avalia a recuperação nos casos do projeto.")
    parser.add_argument("--saida", type=Path, required=True)
    opcoes = parser.parse_args()
    esperados = json.loads(ESPERADOS.read_text(encoding="utf-8"))["casos"]
    recuperar = Recuperador()
    condicoes = recuperar.condicoes

    linhas = [
        "# Avaliação da recuperação", "",
        "Gerada por `python -m rag.avaliar_recuperacao`. Não envolve chamada ao modelo de linguagem.", "",
        f"Limiar {condicoes['limiar']}, até {condicoes['max_trechos']} trechos, "
        f"corpus `{condicoes['revisao_corpus']}`.", "",
        "| Caso | Necessários achados | Posição do primeiro | Trechos úteis / enviados | Faltou |",
        "| --- | --- | --- | --- | --- |",
    ]
    detalhes = ["", "## Trechos enviados por caso", ""]
    for caso in [c for arquivo in CASOS for c in ler_casos(arquivo)]:
        enviados, _ = recuperar(caso["question"])
        necessarios = esperados[caso["id"]]
        resultado = avaliar(necessarios, enviados)
        achados = f"{resultado['achados']} de {len(necessarios)}" if necessarios else "nenhum era necessário"
        linhas.append(
            f"| {caso['id']} | {achados} | {resultado['primeiro'] or '-'} | "
            f"{len(resultado['uteis'])} / {len(enviados)} | {', '.join(resultado['faltando']) or '-'} |")
        lista = ", ".join(f"{t['id']} ({t['nota']:.2f})" for t in enviados) or "nenhum: recusa local"
        detalhes.append(f"- **{caso['id']}:** {lista}")
    opcoes.saida.write_text("\n".join(linhas + detalhes) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(linhas + detalhes))


if __name__ == "__main__":
    main()
