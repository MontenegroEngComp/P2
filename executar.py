"""Executa os casos em etapas registradas: preparação, recuperação, geração e apresentação.

Uso:
    python executar.py --saida resultados/intermediario_01.jsonl
    python executar.py --ids C02 C05 --perfis B --modos sem-rag com-rag \
        --repeticoes 3 --prompt prompts/final.txt --saida resultados/rag_01.jsonl
"""

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from executar_basico import generate, ler_casos, ler_credenciais
from rag.recuperar import MENSAGEM_SEM_BASE, Recuperador, conferir_citacoes, montar_mensagem

RAIZ = Path(__file__).resolve().parent
CASOS = [RAIZ / "casos" / nome for nome in ("casos_basico.json", "casos_intermediario.json")]
PERFIS = RAIZ / "configuracoes" / "perfis.json"
PROMPT = RAIZ / "prompts" / "basico.txt"
MODOS = ("sem-rag", "com-rag")

MAX_TENTATIVAS = 2
TRANSITORIOS = {"HTTP_429", "HTTP_500", "HTTP_502", "HTTP_503", "HTTP_504", "NETWORK_OR_TIMEOUT"}
# Repetir não resolve: a chave, o modelo ou o pedido precisam ser corrigidos.
INTERROMPEM = {"HTTP_400", "HTTP_401", "HTTP_403", "HTTP_404"}

MENSAGENS = {
    "HTTP_429": "O limite de uso do serviço foi atingido. Tente mais tarde.",
    "NETWORK_OR_TIMEOUT": "O serviço não respondeu a tempo. Verifique a conexão.",
    "EMPTY_OR_BLOCKED": "O modelo não devolveu texto para esta pergunta.",
    "INVALID_RESPONSE": "A resposta do serviço veio em um formato inesperado.",
}
MENSAGEM_INTERROMPE = "O serviço recusou o pedido. Confira a chave e o modelo."
MENSAGEM_PADRAO = "Não foi possível concluir a consulta."


def agora():
    return datetime.now(timezone.utc).isoformat()


