import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]

import executar
import executar_basico as basico
from apoio import abrir_com, corpo_ok
from rag import recuperar
from rag.indexar import INDICE, dividir, ler_corpus

PROMPT_FINAL = str(RAIZ / "prompts" / "final.txt")


def trecho(id_, vetor, substituido_por=None):
    return {"id": id_, "vetor": vetor, "titulo": "Doc", "secao": "Seção", "pagina": 1,
            "url": "https://exemplo", "texto": f"texto de {id_}", "substituido_por": substituido_por}


INDICE_FALSO = {
    "revisao_corpus": "r", "modelo": "m", "revisao_modelo": "v",
    "trechos": [trecho("D01-teste-01", [0.5, 0.0]), trecho("D02-teste-01", [0.9, 0.0]),
                trecho("D03-teste-01", [0.1, 0.0]), trecho("D04-anterior-01", [1.0, 0.0], "D04-vigente-01")],
}


def recuperador(vetor):
    return recuperar.Recuperador(vetorizar=lambda textos: [vetor], indice=INDICE_FALSO)


class Selecao(unittest.TestCase):
    def test_ordena_por_nota_e_reune_fontes_diferentes(self):
        enviados, _ = recuperador([1, 0])("pergunta")
        self.assertEqual([t["id"] for t in enviados], ["D02-teste-01", "D01-teste-01"])
        self.assertNotIn("vetor", enviados[0])

    def test_descartes_trazem_o_motivo(self):
        _, descartados = recuperador([1, 0])("pergunta")
        motivos = {d["id"]: d["motivo"] for d in descartados}
        self.assertEqual(motivos["D03-teste-01"], "abaixo_do_limiar")
        self.assertEqual(motivos["D04-anterior-01"], "substituido_por D04-vigente-01")

    def test_texto_substituido_so_entra_em_pergunta_historica(self):
        enviados, _ = recuperador([1, 0])("Qual era o horário antes?")
        self.assertEqual(enviados[0]["id"], "D04-anterior-01")
        self.assertIn("substituído por retificação", recuperar.montar_mensagem("?", enviados))

    def test_respeita_o_maximo(self):
        enviados, descartados = recuperar.selecionar([1, 0], INDICE_FALSO["trechos"], maximo=1)
        self.assertEqual(len(enviados), 1)
        self.assertIn("fora_do_maximo", {d["motivo"] for d in descartados})

    def test_citacao_inexistente_e_apontada(self):
        enviados, _ = recuperador([1, 0])("pergunta")
        resposta = "Fontes: [D02-teste-01], D09-falso-01 e D02-teste-01"
        self.assertEqual(recuperar.conferir_citacoes(resposta, enviados), (["D02-teste-01"], ["D09-falso-01"]))


class Indice(unittest.TestCase):
    def test_indice_publicado_corresponde_ao_corpus(self):
        indice = recuperar.carregar_indice()
        self.assertTrue(all(t["tokens"] <= indice["limite_tokens"] for t in indice["trechos"]))
        ids = [t["id"] for t in indice["trechos"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_indice_ausente(self):
        with self.assertRaisesRegex(ValueError, "rag.indexar"):
            recuperar.carregar_indice(Path("nao_existe.json"))

    def test_corpus_diferente_do_indice_e_recusado(self):
        with patch.object(recuperar, "revisao_do_corpus", return_value="outra"):
            with self.assertRaisesRegex(ValueError, "corpus mudou"):
                recuperar.carregar_indice(INDICE)

    def test_texto_alterado_depois_da_curadoria_e_recusado(self):
        with tempfile.TemporaryDirectory() as pasta:
            (Path(pasta) / "a.txt").write_text("alterado", encoding="utf-8")
            manifesto = {"secoes": [{"id": "a", "arquivo": "a.txt", "sha256": "0" * 64}]}
            (Path(pasta) / "manifesto.json").write_text(json.dumps(manifesto), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "mudou"):
                ler_corpus(Path(pasta))

    def test_tabela_dividida_repete_o_cabecalho(self):
        partes = dividir("cabeçalho\na\nb\nc\nd", "tabela", lambda texto: texto.count("\n") <= 2)
        self.assertEqual(partes, ["cabeçalho\na\nb", "cabeçalho\nc\nd"])


class FluxoComRag(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.saida = Path(pasta.name) / "rag.jsonl"
        ambiente = patch.dict(os.environ, {"GEMINI_API_KEY": "chave-de-teste"})
        ambiente.start()
        self.addCleanup(ambiente.stop)
        self.mensagens = []

    def gerar(self, key, model, prompt, mensagem, *resto):
        self.mensagens.append((prompt, mensagem))
        abrir = abrir_com(corpo_ok("Resposta: ok\nFontes: D02-teste-01, D07-teste-01"))
        return basico.generate(key, model, prompt, mensagem, *resto, abrir=abrir)

    def rodar(self, vetor, *extras):
        argumentos = ["--ids", "C02", "--perfis", "B", "--intervalo", "0", "--prompt", PROMPT_FINAL,
                      "--saida", str(self.saida), *extras]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                return executar.main(argumentos, gerar=self.gerar, recuperador=recuperador(vetor))
            except SystemExit as fim:
                return fim.code

    def ler(self, sufixo=".jsonl"):
        return [json.loads(l) for l in self.saida.with_suffix(sufixo).read_text("utf-8").splitlines()]

    def test_so_o_contexto_muda_entre_sem_e_com_rag(self):
        self.assertEqual(self.rodar([1, 0], "--modos", "sem-rag", "com-rag"), 0)
        registros = {l["mode"]: l for l in self.ler()}
        self.assertEqual(len({prompt for prompt, _ in self.mensagens}), 1)
        sem, com = sorted((m for _, m in self.mensagens), key=len)
        self.assertNotIn("Contexto documental", sem)
        self.assertTrue(com.endswith(f"Pergunta: {sem}"))
        self.assertIsNone(registros["sem-rag"]["retrieved"])
        self.assertEqual(registros["com-rag"]["cited"], ["D02-teste-01"])
        self.assertEqual(registros["com-rag"]["cited_invalid"], ["D07-teste-01"])

    def test_sem_trecho_relevante_recusa_sem_chamar_o_modelo(self):
        self.assertEqual(self.rodar([0, 1], "--modos", "com-rag"), 0)
        self.assertEqual(self.mensagens, [])
        self.assertTrue(self.ler()[0]["local_refusal"])
        self.assertEqual([e["stage"] for e in self.ler(".eventos.jsonl")],
                         ["preparacao", "recuperacao", "apresentacao"])

    def test_prompt_do_basico_e_recusado_com_rag(self):
        self.assertEqual(self.rodar([1, 0], "--modos", "com-rag", "--prompt", str(executar.PROMPT)), 2)


if __name__ == "__main__":
    unittest.main()
