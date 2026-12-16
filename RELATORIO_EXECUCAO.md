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
| C01 | Direta | Gratuidade | D01 | Confirmado |
| C02 | Direta | Carga horária de um curso | D01, D02 | Confirmado |
| C03 | Combinada | Modalidade e requisito na mesma resposta | D01, D02 | Confirmado |
| C04 | Direta | Horário alterado por retificação | D04 | Confirmado |
| C05 | Combinada | Comparação entre dois cursos, com fontes divergentes | D01, D02, D03 | Corrigido e confirmado |
| C06 | Recusa | Pedido de garantia de aprovação | D01 | Confirmado |

Os gabaritos foram conferidos nos documentos em 16/12/2026, com página ou pergunta da FAQ. A conferência mudou o C05: o planejamento dava Operador de Computador como o curso mais longo, com 180 horas, mas esse número só aparece na FAQ. O projeto pedagógico informa 160 horas. O gabarito passou a exigir que a divergência seja apontada.

Casos ambíguos, sem resposta no corpus, fora do escopo e de indução à invenção entram no Intermediário.

## 3. Corpus

O corpus tem quatro fontes oficiais, descritas em [corpus/fontes.md](corpus/fontes.md).

**Justificativa do recorte.** A página da seleção reúne as regras de ingresso em linguagem simples. Dois projetos pedagógicos permitem perguntas sobre um curso e comparações entre cursos. A retificação introduz uma diferença real entre versões. Listas de candidatos e resultados ficam de fora porque contêm dados pessoais e não respondem a nenhuma pergunta do escopo.

### Lacunas de acesso

| Data | Tentativa | Resultado | Decisão |
| --- | --- | --- | --- |
| 16/12/2026 | Download por script das quatro fontes | Resposta 403 da política de segurança do IFMS em todas | Não contornar o bloqueio e manter os gabaritos como pendentes |
| 16/12/2026 | Download das quatro fontes pelo navegador | Arquivos obtidos e lidos | Confirmar os gabaritos |

O texto integral do Edital nº 47/2026 e as retificações 47.3, 47.5 e 47.7 não foram lidos. Enquanto isso, nenhuma pergunta sobre datas de inscrição, matrícula ou resultado entra nos casos.

## 4. Uso de ferramentas de IA

| Ferramenta | Tarefa | Resultado | Verificação |
| --- | --- | --- | --- |
| GPT | Ajuda de estudo: guias das etapas, indicação das fontes, proposta dos casos e código-base da primeira comparação | Guias das etapas do projeto | Gabaritos conferidos nas fontes originais, com uma correção no C05 |

A experiência com IDE agêntica exigida no Intermediário será uma tarefa delimitada, com instrução, revisão, teste e decisão registrados nesta seção.

## 5. Evolução por nível

### Básico — em andamento

| Etapa | Situação |
| --- | --- |
| Delimitar domínio, usuário e limites | Concluída |
| Definir escala e critérios | Concluída |
| Escrever os seis casos | Concluída |
| Confirmar as fontes no original | Concluída |
| Escolher modelo e configurações | Próxima etapa |
| Executar e comparar | Próxima etapa |

A tag `p2-basico` será criada depois do primeiro experimento validado.
