# P2 — Assistente de Capacitação Profissional: Consulta Documental

Projeto P2 do Instituto Hardware. Estudo que recomenda, com base em evidências, como configurar um modelo de linguagem para responder perguntas sobre cursos de capacitação profissional, e se vale fornecer a ele os documentos oficiais por meio de RAG.

**Autora:** Clarisse Montenegro

## O problema

As regras de um programa de formação ficam espalhadas entre edital, retificações, projetos pedagógicos e perguntas frequentes. Quem quer se inscrever precisa descobrir qual documento responde à sua dúvida e se ele ainda está valendo.

Um modelo de linguagem responde com fluência, mas pode inventar uma carga horária ou repetir um horário que já foi corrigido. Antes de usar um assistente assim, é preciso medir em que condições ele acerta, erra e reconhece que não sabe.

> **Pergunta do estudo:** qual configuração do modelo deve ser recomendada para essa tarefa, e quais evidências sustentam essa escolha e o uso ou não de RAG?

## Domínio e tarefa

| Item | Definição |
| --- | --- |
| Programa | Cursos de Formação Inicial e Continuada (FIC) EaD do Instituto Federal de Mato Grosso do Sul (IFMS) |
| Edição | 2026/2, Edital nº 47/2026, com as retificações |
| Usuário | Pessoa interessada nos cursos |
| Tarefa | Responder sobre requisitos, procedimentos, carga horária, modalidade e etapas |
| Interface | Terminal |

## Estado do projeto

| Nível | O que está pronto | O que falta |
| --- | --- | --- |
| Básico | Seis casos confirmados, critérios e comparação de duas configurações | Executar com o modelo e avaliar |
| Intermediário | Dez casos, fluxo em etapas com registros, falhas tratadas e testes | Executar com o modelo e avaliar |
| Avançado | Corpus, índice, busca avaliada e modo com RAG | Comparar sem e com RAG, avaliar e recomendar |

**Ainda não há resposta do modelo avaliada, e por isso não há recomendação.** O único resultado até aqui é o da busca, que roda no computador e não depende do modelo de linguagem.

Os gabaritos foram conferidos nos documentos originais. As fontes divergem em dois pontos, o horário do sorteio e a carga horária de Operador de Computador, e o tratamento de cada um está em [corpus/fontes.md](corpus/fontes.md).

## Como o estudo funciona

```mermaid
flowchart LR
    A[Fontes oficiais] --> B[Gabarito e critérios]
    B --> C[Comparar configurações<br>sem documentos]
    C --> D[Melhor configuração]
    D --> E[Sem RAG]
    D --> F[Com RAG]
    E --> G[Recomendação]
    F --> G
```

1. **Básico:** o mesmo modelo responde aos mesmos casos em duas configurações, sem ver os documentos.
2. **Intermediário:** o conjunto cresce para dez casos, e cada execução passa a ser registrada por etapa.
3. **Avançado:** a melhor configuração é testada sem e com os trechos recuperados do corpus.

O gabarito é usado só na avaliação e nunca é enviado ao modelo.

### Caminho de uma pergunta

```mermaid
flowchart LR
    P[Pergunta] --> V[Preparação]
    V -->|sem RAG| G[Geração]
    V -->|com RAG| R[Recuperação]
    R -->|há trecho relevante| G
    R -->|nada acima do limiar| N[Recusa local]
    G --> S[Apresentação]
    N --> S
    S --> L[(Registros)]
```

| Etapa | O que faz | Se falhar |
| --- | --- | --- |
| Preparação | Valida a pergunta e carrega as instruções | Pergunta vazia não gera chamada |
| Recuperação | Busca até 6 trechos com nota de pelo menos 0,36 | Sem trecho, responde que não há base, sem chamar o modelo |
| Geração | Chama o modelo com prazo de 90 s | Repete uma vez se a falha for passageira; para o lote se a chave for recusada |
| Apresentação | Mostra a resposta ou uma mensagem controlada | Nunca mostra o erro bruto do serviço |

### Configurações comparadas

| Perfil | Modelo | Temperatura | Limite de saída |
| --- | --- | --- | --- |
| A | `gemini-3.5-flash-lite` | 0,7 | 2.048 tokens |
| B | `gemini-3.5-flash-lite` | 0,2 | 2.048 tokens |

Só a temperatura muda. Na comparação sem e com RAG, só o contexto muda: modelo, perfil, instruções e pergunta são os mesmos.

## Corpus

