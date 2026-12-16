import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import avaliar


def registro(caso, modo, **campos):
    return {"case_id": caso, "config": "B", "mode": modo, "repeat_no": 1, "attempt": 1, "final": True,
            "response": "Resposta: x\nLimitação: y", "error": None, "latency_s": 1.0, "total_tokens": 10, **campos}


class Avaliacao(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.resultados = Path(pasta.name) / "r.jsonl"
        self.planilha = self.resultados.with_suffix(".avaliacao.csv")
        linhas = [registro("C01", "sem-rag"), registro("C01", "com-rag", retrieval_s=0.5),
                  registro("C02", "sem-rag", error="HTTP_503", response="", final=False),
                  registro("C02", "sem-rag", error="HTTP_503", response="", attempt=2),
                  registro("C02", "com-rag", local_refusal=True, latency_s=None, total_tokens=None)]
        self.resultados.write_text("\n".join(map(json.dumps, linhas)), encoding="utf-8")

    def rodar(self, acao):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as erros:
            try:
                codigo = avaliar.main([acao, str(self.resultados)])
            except SystemExit as fim:
                codigo = fim.code
        self.erros = erros.getvalue()
        return codigo

    def preencher(self, notas):
        with self.planilha.open(encoding="utf-8-sig", newline="") as arquivo:
            linhas = list(csv.DictReader(arquivo, delimiter=";"))
        for linha in linhas:
            if linha["situacao"] != "falha":
                linha.update(nota=notas[linha["caso"], linha["modo"]], justificativa="motivo")
        with self.planilha.open("w", encoding="utf-8-sig", newline="") as arquivo:
            escritor = csv.DictWriter(arquivo, avaliar.COLUNAS, delimiter=";")
            escritor.writeheader()
            escritor.writerows(linhas)

    def test_resumo_exige_as_notas_e_a_planilha_nao_e_sobrescrita(self):
        self.assertEqual(self.rodar("planilha"), 0)
        self.assertEqual(self.rodar("resumo"), 2)
        self.assertIn("nota ausente", self.erros)
        self.assertEqual(self.rodar("planilha"), 2)

    def test_resumo_conta_falhas_chamadas_e_pares(self):
        self.rodar("planilha")
        self.preencher({("C01", "sem-rag"): "1", ("C01", "com-rag"): "3", ("C02", "com-rag"): "2"})
        self.assertEqual(self.rodar("resumo"), 0)
        texto = self.resultados.with_suffix(".resumo.md").read_text(encoding="utf-8")
        self.assertIn("| B sem-rag | 1 de 2 | 0 / 1 / 0 / 0 | 1 | 1 | 3 | 1.0 (n=1)", texto)
        self.assertIn("| B com-rag | 2 de 2 | 0 / 0 / 1 / 1 | 2.5 | 0 | 1 | 1.5 (n=1)", texto)
        self.assertIn("1 melhoram, 0 empatam e 0 pioram, em 1 pares", texto)

    def test_formato_exige_os_campos_na_ordem(self):
        campos = avaliar.CAMPOS_PEDIDOS["final"]
        self.assertTrue(avaliar.formato_ok("**Resposta:** a\n**Limitação:** b\n**Fontes:** c", campos))
        self.assertFalse(avaliar.formato_ok("Fontes: c\nResposta: a\nLimitação: b", campos))
        self.assertFalse(avaliar.formato_ok("Resposta: a", campos))


if __name__ == "__main__":
    unittest.main()
