"""Extrai das fontes originais só as seções usadas e grava em corpus/curado/.

Os originais ficam em corpus/entrada/, fora do Git, com os nomes D01.html,
D02.pdf, D03.pdf e D04.pdf.

Uso:
    python -m rag.preparar_corpus
"""

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "corpus" / "entrada"
CURADO = RAIZ / "corpus" / "curado"
MANIFESTO = RAIZ / "corpus" / "manifesto.json"
EDICAO = "FIC EaD 2026/2"
ACESSO = "2026-12-16"

BASE_SELECAO = "https://selecao.ifms.edu.br/"
BASE_PROJETOS = (
    "https://www.ifms.edu.br/centrais-de-conteudo/documentos-institucionais/projetos-pedagogicos/"
    "projetos-pedagogicos-dos-cursos-da-educacao-a-distancia/"
    "projeto-pedagogico-do-curso-de-formacao-inicial-e-continuada-em-"
)
DOCUMENTOS = {
    "D01": {
        "titulo": "Página da seleção FIC EaD 2026/2",
        "arquivo": "D01.html",
        "url": BASE_SELECAO + "perfil/estudantes/edital-no-47-2026-formacao-inicial-e-continuada-fic-ead-2026-2",
        "versao": "sem data; ato mais recente listado em 06/08/2026",
    },
    "D02": {
        "titulo": "Projeto pedagógico de Assistente Administrativo",
        "arquivo": "D02.pdf",
        "url": BASE_PROJETOS + "assistente-administrativo-campus-campo-grande.pdf",
        "versao": "Resolução nº 43, de 19/10/2022",
    },
    "D03": {
        "titulo": "Projeto pedagógico de Operador de Computador",
        "arquivo": "D03.pdf",
        "url": BASE_PROJETOS + "operador-de-computador.pdf",
        "versao": "Resolução nº 2, de 19/01/2022",
    },
    "D04": {
        "titulo": "Edital nº 47.1/2026, retificação do horário do sorteio",
        "arquivo": "D04.pdf",
        "url": BASE_SELECAO + "edital/files/edital-no-47-2026-formacao-inicial-e-continuada-fic-ead-2026-2-"
               "edital-no-47-1-2026-retifica-o-horario-do-sorteio-eletronico.pdf",
        "versao": "06/07/2026",
    },
}

# id, documento, seção, página do PDF, marca de início, marca de fim, formato
RECORTES = [
    ("D01-geral", "D01", "Informações gerais", None, "Informações gerais", "Cronograma", "paragrafos"),
    ("D01-inscricao", "D01", "FAQ Inscrição", None, "Perguntas frequentes: INSCRIÇÃO",
     "Perguntas frequentes: SORTEIO", "perguntas"),
    ("D01-sorteio", "D01", "FAQ Sorteio", None, "Perguntas frequentes: SORTEIO",
     "Perguntas frequentes: MATRÍCULA", "perguntas"),
    ("D01-matricula", "D01", "FAQ Matrícula", None, "Perguntas frequentes: MATRÍCULA",
     "Edital traduzido em Libras", "perguntas"),
    ("D02-identificacao", "D02", "1. Identificação", 8, "1. IDENTIFICAÇÃO", "2. HISTÓRICO", "campos"),
    ("D02-matriz", "D02", "6.5 Matriz curricular", 22, "6.5 MATRIZ CURRICULAR", "6.6 EMENTAS", "tabela"),
    ("D02-avaliacao", "D02", "7. Avaliação da aprendizagem", 27, "7. AVALIAÇÃO DA APRENDIZAGEM",
     "8. INSTALAÇÕES", "texto"),
    ("D02-certificacao", "D02", "10. Certificação", 28, "10. CERTIFICAÇÃO", "11. REFERÊNCIAS", "texto"),
    ("D03-identificacao", "D03", "1 Identificação", 9, "1 IDENTIFICAÇÃO", "2 HISTÓRICOS", "campos"),
    ("D03-matriz", "D03", "6.2 Matriz curricular", 17, "6.2 MATRIZ CURRICULAR", "6.3 EMENTAS", "tabela"),
    ("D03-avaliacao", "D03", "7 Avaliação da aprendizagem", 21, "7 AVALIAÇÃO DA APRENDIZAGEM",
     "8 INSTALAÇÕES", "texto"),
    ("D03-certificacao", "D03", "10 Certificação", 22, "10 CERTIFICAÇÃO", "BIBLIOGRAFIA CONSULTADA", "texto"),
    ("D04-anterior", "D04", "Item 4.3, texto anterior", 1, "ONDE SE LÊ:", "LEIA-SE:", "texto"),
    ("D04-vigente", "D04", "Item 4.3, texto retificado", 1, "LEIA-SE:", "Campo Grande/MS", "texto"),
]

# Trechos trocados por uma retificação: continuam no corpus só para perguntas históricas.
SUBSTITUIDOS = {"D04-anterior-01": "D04-vigente-01", "D01-sorteio-03": "D04-vigente-01"}


