"""Faz uma pergunta livre ao assistente, no terminal.

Uso:
    python perguntar.py "Qual a carga horária de Assistente Administrativo?"
    python perguntar.py "..." --modo sem-rag
    python perguntar.py "..." --so-recuperar
"""

import argparse
import sys

from executar import PERFIS, RAIZ, apresentar, ler_perfis, preparar
from executar_basico import generate, ler_credenciais
from rag.recuperar import MENSAGEM_SEM_BASE, Recuperador, conferir_citacoes, localizacao, montar_mensagem


def mostrar_trechos(enviados):
    print("\nTrechos recuperados:")
    for trecho in enviados:
        print(f"\n[{trecho['id']}] nota {trecho['nota']:.2f} | {localizacao(trecho)}")
        print(trecho["texto"])
        print(trecho["url"])


def main():
    parser = argparse.ArgumentParser(description="Consulta sobre a seleção FIC EaD 2026/2 do IFMS.")
    parser.add_argument("pergunta")
    parser.add_argument("--modo", choices=("sem-rag", "com-rag"), default="com-rag")
    parser.add_argument("--perfil", default="B")
    parser.add_argument("--so-recuperar", action="store_true", help="mostra os trechos sem chamar o modelo")
    opcoes = parser.parse_args()

    enviados = []
    try:
        perfil = ler_perfis(PERFIS)[opcoes.perfil]
        instrucoes = (RAIZ / "prompts" / "final.txt").read_text(encoding="utf-8").strip()
        entrada = preparar(opcoes.pergunta, instrucoes)
        if opcoes.modo == "com-rag" or opcoes.so_recuperar:
            enviados, _ = Recuperador()(entrada["mensagem"])
            if not enviados:
                print(MENSAGEM_SEM_BASE)
                return 0
            entrada["mensagem"] = montar_mensagem(entrada["mensagem"], enviados)
        if opcoes.so_recuperar:
            mostrar_trechos(enviados)
            return 0
        chave, _ = ler_credenciais()
    except ImportError:
        parser.error("Instale as dependências: pip install -r requirements.txt")
    except KeyError:
        parser.error("Perfil inexistente.")
    except (OSError, ValueError) as erro:
        parser.error("Escreva uma pergunta." if str(erro) == "EMPTY_INPUT" else str(erro))

    registro = generate(chave, perfil["modelo"], entrada["prompt"], entrada["mensagem"],
                        perfil["temperatura"], perfil["limite_tokens"])
    print(apresentar(registro))
    if registro["error"]:
        return 1
    if opcoes.modo == "sem-rag":
        print("\nAviso: resposta gerada sem consulta aos documentos. Não é informação oficial.")
    else:
        citados, inexistentes = conferir_citacoes(registro["response"], enviados)
        if inexistentes or not citados:
            print("\nAviso: a resposta não tem citação válida. Confira os trechos abaixo.")
        mostrar_trechos(enviados)
    print(f"\nTempo: {registro['latency_s']} s | Tokens: {registro['total_tokens']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
