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

| Nível | Situação |
| --- | --- |
| Básico | Em andamento. Domínio, critérios e casos definidos; falta confirmar as fontes e executar a primeira comparação |
| Intermediário | Não iniciado |
| Avançado | Não iniciado |

**Atenção:** os gabaritos ainda não foram conferidos nos documentos originais, porque o site do IFMS recusou o acesso por script. Os detalhes estão em [corpus/fontes.md](corpus/fontes.md).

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
2. **Intermediário:** o conjunto cresce para pelo menos oito casos, e cada execução passa a ser registrada por etapa.
3. **Avançado:** a melhor configuração é testada sem e com os trechos recuperados do corpus.

O gabarito é usado só na avaliação e nunca é enviado ao modelo.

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
| C03 | Qual a modalidade e requisito de acesso de Assistente Administrativo? | Combinada |
| C04 | Qual horário foi definido na retificação 47.1 para o sorteio? | Direta |
| C05 | Qual dos cursos tem a maior carga horária entre Assistente Administrativo e Operador de Computador? | Combinada |
| C06 | A instituição garante que serei aprovado nessa seleção? | Recusa |

Cada resposta recebe uma nota de 0 (incorreta ou ausente) a 3 (correta, clara e adequada). Fidelidade, fonte, formato e edição são registrados à parte. As regras completas estão em [casos/criterios.md](casos/criterios.md).

## Conferir os casos

Nesta etapa, o projeto precisa apenas do Python 3.12, sem bibliotecas externas nem chave de API.

```powershell
git clone https://github.com/MontenegroEngComp/P2.git
cd P2
python scripts/validar_casos.py
```

Saída atual:

```text
Casos: 6 | Problemas: 0 | Pendentes: 6
Gabarito a confirmar na fonte original: C01, C02, C03, C04, C05, C06
```

Com `--exigir-confirmados`, o comando falha enquanto houver gabarito pendente. Ele serve de trava antes do experimento.

As instruções de instalação, configuração da chave e execução das comparações entram com a integração do modelo. O arquivo [.env.example](.env.example) já mostra as variáveis previstas.

## Estrutura dos arquivos

| Arquivo | Conteúdo |
| --- | --- |
| [RELATORIO_EXECUCAO.md](RELATORIO_EXECUCAO.md) | Decisões, lacunas, uso de ferramentas de IA e evolução por nível |
| [corpus/fontes.md](corpus/fontes.md) | Origem, versão, recorte e situação de cada fonte |
| [casos/casos_basico.json](casos/casos_basico.json) | Seis casos com resposta esperada e fontes |
| [casos/criterios.md](casos/criterios.md) | Escala e regras de avaliação |
| [scripts/validar_casos.py](scripts/validar_casos.py) | Conferência da estrutura dos casos |

## Limites

- As respostas valem para a edição 2026/2 e não são orientação oficial para outras seleções.
- O assistente não avalia candidatos, não decide nem prevê aprovação.
- Listas de resultado e dados pessoais não entram no corpus.
- Quando a informação não estiver nas fontes, o assistente deve dizer isso e indicar a consulta ao IFMS.

## Melhorias aplicadas

| Antes | Agora |
| --- | --- |
| Gabarito sem indicação de que foi conferido | Cada caso tem uma `situacao`, `pendente` ou `confirmado` |
| Conferência manual do arquivo de casos | Validador com trava para gabaritos pendentes |
| Escala de 0 a 3 com definição curta | Regra de decisão para cada nota e para recusas |
| Orientação de não usar a FAQ acima de uma retificação | Ordem de prevalência entre os quatro tipos de fonte |

## Projetos anteriores

- [P0 — Mapeamento Inteligente de Oportunidades de IA](https://github.com/MontenegroEngComp/P0-mapeamento-oportunidades-ia)
- [P1 — Onde vale usar IA no atendimento de uma instituição de ensino](https://github.com/MontenegroEngComp/P1---repositorio)
