"""Busca trechos no índice e monta o contexto enviado ao modelo."""

import json
import re

from rag.indexar import CORPUS, INDICE, MODELO, REVISAO, Vetorizador, ler_corpus, revisao_do_corpus

MAX_TRECHOS = 6
LIMIAR = 0.36
HISTORICA = re.compile(r"\b(antes|anterior|anteriormente|antig[oa]|original(mente)?|histórico|era)\b", re.I)
CITACAO = re.compile(r"\bD\d{2}-[a-z]+-\d{2}[a-h]?\b")
MENSAGEM_SEM_BASE = (
    "Resposta: Não encontrei base suficiente nos documentos da seleção FIC EaD 2026/2 para responder.\n"
    "Limitação: Só respondo sobre essa seleção. Se a dúvida for sobre ela, diga o curso ou a etapa, "
    "como inscrição, sorteio ou matrícula, ou consulte o IFMS.\n"
    "Fontes: nenhuma."
)


def carregar_indice(caminho=INDICE, pasta=CORPUS):
    """Abre o índice e confere se ele corresponde ao corpus e ao modelo atuais."""
    if not caminho.is_file():
        raise ValueError("Índice ausente. Execute: python -m rag.indexar")
    indice = json.loads(caminho.read_text(encoding="utf-8"))
    manifesto, _ = ler_corpus(pasta)
    if indice["revisao_corpus"] != revisao_do_corpus(manifesto):
        raise ValueError("O corpus mudou depois do índice. Execute: python -m rag.indexar")
    if (indice["modelo"], indice["revisao_modelo"]) != (MODELO, REVISAO):
        raise ValueError("O índice usa outro modelo. Execute: python -m rag.indexar")
    return indice


def selecionar(vetor, trechos, historica=False, limiar=LIMIAR, maximo=MAX_TRECHOS):
    """Ordena por similaridade e separa o que será enviado do que foi descartado."""
    notas = sorted(
        ((sum(a * b for a, b in zip(vetor, t["vetor"])), t) for t in trechos),
        key=lambda par: (-par[0], par[1]["id"]))
    enviados, descartados = [], []
    for nota, trecho in notas:
        motivo = None
        if trecho["substituido_por"] and not historica:
            motivo = f"substituido_por {trecho['substituido_por']}"
        elif nota < limiar:
            motivo = "abaixo_do_limiar"
        elif len(enviados) == maximo:
            motivo = "fora_do_maximo"
        if motivo:
            descartados.append({"id": trecho["id"], "nota": round(nota, 4), "motivo": motivo})
        else:
            enviados.append({**{k: v for k, v in trecho.items() if k != "vetor"}, "nota": round(nota, 4)})
    return enviados, descartados


def localizacao(trecho):
    pagina = f", página {trecho['pagina']} do PDF" if trecho["pagina"] else ""
    return f"{trecho['titulo']}, {trecho['secao']}{pagina}"


def montar_mensagem(pergunta, trechos):
    """Acrescenta à pergunta os trechos, cada um com seu id e sua localização."""
    blocos = []
    for trecho in trechos:
        aviso = " (texto substituído por retificação)" if trecho["substituido_por"] else ""
        blocos.append(f"[{trecho['id']}] {localizacao(trecho)}{aviso}\n{trecho['texto']}")
    return "Contexto documental:\n\n" + "\n\n".join(blocos) + f"\n\nPergunta: {pergunta}"


def conferir_citacoes(resposta, enviados):
    """Separa os ids citados que foram enviados dos que não existem no contexto."""
    citados = list(dict.fromkeys(CITACAO.findall(resposta)))
    ids = {trecho["id"] for trecho in enviados}
    return [c for c in citados if c in ids], [c for c in citados if c not in ids]


class Recuperador:
    def __init__(self, vetorizar=None, indice=None):
        self.indice = indice or carregar_indice()
        self.vetorizar = vetorizar or Vetorizador()

    @property
    def condicoes(self):
        return {"revisao_corpus": self.indice["revisao_corpus"], "modelo": self.indice["modelo"],
                "revisao_modelo": self.indice["revisao_modelo"], "max_trechos": MAX_TRECHOS, "limiar": LIMIAR}

    def __call__(self, pergunta):
        vetor = self.vetorizar([pergunta])[0]
        return selecionar(vetor, self.indice["trechos"], bool(HISTORICA.search(pergunta)))