def resumo_sha256(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def ler_perfis(caminho):
    """Lê e valida os perfis antes de qualquer chamada."""
    perfis = json.loads(Path(caminho).read_text(encoding="utf-8"))
    if not isinstance(perfis, dict) or not perfis:
        raise ValueError("O arquivo de perfis está vazio ou fora do formato.")
    for nome, perfil in perfis.items():
        temperatura = perfil.get("temperatura")
        limite = perfil.get("limite_tokens")
        if not isinstance(temperatura, (int, float)) or not 0 <= temperatura <= 2:
            raise ValueError(f"Perfil {nome}: a temperatura deve ficar entre 0 e 2.")
        if not isinstance(limite, int) or limite <= 0:
            raise ValueError(f"Perfil {nome}: limite_tokens deve ser um inteiro positivo.")
        if not perfil.get("modelo"):
            raise ValueError(f"Perfil {nome}: informe o modelo.")
    return perfis


def preparar(pergunta, prompt):
    """Etapa 1. Valida a entrada e devolve instruções e pergunta."""
    pergunta = (pergunta or "").strip()
    if not pergunta:
        raise ValueError("EMPTY_INPUT")
    return {"prompt": prompt, "mensagem": pergunta}


def apresentar(registro):
    """Última etapa. Devolve o texto do modelo ou uma mensagem controlada."""
    erro = registro["error"]
    if not erro:
        return registro["response"]
    if erro in INTERROMPEM:
        return MENSAGEM_INTERROMPE
    return MENSAGENS.get(erro, MENSAGEM_PADRAO)


class Gravador:
    """Acrescenta uma linha JSON por registro e grava na hora."""

    def __init__(self, caminho):
        self.arquivo = open(caminho, "a", encoding="utf-8", newline="\n")

    def __call__(self, linha):
        self.arquivo.write(json.dumps(linha, ensure_ascii=False) + "\n")
        self.arquivo.flush()

    def fechar(self):
        self.arquivo.close()


def montar_plano(casos, perfis, modos, repeticoes):
    """Combina casos e condições, invertendo a ordem para reduzir o efeito da posição."""
    condicoes = [(perfil, modo) for perfil in perfis for modo in modos]
    plano = []
    for repeticao in range(1, repeticoes + 1):
        for indice, caso in enumerate(casos):
            ordem = condicoes if (indice + repeticao) % 2 else condicoes[::-1]
            plano += [(caso, perfil, modo, repeticao) for perfil, modo in ordem]
    return plano


def executar_item(item, contexto):
    """Passa um caso por todas as etapas. Devolve o último registro da chamada."""
    caso, nome_perfil, modo, repeticao = item
    perfil = contexto["perfis"][nome_perfil]
    base = {"run_id": contexto["run_id"], "case_id": caso["id"], "config": nome_perfil,
            "mode": modo, "repeat_no": repeticao}

    def evento(etapa, status, inicio, tentativa=1, erro=None):
        contexto["eventos"]({
            "at": agora(), **base, "attempt": tentativa, "stage": etapa, "status": status,
            "elapsed_ms": round((time.perf_counter() - inicio) * 1000), "error_code": erro,
        })

    inicio = time.perf_counter()
    try:
        entrada = preparar(caso["question"], contexto["prompt"])
    except ValueError as erro:
        evento("preparacao", "falha", inicio, erro=str(erro))
        registro = {"started_at": agora(), "response": "", "error": str(erro), "latency_s": None}
        contexto["resultados"]({**base, "attempt": 1, "final": True, "question": caso["question"], **registro})
        return registro
    evento("preparacao", "ok", inicio)

    recuperacao = {"retrieval_s": None, "retrieved": None, "discarded": None, "local_refusal": False}
    if modo == "com-rag":
        inicio = time.perf_counter()
        enviados, descartados = contexto["recuperador"](entrada["mensagem"])
        recuperacao = {
            "retrieval_s": round(time.perf_counter() - inicio, 3),
            "retrieved": [{"id": t["id"], "nota": t["nota"]} for t in enviados],
            "discarded": descartados, "local_refusal": not enviados,
        }
        evento("recuperacao", "ok" if enviados else "sem_base", inicio)
        if not enviados:
            registro = {"started_at": agora(), "response": MENSAGEM_SEM_BASE, "error": None,
                        "latency_s": None, "input_tokens": None, "output_tokens": None,
                        "thought_tokens": None, "total_tokens": None}
            contexto["resultados"]({**base, "attempt": 1, "final": True,
                                    "question": caso["question"], **recuperacao, **registro})
            inicio = time.perf_counter()
            registro["apresentado"] = apresentar(registro)
            evento("apresentacao", "recusa_local", inicio)
            return {**registro, "enviados": []}
        entrada["mensagem"] = montar_mensagem(entrada["mensagem"], enviados)

    for tentativa in range(1, MAX_TENTATIVAS + 1):
        inicio = time.perf_counter()
        registro = contexto["gerar"](
            contexto["key"], perfil["modelo"], entrada["prompt"], entrada["mensagem"],
            perfil["temperatura"], perfil["limite_tokens"])
        registro.pop("attempts", None)
        erro = registro["error"]
        if modo == "com-rag":
            validas, inexistentes = conferir_citacoes(registro["response"], enviados)
            recuperacao.update(cited=validas, cited_invalid=inexistentes)
        evento("geracao", "falha" if erro else "ok", inicio, tentativa, erro)
        final = erro not in TRANSITORIOS or tentativa == MAX_TENTATIVAS
        contexto["resultados"]({
            **base, "attempt": tentativa, "final": final, "question": caso["question"],
            "model": perfil["modelo"], "temperature": perfil["temperatura"],
            "max_output_tokens": perfil["limite_tokens"],
            "prompt_sha256": contexto["condicoes"]["prompt_sha256"], **recuperacao, **registro,
        })
        if final:
            break
        time.sleep(contexto["espera"])

    inicio = time.perf_counter()
    registro["apresentado"] = apresentar(registro)
    evento("apresentacao", "mensagem_controlada" if erro else "ok", inicio, tentativa, erro)
    return {**registro, "enviados": enviados if modo == "com-rag" else []}


def ler_concluidos(caminho):
    """Devolve as combinações que já têm um registro final."""
    linhas = [json.loads(linha) for linha in caminho.read_text(encoding="utf-8").splitlines() if linha]
    return {(l["case_id"], l["config"], l["mode"], l["repeat_no"]) for l in linhas
            if l["final"] and l["error"] not in INTERROMPEM}


def executar_lote(plano, contexto, intervalo=0):
    """Executa o plano. Um caso com falha não derruba o lote; um pedido recusado, sim."""
    falhas = 0
    for posicao, item in enumerate(plano):
        if posicao:
            time.sleep(intervalo)
        registro = executar_item(item, contexto)
        erro = registro["error"]
        falhas += bool(erro)
        print(item[0]["id"], item[1], item[2], f"r{item[3]}", erro or "OK")
        if erro in INTERROMPEM:
            print(apresentar(registro))
            return "interrompido", falhas
    return ("concluido_com_falhas" if falhas else "concluido"), falhas


def ler_opcoes(argv):
    parser = argparse.ArgumentParser(description="Executa os casos nas configurações escolhidas.")
    parser.add_argument("--casos", type=Path, nargs="+", default=CASOS)
    parser.add_argument("--ids", nargs="+", help="executa só estes casos")
    parser.add_argument("--perfis", nargs="+", default=["A", "B"])
    parser.add_argument("--modos", nargs="+", choices=MODOS, default=["sem-rag"])
    parser.add_argument("--repeticoes", type=int, default=1)
    parser.add_argument("--prompt", type=Path, default=PROMPT)
    parser.add_argument("--saida", type=Path, required=True, help="arquivo .jsonl de resultados")
    parser.add_argument("--retomar", action="store_true", help="completa uma rodada interrompida")
    parser.add_argument("--intervalo", type=float, default=4, help="segundos entre os casos")
    parser.add_argument("--espera", type=float, default=20, help="segundos antes da nova tentativa")
    return parser, parser.parse_args(argv)


def main(argv=None, gerar=generate, recuperador=None):
    parser, opcoes = ler_opcoes(argv)
    try:
        casos = [caso for arquivo in opcoes.casos for caso in ler_casos(arquivo)]
        ids = [caso["id"] for caso in casos]
        if len(set(ids)) != len(ids):
            raise ValueError("Há casos com o mesmo id.")
        desconhecidos = set(opcoes.ids or []) - set(ids)
        if desconhecidos:
            raise ValueError(f"Caso inexistente: {', '.join(sorted(desconhecidos))}.")
        casos = [caso for caso in casos if not opcoes.ids or caso["id"] in opcoes.ids]
        perfis = ler_perfis(PERFIS)
        if set(opcoes.perfis) - set(perfis) or len(set(opcoes.perfis)) != len(opcoes.perfis):
            raise ValueError(f"Perfis disponíveis, sem repetir: {', '.join(perfis)}.")
        if opcoes.repeticoes < 1:
            raise ValueError("Use ao menos uma repetição.")
        prompt = opcoes.prompt.read_text(encoding="utf-8-sig").strip()
        if not prompt:
            raise ValueError("O prompt está vazio.")
        com_rag = "com-rag" in opcoes.modos
        if com_rag and opcoes.prompt.resolve() == PROMPT:
            raise ValueError("Com RAG, use --prompt prompts/final.txt: o do Básico diz que não há documentos.")
        key, _ = ler_credenciais()
        recuperador = (recuperador or Recuperador()) if com_rag else None
        condicoes = {
            "prompt": opcoes.prompt.name,
            "prompt_sha256": resumo_sha256(prompt),
            "perfis": {nome: perfis[nome] for nome in opcoes.perfis},
            "modos": opcoes.modos,
            "repeticoes": opcoes.repeticoes,
            "casos": {caso["id"]: caso["question"] for caso in casos},
            "recuperacao": recuperador.condicoes if com_rag else None,
        }
        manifesto = opcoes.saida.with_suffix(".manifesto.json")
        if opcoes.retomar:
            anterior = json.loads(manifesto.read_text(encoding="utf-8"))
            if anterior["condicoes"] != condicoes:
                raise ValueError("As condições mudaram. Inicie uma nova rodada.")
            concluidos = ler_concluidos(opcoes.saida)
        elif opcoes.saida.exists():
            raise ValueError("O arquivo de saída já existe. Use outro nome ou --retomar.")
        else:
            anterior, concluidos = None, set()
    except ImportError:
        parser.error("O modo com-rag precisa das dependências: pip install -r requirements.txt")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as erro:
        parser.error(str(erro))

    plano = [item for item in montar_plano(casos, opcoes.perfis, opcoes.modos, opcoes.repeticoes)
             if (item[0]["id"], *item[1:]) not in concluidos]
    registro = anterior or {"run_id": uuid4().hex, "condicoes": condicoes, "sessoes": []}
    sessao = {"inicio": agora(), "planejadas": len(plano), "situacao": "em_andamento"}
    registro["sessoes"].append(sessao)

    def gravar_manifesto():
        manifesto.write_text(json.dumps(registro, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8", newline="\n")

    opcoes.saida.parent.mkdir(parents=True, exist_ok=True)
    gravar_manifesto()
    resultados = Gravador(opcoes.saida)
    eventos = Gravador(opcoes.saida.with_suffix(".eventos.jsonl"))
    contexto = {"run_id": registro["run_id"], "perfis": perfis, "prompt": prompt, "key": key,
                "condicoes": condicoes, "resultados": resultados, "eventos": eventos,
                "espera": opcoes.espera, "gerar": gerar, "recuperador": recuperador}
    situacao, falhas = "interrompido", None
    try:
        situacao, falhas = executar_lote(plano, contexto, opcoes.intervalo)
    except KeyboardInterrupt:
        print("Interrompido. Use --retomar para continuar.")
    finally:
        sessao.update(fim=agora(), situacao=situacao, falhas=falhas)
        gravar_manifesto()
        resultados.fechar()
        eventos.fechar()
    print(f"Situação: {situacao} | Planejadas: {len(plano)} | Falhas: {falhas}")
    return 0 if situacao == "concluido" else 1


if __name__ == "__main__":
    sys.exit(main())