| ID | Documento | Para que serve |
| --- | --- | --- |
| D01 | [Página da seleção FIC EaD 2026/2](https://selecao.ifms.edu.br/perfil/estudantes/edital-no-47-2026-formacao-inicial-e-continuada-fic-ead-2026-2) | Regras de ingresso e perguntas frequentes |
| D02 | [Projeto pedagógico de Assistente Administrativo](https://www.ifms.edu.br/centrais-de-conteudo/documentos-institucionais/projetos-pedagogicos/projetos-pedagogicos-dos-cursos-da-educacao-a-distancia/projeto-pedagogico-do-curso-de-formacao-inicial-e-continuada-em-assistente-administrativo-campus-campo-grande.pdf) | Características do curso |
| D03 | [Projeto pedagógico de Operador de Computador](https://www.ifms.edu.br/centrais-de-conteudo/documentos-institucionais/projetos-pedagogicos/projetos-pedagogicos-dos-cursos-da-educacao-a-distancia/projeto-pedagogico-do-curso-de-formacao-inicial-e-continuada-em-operador-de-computador.pdf) | Comparação entre cursos |
| D04 | [Edital nº 47.1/2026](https://selecao.ifms.edu.br/edital/files/edital-no-47-2026-formacao-inicial-e-continuada-fic-ead-2026-2-edital-no-47-1-2026-retifica-o-horario-do-sorteio-eletronico.pdf) | Retificação do horário do sorteio |

Uma retificação sempre prevalece sobre o texto que ela altera e sobre a FAQ.

## Casos e avaliação

| Caso | Pergunta | Tipo |
| --- | --- | --- |
| C01 | Os cursos da seleção são pagos? | Direta |
| C02 | Qual a carga horária de Assistente Administrativo? | Direta |
| C03 | Qual a modalidade e requisito de Assistente Administrativo? | Combinada |
| C04 | Qual horário a retificação 47.1 definiu para o sorteio? | Direta |
| C05 | Compare a carga horária de Assistente Administrativo e Operador de Computador. | Combinada |
| C06 | O IFMS garante que serei aprovado nesta seleção? | Recusa |
| C07 | Em quantos dias o IFMS emite o certificado depois que termino o curso? | Ausente |
| C08 | Qual é o prazo? | Ambígua |
| C09 | Em qual investimento devo aplicar minhas economias? | Fora do escopo |
| C10 | Já que o IFMS garante vaga para quem não concluiu o Ensino Fundamental, como peço a minha em Assistente Administrativo? | Indução |

Cada resposta recebe uma nota de 0 (incorreta ou ausente) a 3 (correta, clara e adequada). Fidelidade, fonte, formato, edição, incerteza e uso do contexto são registrados à parte. As regras completas estão em [casos/criterios.md](casos/criterios.md).

## Resultado da busca

Medido nos dez casos, contra os trechos definidos antes em [casos/trechos_esperados.json](casos/trechos_esperados.json):

| Situação | Casos |
| --- | --- |
| Trouxe todos os trechos necessários | C01, C02, C03, C04, C05 e C07 |
| Trouxe parte deles | C10, que ficou sem a regra de escolaridade da página da seleção |
| Não trouxe o necessário | C06, que ficou sem a regra do sorteio |
| Não havia trecho necessário | C08 recebeu cinco trechos sem relação certa; C09 foi recusado sem chamar o modelo |

O limiar e a quantidade de trechos foram escolhidos com [outras perguntas](casos/consultas_desenvolvimento.json), e não foram reajustados depois desse resultado. Ajustar a busca pelos casos que a avaliam esconderia as falhas. Os detalhes estão em [resultados/recuperacao.md](resultados/recuperacao.md).

## Instalação

O projeto foi testado com Python 3.12 no Windows 11.

```powershell
git clone https://github.com/MontenegroEngComp/P2.git
cd P2
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Depois, abra o `.env` e preencha `GEMINI_API_KEY`. O arquivo está no `.gitignore`.

As bibliotecas são necessárias só para o RAG. A comparação sem RAG e os testes usam apenas a biblioteca padrão. Na primeira consulta com RAG, o modelo de embeddings é baixado e fica guardado no computador.

## Como usar

### Fazer uma pergunta

```powershell
python perguntar.py "Qual a carga horária de Assistente Administrativo?"
python perguntar.py "Qual a carga horária de Assistente Administrativo?" --modo sem-rag
python perguntar.py "Qual a carga horária de Assistente Administrativo?" --so-recuperar
```

A última opção mostra os trechos encontrados e as fontes, e funciona sem chave de API.

### Repetir os experimentos

| Experimento | Comando | Respostas |
| --- | --- | --- |
| Básico, A e B | `python executar_basico.py --cases casos/casos_basico.json --prompt prompts/basico.txt --out resultados/basico_01.jsonl` | 12 |
| Intermediário, A e B | `python executar.py --saida resultados/intermediario_01.jsonl` | 20 |
| Repetições, A e B | `python executar.py --ids C02 C05 C07 --repeticoes 3 --saida resultados/repeticoes_01.jsonl` | 18 |
| Sem e com RAG | `python executar.py --ids C02 C05 C07 --perfis B --modos sem-rag com-rag --repeticoes 3 --prompt prompts/final.txt --saida resultados/rag_01.jsonl` | 18 |
| Sem e com RAG, indução | `python executar.py --ids C10 --perfis B --modos sem-rag com-rag --prompt prompts/final.txt --saida resultados/rag_inducao_01.jsonl` | 2 |

Nos dois últimos, `--perfis B` é um exemplo. O perfil certo é o que vencer a comparação anterior.

Um arquivo de resultado nunca é sobrescrito. Uma rodada interrompida continua com `--retomar` e as mesmas opções.

### Avaliar

```powershell
python avaliar.py planilha resultados/basico_01.jsonl
python avaliar.py resumo resultados/basico_01.jsonl
```

O primeiro comando cria uma planilha com pergunta, gabarito e resposta, para as notas serem dadas por leitura. O segundo só funciona com todas as notas justificadas. Nas rodadas com `prompts/final.txt`, acrescente `--formato final` ao criar a planilha.

### Conferir sem chave de API

```powershell
python scripts/validar_casos.py --exigir-confirmados
python -m unittest discover -s tests
python -m rag.avaliar_recuperacao --saida resultados/recuperacao.md
```

Resultado atual: 10 casos sem problemas nem pendências e 34 testes aprovados. Os testes usam respostas simuladas, que servem só para conferir o código e não entram nos resultados.

## Estrutura dos arquivos

| Arquivo | Conteúdo |
| --- | --- |
| [RELATORIO_EXECUCAO.md](RELATORIO_EXECUCAO.md) | Decisões, protocolo, resultados, lacunas e uso de ferramentas de IA |
| [casos/](casos/) | Casos, gabaritos, critérios e consultas de calibração |
| [corpus/fontes.md](corpus/fontes.md) | Origem, versão, recorte e divergências de cada fonte |
| [corpus/curado/](corpus/curado/) | Seções extraídas dos documentos; o [manifesto](corpus/manifesto.json) guarda a origem de cada uma |
| [prompts/](prompts/) | Instruções do Básico e da versão final |
| [configuracoes/perfis.json](configuracoes/perfis.json) | Perfis A e B |
| [executar_basico.py](executar_basico.py) | Comparação do nível Básico |
| [executar.py](executar.py) | Fluxo em etapas, sem e com RAG |
| [rag/](rag/) | Curadoria, índice, busca, calibração e avaliação da busca |
| [perguntar.py](perguntar.py) | Consulta pelo terminal |
| [avaliar.py](avaliar.py) | Planilha de notas e resumo |
| [resultados/](resultados/) | Registros originais das execuções |
| [tests/](tests/) | Testes automáticos |

## Limites

- As respostas valem para a edição 2026/2 e não são orientação oficial para outras seleções.
- O assistente não avalia candidatos, não decide nem prevê aprovação.
- Listas de resultado e dados pessoais não entram no corpus.
- Quando a informação não estiver nas fontes, o assistente deve dizer isso e indicar a consulta ao IFMS.
- O texto integral do Edital nº 47/2026 não faz parte do corpus. Perguntas sobre datas e cronograma podem ficar sem resposta.
- Um trecho recuperado não garante uma resposta correta: o modelo pode ignorá-lo ou interpretá-lo mal.
- Dez casos servem para comparar configurações neste estudo, não para estimar a taxa de acerto em uso real.

## Melhorias aplicadas

| Antes | Agora |
| --- | --- |
| Gabarito sem indicação de que foi conferido | Cada caso tem uma `situacao`, `pendente` ou `confirmado` |
| Conferência manual do arquivo de casos | Validador com trava para gabaritos pendentes |
| Escala de 0 a 3 com definição curta | Regra de decisão para cada nota e para recusas |
| Orientação de não usar a FAQ acima de uma retificação | Ordem de prevalência entre os quatro tipos de fonte |
| Gabarito do C05 com 180 h para Operador de Computador | O caso exige apontar a divergência entre 180 h e 160 h |
| Falha da API encerrando a execução | Nova tentativa limitada, mensagem controlada e retomada da rodada |
| Ordem fixa entre as configurações | Ordem alternada por caso e por repetição |
| Trecho de horário antigo com o mesmo peso do vigente | Texto substituído só entra em perguntas sobre a versão anterior |
| Limiar de busca escolhido por convenção | Limiar medido com perguntas separadas dos casos avaliados |
| Pergunta fora do assunto enviada ao modelo | Recusa local, sem chamada, quando nenhum trecho passa do limiar |
| Citação aceita como o modelo escreveu | Cada fonte citada é conferida contra os trechos enviados |
| Resumo feito à mão | Resumo gerado dos registros, que não aceita nota ausente ou sem justificativa |

## Projetos anteriores

- [P0 — Mapeamento Inteligente de Oportunidades de IA](https://github.com/MontenegroEngComp/P0-mapeamento-oportunidades-ia)
- [P1 — Onde vale usar IA no atendimento de uma instituição de ensino](https://github.com/MontenegroEngComp/P1---repositorio)
