"""Confere a estrutura dos casos e informa quais gabaritos faltam confirmar.

Uso:
    python scripts/validar_casos.py
    python scripts/validar_casos.py --exigir-confirmados
"""

import argparse
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CASOS = [RAIZ / "casos" / nome for nome in ("casos_basico.json", "casos_intermediario.json")]
FONTES = RAIZ / "corpus" / "fontes.md"

TIPOS = {"direta", "combinada", "ambigua", "ausente", "fora_do_escopo", "inducao", "recusa"}
SITUACOES = {"pendente", "confirmado"}
MINIMO_DE_CASOS = 6


def ler_fontes(caminho):
    """Devolve os identificadores das fontes descritas em títulos como '## D01'."""
    texto = caminho.read_text(encoding="utf-8")
    return set(re.findall(r"^## (D\d{2})\b", texto, re.MULTILINE))


def validar_caso(caso, fontes_conhecidas):
    """Devolve a lista de problemas encontrados em um caso."""
    if not isinstance(caso, dict):
        return ["o caso deve ser um objeto"]

    problemas = []
    for campo in ("id", "pergunta", "esperado"):
        valor = caso.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            problemas.append(f"campo '{campo}' ausente ou vazio")

    for campo, aceitos in (("tipo", TIPOS), ("situacao", SITUACOES)):
        if caso.get(campo) not in aceitos:
            problemas.append(f"campo '{campo}' deve ser um destes: {', '.join(sorted(aceitos))}")

    fontes = caso.get("fontes")
    if fontes == [] and caso.get("tipo") == "fora_do_escopo":
        return problemas
    if not isinstance(fontes, list) or not fontes:
        problemas.append("campo 'fontes' ausente ou vazio")
        return problemas

    for fonte in fontes:
        if not isinstance(fonte, dict) or not fonte.get("local"):
            problemas.append("cada fonte precisa de 'id' e 'local'")
        elif fonte.get("id") not in fontes_conhecidas:
            problemas.append(f"fonte '{fonte.get('id')}' não está em corpus/fontes.md")
    return problemas


def main():
    parser = argparse.ArgumentParser(description="Valida os casos de teste.")
    parser.add_argument("--casos", type=Path, nargs="+", default=CASOS, help="arquivos de casos")
    parser.add_argument(
        "--exigir-confirmados",
        action="store_true",
        help="falha se algum gabarito ainda estiver pendente",
    )
    opcoes = parser.parse_args()

    try:
        arquivos = [json.loads(caminho.read_text(encoding="utf-8")) for caminho in opcoes.casos]
        fontes_conhecidas = ler_fontes(FONTES)
    except (OSError, ValueError) as erro:
        print(f"Não foi possível ler os arquivos: {erro}")
        return 1

    casos = []
    for caminho, dados in zip(opcoes.casos, arquivos):
        lista = dados.get("casos") if isinstance(dados, dict) else None
        if not isinstance(lista, list):
            print(f"{caminho}: o arquivo precisa ter uma lista em 'casos'.")
            return 1
        casos.extend(lista)

    total_de_problemas = 0
    if len(casos) < MINIMO_DE_CASOS:
        print(f"São necessários pelo menos {MINIMO_DE_CASOS} casos; há {len(casos)}.")
        total_de_problemas += 1

    vistos = set()
    pendentes = []
    for posicao, caso in enumerate(casos, start=1):
        problemas = validar_caso(caso, fontes_conhecidas)
        identificador = caso.get("id") if isinstance(caso, dict) else None
        nome = str(identificador or f"posição {posicao}")
        if nome in vistos:
            problemas.append("identificador repetido")
        vistos.add(nome)
        if isinstance(caso, dict) and caso.get("situacao") == "pendente":
            pendentes.append(nome)
        for problema in problemas:
            print(f"{nome}: {problema}")
        total_de_problemas += len(problemas)

    print(f"Casos: {len(casos)} | Problemas: {total_de_problemas} | Pendentes: {len(pendentes)}")
    if pendentes:
        print(f"Gabarito a confirmar na fonte original: {', '.join(pendentes)}")

    if total_de_problemas or (opcoes.exigir_confirmados and pendentes):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
