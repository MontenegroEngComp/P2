"""Mostra a posição dos trechos esperados e as notas das consultas de desenvolvimento.

Uso:
    python -m rag.calibrar
"""

import json
from fnmatch import fnmatch

from rag.indexar import RAIZ
from rag.recuperar import HISTORICA, LIMIAR, MAX_TRECHOS, Vetorizador, carregar_indice, selecionar

CONSULTAS = RAIZ / "casos" / "consultas_desenvolvimento.json"


def main():
    consultas = json.loads(CONSULTAS.read_text(encoding="utf-8"))
    indice, vetorizar = carregar_indice(), Vetorizador()

    def ordenar(pergunta):
        vetor = vetorizar([pergunta])[0]
        return selecionar(vetor, indice["trechos"], bool(HISTORICA.search(pergunta)),
                          limiar=-1, maximo=len(indice["trechos"]))[0]

    print(f"Limiar em uso: {LIMIAR} | Máximo de trechos: {MAX_TRECHOS}\n")
    print("| Consulta | Trecho esperado | Posição | Nota | Maior nota |")
    print("| --- | --- | --- | --- | --- |")
    for consulta in consultas["com_resposta"]:
        ordem = ordenar(consulta["pergunta"])
        for esperado in consulta["esperados"]:
            posicao, trecho = next((p, t) for p, t in enumerate(ordem, 1) if fnmatch(t["id"], esperado))
            print(f"| {consulta['pergunta']} | {trecho['id']} | {posicao} | {trecho['nota']:.2f} | {ordem[0]['nota']:.2f} |")
    for consulta in consultas["sem_resposta"]:
        ordem = ordenar(consulta["pergunta"])
        print(f"| {consulta['pergunta']} | nenhum | | | {ordem[0]['nota']:.2f} ({ordem[0]['id']}) |")


if __name__ == "__main__":
    main()
