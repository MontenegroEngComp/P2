import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]

import executar_basico as basico
from apoio import abrir_com, abrir_excecao, abrir_http, corpo_ok

CHAVE = "chave-de-teste"


def gerar(abrir):
    return basico.generate(CHAVE, "modelo", "instruções", "pergunta", 0.2, abrir=abrir)


class Geracao(unittest.TestCase):
    def test_resposta_valida_separa_tokens_e_ignora_raciocinio(self):
        linha = gerar(abrir_com(corpo_ok()))
        self.assertIsNone(linha["error"])
        self.assertEqual(linha["response"], "Resposta: ok")
        self.assertEqual(
            [linha[c] for c in ("input_tokens", "output_tokens", "thought_tokens", "total_tokens")],
            [10, 5, 3, 18],
        )

    def test_falhas_viram_codigo_sem_expor_chave_nem_corpo(self):
        situacoes = [
            (abrir_http(429), "HTTP_429"),
            (abrir_excecao(TimeoutError()), "NETWORK_OR_TIMEOUT"),
            (abrir_excecao(URLError("sem rede")), "NETWORK_OR_TIMEOUT"),
            (abrir_com({"candidates": []}), "EMPTY_OR_BLOCKED"),
            (abrir_com(b"<html>"), "INVALID_RESPONSE"),
            (abrir_com([]), "INVALID_RESPONSE"),
        ]
        for abrir, esperado in situacoes:
            with self.subTest(esperado):
                linha = gerar(abrir)
                self.assertEqual(linha["error"], esperado)
                self.assertIsNone(linha["total_tokens"])
                texto = json.dumps(linha)
                self.assertNotIn(CHAVE, texto)
                self.assertNotIn("detalhe do provedor", texto)

    def test_so_pergunta_e_instrucoes_sao_enviadas(self):
        enviados = []

        def abrir(request, timeout):
            enviados.append(json.loads(request.data))
            return abrir_com(corpo_ok())(request, timeout)

        gerar(abrir)
        self.assertEqual(enviados[0]["contents"][0]["parts"], [{"text": "pergunta"}])
        self.assertEqual(enviados[0]["generationConfig"],
                         {"temperature": 0.2, "maxOutputTokens": 2048})


class Casos(unittest.TestCase):
    def test_gabarito_nao_passa_para_as_entradas(self):
        casos = basico.ler_casos(RAIZ / "casos" / "casos_basico.json")
        self.assertEqual(len(casos), 6)
        self.assertTrue(all(set(caso) == {"id", "question"} for caso in casos))

    def test_gabarito_pendente_impede_a_execucao(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "casos.json"
            arquivo.write_text(json.dumps({"casos": [
                {"id": "C01", "pergunta": "x", "situacao": "pendente"}]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "C01"):
                basico.ler_casos(arquivo)


class Credenciais(unittest.TestCase):
    def test_chave_ausente_e_modelo_invalido(self):
        with patch.object(basico, "carregar_env"):
            with patch.dict(os.environ, {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""}):
                with self.assertRaisesRegex(ValueError, "GEMINI_API_KEY"):
                    basico.ler_credenciais()
            with patch.dict(os.environ, {"GEMINI_API_KEY": CHAVE, "GEMINI_MODEL": "models/x"}):
                with self.assertRaisesRegex(ValueError, "prefixo"):
                    basico.ler_credenciais()

    def test_env_local_nao_substitui_o_ambiente(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / ".env"
            arquivo.write_text("GEMINI_API_KEY=do-arquivo\nGEMINI_MODEL='m'\n", encoding="utf-8")
            with patch.dict(os.environ, {"GEMINI_API_KEY": "do-ambiente"}, clear=True):
                basico.carregar_env(arquivo)
                self.assertEqual(os.environ["GEMINI_API_KEY"], "do-ambiente")
                self.assertEqual(os.environ["GEMINI_MODEL"], "m")


if __name__ == "__main__":
    unittest.main()
