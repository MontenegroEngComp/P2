"""Compara duas temperaturas do mesmo modelo, sem RAG.

Uso:
    python executar_basico.py --cases casos/casos_basico.json \
        --prompt prompts/basico.txt --out resultados/basico_01.jsonl
"""

import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

TEMPERATURES = {"A": 0.7, "B": 0.2}
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"
MODELO_PADRAO = "gemini-3.5-flash-lite"
MAX_OUTPUT = 2048
PRAZO_S = 90
RAIZ = Path(__file__).resolve().parent


def carregar_env(caminho=RAIZ / ".env"):
    """Lê o .env local. Uma variável já definida no ambiente tem prioridade."""
    if not caminho.is_file():
        return
    for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            nome, valor = linha.split("=", 1)
            os.environ.setdefault(nome.strip(), valor.strip().strip("\"'"))


def ler_credenciais():
    """Devolve a chave e o modelo, ou levanta ValueError com uma mensagem segura."""
    carregar_env()
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", "").strip() or MODELO_PADRAO
    if not key:
        raise ValueError("Defina GEMINI_API_KEY no arquivo .env ou no ambiente local.")
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
        raise ValueError("Use o identificador do modelo sem o prefixo models/.")
    return key, model


def ler_casos(caminho):
    """Lê os casos e separa só o que pode ir ao modelo: id e pergunta."""
    casos = json.loads(Path(caminho).read_text(encoding="utf-8-sig"))["casos"]
    pendentes = [caso["id"] for caso in casos if caso["situacao"] != "confirmado"]
    if pendentes:
        raise ValueError(f"Gabarito pendente: {', '.join(pendentes)}.")
    entradas = [{"id": caso["id"], "question": caso["pergunta"].strip()} for caso in casos]
    ids = [entrada["id"] for entrada in entradas]
    if len(set(ids)) != len(ids) or not all(entrada["question"] for entrada in entradas):
        raise ValueError("Cada caso precisa de id único e pergunta.")
    return entradas


def generate(key, model, prompt, question, temperature,
             max_output=MAX_OUTPUT, abrir=urlopen):
    """Faz uma chamada e devolve o registro, inclusive quando ela falha."""
    body = {
        "systemInstruction": {"parts": [{"text": prompt}]},
        "contents": [{"role": "user", "parts": [{"text": question}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_output,
        },
    }
    request = Request(
        f"{ENDPOINT}/{model}:generateContent",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        method="POST",
    )
    row = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "attempts": 1, "response": "", "error": None,
        "finish_reason": None, "model_version": None,
        "input_tokens": None, "output_tokens": None,
        "thought_tokens": None, "total_tokens": None,
    }
    start = perf_counter()
    try:
        with abrir(request, timeout=PRAZO_S) as response:
            raw = response.read()
    except HTTPError as exc:
        row["error"] = f"HTTP_{exc.code}"
        exc.close()
    except (URLError, TimeoutError, OSError):
        row["error"] = "NETWORK_OR_TIMEOUT"
    finally:
        row["latency_s"] = round(perf_counter() - start, 3)

    if row["error"]:
        return row

    try:
        data = json.loads(raw)
        candidate = (data.get("candidates") or [{}])[0]
        parts = (candidate.get("content") or {}).get("parts") or []
        usage = data.get("usageMetadata") or {}
        row.update(
            response="".join(p.get("text", "") for p in parts
                             if not p.get("thought")).strip(),
            finish_reason=candidate.get("finishReason"),
            model_version=data.get("modelVersion"),
            input_tokens=usage.get("promptTokenCount"),
            output_tokens=usage.get("candidatesTokenCount"),
            thought_tokens=usage.get("thoughtsTokenCount"),
            total_tokens=usage.get("totalTokenCount"),
        )
        if not row["response"]:
            row["error"] = "EMPTY_OR_BLOCKED"
    except (ValueError, TypeError, AttributeError, IndexError):
        row["error"] = "INVALID_RESPONSE"
    return row


def main():
    parser = argparse.ArgumentParser(description="Comparação A/B do nível Básico.")
    parser.add_argument("--cases", type=Path, required=True, help="arquivo de casos")
    parser.add_argument("--prompt", type=Path, required=True, help="arquivo de instruções")
    parser.add_argument("--out", type=Path, required=True, help="saída .jsonl, que não pode existir")
    parser.add_argument("--case", help="executa só o caso indicado")
    args = parser.parse_args()

    try:
        cases = ler_casos(args.cases)
        prompt = args.prompt.read_text(encoding="utf-8-sig").strip()
        if not prompt or len(cases) < 6:
            raise ValueError("São necessários um prompt e ao menos seis casos.")
        key, model = ler_credenciais()
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as erro:
        parser.error(str(erro))

    selected = [c for c in cases if not args.case or c["id"] == args.case]
    if not selected:
        parser.error("Caso inexistente.")
    if args.out.exists():
        parser.error("O arquivo de saída já existe. Use outro nome para preservar o registro.")

    run_id = uuid4().hex
    prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        for index, case in enumerate(selected):
            order = ("A", "B") if index % 2 == 0 else ("B", "A")
            for config in order:
                temperature = TEMPERATURES[config]
                row = generate(key, model, prompt, case["question"], temperature)
                row.update(
                    run_id=run_id, case_id=case["id"], config=config,
                    question=case["question"], model=model,
                    temperature=temperature, max_output_tokens=MAX_OUTPUT,
                    prompt_sha256=prompt_hash,
                )
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
                output.flush()
                print(case["id"], config, row["error"] or "OK")


if __name__ == "__main__":
    main()
