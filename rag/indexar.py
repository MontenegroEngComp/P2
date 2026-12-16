"""Divide o corpus curado em trechos e grava o índice de embeddings.

Uso:
    python -m rag.indexar
"""

import hashlib
import json
import math
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CORPUS = RAIZ / "corpus"
INDICE = CORPUS / "indice.json"
MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REVISAO = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"


def ler_corpus(pasta=CORPUS):
    """Lê o manifesto e os textos. Recusa um texto que mudou depois da curadoria."""
    manifesto = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
    textos = {}
    for secao in manifesto["secoes"]:
        dados = (pasta / secao["arquivo"]).read_bytes()
        if hashlib.sha256(dados).hexdigest() != secao["sha256"]:
            raise ValueError(f"{secao['arquivo']} mudou. Refaça a curadoria e o índice.")
        textos[secao["id"]] = dados.decode("utf-8")
    return manifesto, textos


def revisao_do_corpus(manifesto):
    base = json.dumps(manifesto, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:16]


def texto_para_embedding(trecho):
    """O título e a seção dão contexto a um trecho curto, como uma linha de tabela."""
    return f"{trecho['titulo']}. {trecho['secao']}.\n{trecho['texto']}"


def dividir(bloco, formato, cabe):
    """Divide só o bloco que não cabe na janela, sem separar linha e cabeçalho."""
    if cabe(bloco):
        return [bloco]
    if formato in ("tabela", "campos"):
        cabecalho, *itens = bloco.split("\n")
        separador, sobreposicao = "\n", 0
    else:
        cabecalho, itens = "", re.split(r"(?<=[.!?])\s+", bloco.replace("\n", " "))
        separador, sobreposicao = " ", 1

    for partes in range(2, len(itens) + 1):
        tamanho = math.ceil(len(itens) / partes)
        trechos = []
        for inicio in range(0, len(itens), tamanho):
            escolhidos = itens[inicio:inicio + tamanho]
            anterior = itens[max(0, inicio - sobreposicao):inicio]
            base = [cabecalho] if cabecalho else []
            com_sobreposicao = separador.join(base + anterior + escolhidos)
            trechos.append(com_sobreposicao if cabe(com_sobreposicao)
                           else separador.join(base + escolhidos))
        if all(cabe(trecho) for trecho in trechos):
            return trechos
    raise ValueError("Há uma frase ou linha maior que a janela do modelo de embeddings.")


def montar_trechos(manifesto, textos, contar_tokens, limite):
    """Gera os trechos com id estável e tudo o que é preciso para achar a fonte."""
    trechos = []
    for secao in manifesto["secoes"]:
        documento = manifesto["documentos"][secao["documento"]]
        base = {"documento": secao["documento"], "titulo": documento["titulo"], "secao": secao["secao"],
                "pagina": secao["pagina"], "url": documento["url"], "edicao": documento["edicao"],
                "versao": documento["versao"]}
        for numero, bloco in enumerate(textos[secao["id"]].strip().split("\n\n"), start=1):
            id_bloco = f"{secao['id']}-{numero:02d}"

            def cabe(texto):
                return contar_tokens(texto_para_embedding({**base, "texto": texto})) <= limite

            partes = dividir(bloco, secao["formato"], cabe)
            for posicao, texto in enumerate(partes):
                trecho = {
                    "id": id_bloco + ("abcdefgh"[posicao] if len(partes) > 1 else ""),
                    **base, "bloco": numero, "texto": texto,
                    "substituido_por": manifesto["substituidos"].get(id_bloco),
                }
                trecho["tokens"] = contar_tokens(texto_para_embedding(trecho))
                trechos.append(trecho)
    return trechos


class Vetorizador:
    """Modelo local, na mesma revisão para documentos e perguntas."""

    def __init__(self):
        from sentence_transformers import SentenceTransformer

        self.modelo = SentenceTransformer(MODELO, revision=REVISAO, device="cpu")
        self.limite = self.modelo.max_seq_length

    def contar(self, texto):
        return len(self.modelo.tokenizer(texto, verbose=False)["input_ids"])

    def __call__(self, textos):
        return self.modelo.encode(textos, normalize_embeddings=True, show_progress_bar=False).tolist()


def main():
    manifesto, textos = ler_corpus()
    vetorizar = Vetorizador()
    trechos = montar_trechos(manifesto, textos, vetorizar.contar, vetorizar.limite)
    for trecho, vetor in zip(trechos, vetorizar([texto_para_embedding(t) for t in trechos])):
        trecho["vetor"] = [round(valor, 6) for valor in vetor]

    indice = {"modelo": MODELO, "revisao_modelo": REVISAO, "limite_tokens": vetorizar.limite,
              "similaridade": "cosseno, com vetores normalizados",
              "revisao_corpus": revisao_do_corpus(manifesto), "trechos": trechos}
    temporario = INDICE.with_suffix(".tmp")
    temporario.write_text(json.dumps(indice, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    temporario.replace(INDICE)
    tokens = sorted(t["tokens"] for t in trechos)
    print(f"Trechos: {len(trechos)} | Tokens: {tokens[0]} a {tokens[-1]}, mediana {tokens[len(tokens) // 2]}")


if __name__ == "__main__":
    main()