class TextoDaPagina(HTMLParser):
    """Devolve o texto visível, com uma linha por bloco."""

    OCULTOS = {"script", "style", "template", "svg"}
    BLOCOS = {"p", "div", "li", "h1", "h2", "h3", "h4", "tr", "br"}

    def __init__(self):
        super().__init__()
        self.partes, self.oculto = [], 0

    def handle_starttag(self, tag, attrs):
        self.oculto += tag in self.OCULTOS
        if tag in self.BLOCOS:
            self.partes.append("\n")

    def handle_endtag(self, tag):
        if tag in self.OCULTOS and self.oculto:
            self.oculto -= 1

    def handle_data(self, dados):
        if not self.oculto:
            self.partes.append(dados)


def ler_html(caminho):
    leitor = TextoDaPagina()
    leitor.feed(caminho.read_text(encoding="utf-8"))
    return limpar("".join(leitor.partes))


def ler_pagina(caminho, pagina):
    import pypdfium2

    documento = pypdfium2.PdfDocument(caminho)
    try:
        return limpar(documento[pagina - 1].get_textpage().get_text_range())
    finally:
        documento.close()


def limpar(texto):
    texto = texto.replace("\r", "").replace("￾", "-").replace("​", "")
    linhas = (re.sub(r"[ \t\xa0]+", " ", linha).strip() for linha in texto.split("\n"))
    return "\n".join(linha for linha in linhas if linha)


def recortar(texto, inicio, fim):
    """Devolve o texto entre as marcas. A marca precisa abrir uma linha."""
    linhas = texto.split("\n")
    comeco = next((i for i, l in enumerate(linhas) if l.startswith(inicio)), None)
    if comeco is None:
        raise ValueError(f"marca de início não encontrada: {inicio}")
    final = next((i for i, l in enumerate(linhas) if i > comeco and l.startswith(fim)), None)
    if final is None:
        raise ValueError(f"marca de fim não encontrada: {fim}")
    return linhas[comeco + 1:final]


def em_perguntas(linhas):
    """Mantém cada pergunta junto da sua resposta."""
    grupos = []
    for linha in linhas:
        if re.match(r"\d+\.\s*\S", linha) or not grupos:
            grupos.append([linha])
        else:
            grupos[-1].append(linha)
    return ["\n".join(grupo) for grupo in grupos]


def em_campos(linhas):
    """Junta os valores quebrados em duas linhas e mantém um campo por linha."""
    campos = []
    for linha in linhas:
        if ":" in linha or not campos:
            campos.append(linha)
        else:
            campos[-1] += " " + linha
    return ["\n".join(campos)]


def em_tabela(linhas):
    """Reconstrói as linhas da matriz, qualquer que seja a ordem da extração."""
    nomes, horas, total = [], [], None
    for linha in linhas[next(i for i, l in enumerate(linhas) if l.startswith("Módulo")):]:
        if linha.lower().startswith("carga horária total"):
            total = int(re.search(r"\d+", linha).group())
        elif re.fullmatch(r"\d+h?", linha):
            horas.append(int(linha.rstrip("h")))
        elif achado := re.fullmatch(r"(Módulo .+?) (\d+)h", linha):
            nomes.append(achado[1])
            horas.append(int(achado[2]))
        elif linha.startswith("Módulo"):
            nomes.append(linha)
        else:
            nomes[-1] += " " + linha
    if len(nomes) != len(horas) or sum(horas) != total:
        raise ValueError("a soma dos módulos não confere com o total da matriz")
    corpo = [f"{nome} | {hora}" for nome, hora in zip(nomes, horas)]
    return ["\n".join(["Módulo | Carga horária (h)", *corpo, f"Carga horária total | {total}"])]


FORMATOS = {
    "paragrafos": list,
    "perguntas": em_perguntas,
    "campos": em_campos,
    "tabela": em_tabela,
    "texto": lambda linhas: [" ".join(linhas)],
}


def resumo(dados):
    return hashlib.sha256(dados).hexdigest()


def main():
    CURADO.mkdir(parents=True, exist_ok=True)
    secoes, paginas = [], {}
    for id_secao, id_doc, titulo, pagina, inicio, fim, formato in RECORTES:
        caminho = ENTRADA / DOCUMENTOS[id_doc]["arquivo"]
        if (id_doc, pagina) not in paginas:
            paginas[id_doc, pagina] = ler_pagina(caminho, pagina) if pagina else ler_html(caminho)
        blocos = FORMATOS[formato](recortar(paginas[id_doc, pagina], inicio, fim))
        conteudo = "\n\n".join(blocos) + "\n"
        (CURADO / f"{id_secao}.txt").write_text(conteudo, encoding="utf-8", newline="\n")
        secoes.append({
            "id": id_secao, "documento": id_doc, "secao": titulo, "pagina": pagina,
            "formato": formato, "arquivo": f"curado/{id_secao}.txt",
            "sha256": resumo(conteudo.encode("utf-8")), "blocos": len(blocos),
        })
        print(f"{id_secao}: {len(blocos)} bloco(s)")

    documentos = {
        id_doc: {**dados, "edicao": EDICAO, "acesso": ACESSO,
                 "sha256_original": resumo((ENTRADA / dados["arquivo"]).read_bytes())}
        for id_doc, dados in DOCUMENTOS.items()
    }
    MANIFESTO.write_text(json.dumps(
        {"documentos": documentos, "secoes": secoes, "substituidos": SUBSTITUIDOS},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
