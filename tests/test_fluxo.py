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
from apoio import abrir_com, abrir_excecao, abrir_http, corpo_ok


def gerar_com(*aberturas):
    """Cria um gerador que usa uma abertura por chamada e repete a última."""
    fila = list(aberturas)

    def gerar(*args):
        abrir = fila.pop(0) if len(fila) > 1 else fila[0]
        return basico.generate(*args, abrir=abrir)
    return gerar


class Fluxo(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.saida = Path(pasta.name) / "rodada.jsonl"
        ambiente = patch.dict(os.environ, {"GEMINI_API_KEY": "chave-de-teste", "GEMINI_MODEL": ""})
        ambiente.start()
        self.addCleanup(ambiente.stop)

    def rodar(self, gerar, *extras):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as erros:
            try:
                codigo = executar.main(["--saida", str(self.saida), "--intervalo", "0",
                                        "--espera", "0", *extras], gerar=gerar)
            except SystemExit as fim:
                codigo = fim.code
        self.erros = erros.getvalue()
        return codigo

    def ler(self, sufixo=".jsonl"):
        return [json.loads(l) for l in self.saida.with_suffix(sufixo).read_text("utf-8").splitlines()]

    def test_dez_casos_nas_duas_configuracoes(self):
        self.assertEqual(self.rodar(gerar_com(abrir_com(corpo_ok()))), 0)
        linhas = self.ler()
        self.assertEqual(len(linhas), 20)
        self.assertEqual(len({(l["case_id"], l["config"]) for l in linhas}), 20)
        etapas = [e["stage"] for e in self.ler(".eventos.jsonl")][:3]
        self.assertEqual(etapas, ["preparacao", "geracao", "apresentacao"])

    def test_ordem_alterna_entre_casos_e_repeticoes(self):
        plano = executar.montar_plano([{"id": "x"}, {"id": "y"}], ["A", "B"], ["sem-rag"], 2)
        self.assertEqual([p[1] for p in plano], list("ABBABAAB"))

    def test_erro_transitorio_tem_uma_nova_tentativa(self):
        gerar = gerar_com(abrir_http(503), abrir_com(corpo_ok()))
        self.assertEqual(self.rodar(gerar, "--ids", "C01", "--perfis", "A"), 0)
        self.assertEqual([(l["attempt"], l["final"], l["error"]) for l in self.ler()],
                         [(1, False, "HTTP_503"), (2, True, None)])

    def test_timeout_persistente_para_no_limite_e_o_lote_continua(self):
        gerar = gerar_com(abrir_excecao(TimeoutError()))
        self.assertEqual(self.rodar(gerar, "--ids", "C01", "C02", "--perfis", "A"), 1)
        linhas = self.ler()
        self.assertEqual(len(linhas), 4)
        self.assertTrue(all(l["total_tokens"] is None for l in linhas))
        self.assertEqual(self.ler(".eventos.jsonl")[-1]["status"], "mensagem_controlada")

    def test_resposta_vazia_nao_e_repetida(self):
        self.rodar(gerar_com(abrir_com({"candidates": []})), "--ids", "C01", "--perfis", "A")
        self.assertEqual([l["error"] for l in self.ler()], ["EMPTY_OR_BLOCKED"])

    def test_credencial_recusada_interrompe_e_permite_retomar(self):
        gerar = gerar_com(abrir_com(corpo_ok()), abrir_http(403))
        self.assertEqual(self.rodar(gerar, "--ids", "C01", "C02"), 1)
        self.assertEqual(len(self.ler()), 2)
        self.assertEqual(self.rodar(gerar_com(abrir_com(corpo_ok())),
                                    "--ids", "C01", "C02", "--retomar"), 0)
        validas = [l for l in self.ler() if not l["error"]]
        self.assertEqual(len({(l["case_id"], l["config"]) for l in validas}), 4)
        self.assertEqual(len(validas), 4)

    def test_retomar_com_outras_condicoes_e_recusado(self):
        ok = gerar_com(abrir_com(corpo_ok()))
        self.rodar(ok, "--ids", "C01")
        self.assertEqual(self.rodar(ok, "--ids", "C01", "C02", "--retomar"), 2)
        self.assertIn("condições mudaram", self.erros)

    def test_saida_existente_e_preservada(self):
        self.saida.write_text("original", encoding="utf-8")
        self.assertEqual(self.rodar(gerar_com(abrir_com(corpo_ok()))), 2)
        self.assertEqual(self.saida.read_text(encoding="utf-8"), "original")

    def test_entrada_vazia_nao_consome_chamada(self):
        eventos, resultados = [], []

        def nao_chamar(*args):
            self.fail("a API não deveria ser chamada")
        contexto = {"run_id": "r", "perfis": executar.ler_perfis(executar.PERFIS), "prompt": "p",
                    "key": "k", "condicoes": {"prompt_sha256": "h"}, "resultados": resultados.append,
                    "eventos": eventos.append, "espera": 0, "gerar": nao_chamar}
        executar.executar_item(({"id": "X", "question": "  "}, "A", "sem-rag", 1), contexto)
        self.assertEqual(resultados[0]["error"], "EMPTY_INPUT")
        self.assertEqual(eventos[0]["status"], "falha")

    def test_configuracao_invalida_e_recusada_antes_das_chamadas(self):
        arquivo = self.saida.with_name("perfis.json")
        for campo, valor in (("temperatura", 3), ("limite_tokens", 0), ("modelo", "")):
            perfil = {"modelo": "m", "temperatura": 0.2, "limite_tokens": 10, campo: valor}
            arquivo.write_text(json.dumps({"A": perfil}), encoding="utf-8")
            with self.subTest(campo), self.assertRaises(ValueError):
                executar.ler_perfis(arquivo)

    def test_perfis_repetem_as_temperaturas_do_basico(self):
        perfis = executar.ler_perfis(executar.PERFIS)
        self.assertEqual({n: p["temperatura"] for n, p in perfis.items()}, basico.TEMPERATURES)


if __name__ == "__main__":
    unittest.main()
