"""Respostas simuladas da API. Servem só aos testes e nunca viram resultado."""

import io
import json
from urllib.error import HTTPError


class Resposta(io.BytesIO):
    """Imita o objeto devolvido por urlopen."""


def abrir_com(corpo):
    dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode("utf-8")
    return lambda request, timeout: Resposta(dados)


def abrir_http(codigo):
    def abrir(request, timeout):
        raise HTTPError(request.full_url, codigo, "erro", {}, io.BytesIO(b"detalhe do provedor"))
    return abrir


def abrir_excecao(excecao):
    def abrir(request, timeout):
        raise excecao
    return abrir


def corpo_ok(texto="Resposta: ok", motivo="STOP"):
    return {
        "candidates": [{
            "content": {"parts": [{"text": "pensando", "thought": True}, {"text": texto}]},
            "finishReason": motivo,
        }],
        "modelVersion": "modelo-simulado",
        "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5,
                          "thoughtsTokenCount": 3, "totalTokenCount": 18},
    }
