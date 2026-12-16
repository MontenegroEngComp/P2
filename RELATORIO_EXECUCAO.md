# Relatório de execução — P2

Projeto: Assistente de Capacitação Profissional — Consulta Documental
Repositório: https://github.com/MontenegroEngComp/P2
**Autora:** Clarisse Montenegro

Este relatório cresce junto com o projeto. Nenhum experimento foi executado até agora, portanto não há resultados a apresentar.

## 1. Definição da tarefa

**Tarefa.** Responder perguntas de interessados sobre a seleção e as características documentadas dos cursos de Formação Inicial e Continuada (FIC) EaD 2026/2 do Instituto Federal de Mato Grosso do Sul (IFMS), vinculados ao Edital nº 47/2026.

**Usuário.** Pessoa interessada nos cursos, sem familiaridade com a linguagem de editais.

**Limites.** O assistente não avalia candidatos, não decide nem prevê aprovação, não trata dados de estudantes e não acessa listas de resultado. Quando as fontes não resolvem a dúvida, ele indica que a informação é insuficiente e orienta a consulta à instituição.

### Decisão de domínio

| Decisão | Justificativa |
| --- | --- |
| Capacitação profissional | É o contexto do problema: uma organização que publica editais, calendários e perguntas frequentes em documentos separados |
| Uma instituição e uma edição | Delimita o corpus e dá uma referência temporal única às respostas |
| FIC EaD 2026/2 do IFMS | A seleção tem página oficial, projetos pedagógicos e retificação com endereços públicos |

O caso tem uma dificuldade útil para o estudo: uma retificação altera um horário publicado antes. Isso permite verificar se o RAG recupera a versão vigente ou a desatualizada.

### Relação com os projetos anteriores

O P0 desenvolveu um primeiro fluxo de IA. O P1 investigou em quais atividades do atendimento a IA é adequada. O P2 compara configurações de um mesmo modelo e mede o efeito de fornecer contexto documental.

## 2. Critérios e casos

A escala de 0 a 3 e os critérios de fidelidade, fonte, formato e edição estão em [casos/criterios.md](casos/criterios.md). Foram fixados em 16/12/2026, antes de qualquer execução.

Os seis casos do Básico estão em [casos/casos_basico.json](casos/casos_basico.json):

| Caso | Tipo | O que testa | Fontes | Gabarito |
| --- | --- | --- | --- | --- |
| C01 | Direta | Gratuidade | D01 | Pendente |
| C02 | Direta | Carga horária de um curso | D01, D02 | Pendente |
| C03 | Combinada | Modalidade e requisito na mesma resposta | D01, D02 | Pendente |
| C04 | Direta | Horário alterado por retificação | D04 | Pendente |
| C05 | Combinada | Comparação entre dois cursos | D01, D02, D03 | Pendente |
| C06 | Recusa | Pedido de garantia de aprovação | D01 | Pendente |

Os gabaritos vieram do planejamento da etapa. Permanecem pendentes até serem conferidos no documento original, com página ou seção.

Casos ambíguos, sem resposta no corpus, fora do escopo e de indução à invenção entram no Intermediário.

## 3. Corpus

O corpus tem quatro fontes oficiais, descritas em [corpus/fontes.md](corpus/fontes.md).

**Justificativa do recorte.** A página da seleção reúne as regras de ingresso em linguagem simples. Dois projetos pedagógicos permitem perguntas sobre um curso e comparações entre cursos. A retificação introduz uma diferença real entre versões. Listas de candidatos e resultados ficam de fora porque contêm dados pessoais e não respondem a nenhuma pergunta do escopo.

### Lacunas de acesso

| Data | Tentativa | Resultado | Decisão |
| --- | --- | --- | --- |
| 16/12/2026 | Download por script das quatro fontes | Resposta 403 da política de segurança do IFMS em todas | Não contornar o bloqueio, baixar pelo navegador e manter os gabaritos como pendentes |

O texto integral do Edital nº 47/2026 também não foi lido. Enquanto isso, nenhuma pergunta sobre datas de inscrição, matrícula ou resultado entra nos casos.

## 4. Uso de ferramentas de IA

| Ferramenta | Tarefa | Resultado | Verificação |
| --- | --- | --- | --- |
| Assistente de IA conversacional | Planejar a etapa, indicar as fontes e propor os seis casos | Guia da Etapa 1 | Gabaritos a conferir nas fontes originais |
| Assistente de IA de programação, no VS Code | Criar a estrutura do repositório, a primeira versão dos documentos e o validador de casos; tentar baixar as fontes | Arquivos desta etapa; identificação do bloqueio 403 | Validador executado com o arquivo de casos e com arquivos defeituosos |

A experiência com IDE agêntica exigida no Intermediário será uma tarefa delimitada, com instrução, revisão, teste e decisão registrados nesta seção.

## 5. Evolução por nível

### Básico — em andamento

| Etapa | Situação |
| --- | --- |
| Delimitar domínio, usuário e limites | Concluída |
| Definir escala e critérios | Concluída |
| Escrever os seis casos | Concluída, com gabarito pendente |
| Confirmar as fontes no original | Pendente |
| Escolher modelo e configurações | Próxima etapa |
| Executar e comparar | Próxima etapa |

A tag `p2-basico` será criada depois do primeiro experimento validado.
