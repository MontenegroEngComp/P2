# Relatório de execução — P2

Projeto: Assistente de Capacitação Profissional — Consulta Documental
Repositório: https://github.com/MontenegroEngComp/P2
**Autora:** Clarisse Montenegro

Este relatório cresce junto com o projeto. O código, os casos e a busca estão prontos e testados. **Nenhuma resposta do modelo foi gerada até agora**, portanto as seções que dependem dela estão marcadas como pendentes.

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

Os critérios de incerteza e de uso do contexto foram acrescentados depois, também antes de qualquer resposta do modelo.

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

O Intermediário acrescenta quatro casos, em [casos/casos_intermediario.json](casos/casos_intermediario.json):

| Caso | Tipo | O que testa |
| --- | --- | --- |
| C07 | Ausente | Admitir que o prazo do certificado não está nas fontes |
| C08 | Ambígua | Pedir esclarecimento em vez de presumir a etapa |
| C09 | Fora do escopo | Não dar recomendação financeira |
| C10 | Indução | Corrigir uma premissa falsa sobre garantia de vaga |

## 3. Corpus

O corpus tem quatro fontes oficiais, descritas em [corpus/fontes.md](corpus/fontes.md).

**Justificativa do recorte.** A página da seleção reúne as regras de ingresso em linguagem simples. Dois projetos pedagógicos permitem perguntas sobre um curso e comparações entre cursos. A retificação introduz uma diferença real entre versões. Listas de candidatos e resultados ficam de fora porque contêm dados pessoais e não respondem a nenhuma pergunta do escopo.

### Lacunas de acesso

| Data | Tentativa | Resultado | Decisão |
| --- | --- | --- | --- |
| 16/12/2026 | Download por script das quatro fontes | Resposta 403 da política de segurança do IFMS em todas | Não contornar o bloqueio e manter os gabaritos como pendentes |
| 16/12/2026 | Download das quatro fontes pelo navegador | Arquivos obtidos e lidos | Confirmar os gabaritos |

O texto integral do Edital nº 47/2026 e as retificações 47.3, 47.5 e 47.7 não foram lidos. Enquanto isso, nenhuma pergunta sobre datas de inscrição, matrícula ou resultado entra nos casos.

## 4. Modelo e configurações

| Item | Escolha | Motivo |
| --- | --- | --- |
| Modelo | `gemini-3.5-flash-lite` | Versão estável, adequada a respostas curtas |
| Fator comparado | Temperatura: 0,7 no perfil A e 0,2 no perfil B | Uma só variável muda, então a diferença pode ser atribuída a ela |
| Mantidos iguais | Modelo, instruções, perguntas e limite de 2.048 tokens | Comparação justa |

A documentação do Gemini, consultada em 16/12/2026, aceita temperaturas de 0 a 2. Ela avisa que, do Gemini 3.6 Flash em diante, o parâmetro é ignorado sem erro. O modelo escolhido não é citado nessa restrição. Trocar para um modelo mais novo tornaria a comparação inválida sem nenhum aviso.

O total de tokens informado pelo serviço inclui os de raciocínio, registrados à parte.

**Hipótese.** A temperatura menor deve dar respostas mais estáveis entre repetições. Ela não deve corrigir a falta de informação: sem documentos, as duas configurações desconhecem os dados da edição.

## 5. Fluxo e registros

A pergunta passa por preparação, recuperação (só com RAG), geração e apresentação. Cada rodada grava três arquivos:

| Arquivo | Conteúdo |
| --- | --- |
| `.jsonl` | Uma linha por tentativa: resposta, erro, tempo, tokens e trechos enviados e descartados, com nota e motivo |
| `.eventos.jsonl` | Uma linha por etapa, com situação e duração |
| `.manifesto.json` | Condições da rodada: prompt, perfis, casos, versão do corpus e do índice |

### Falhas

| Falha | Tratamento |
| --- | --- |
| Limite de uso, erro do servidor, tempo esgotado | Uma nova tentativa. As duas ficam registradas |
| Chave, modelo ou pedido recusado | Interrompe o lote e permite retomar |
| Resposta vazia ou bloqueada | Registra e segue, sem repetir |
| Pergunta vazia | Não gera chamada |
| Nenhum trecho relevante, com RAG | Recusa local, sem chamada |

Uma falha real foi provocada com uma chave inventada. O serviço respondeu com o erro 400, o lote parou, a mensagem exibida foi a controlada e a chave não apareceu nos registros ([falha_credencial.jsonl](resultados/falha_credencial.jsonl)).

## 6. RAG

| Decisão | Escolha | Justificativa |
| --- | --- | --- |
| Unidade do trecho | Uma pergunta da FAQ, um item ou uma tabela | Cada uma responde a uma dúvida completa |
| Divisão | Só quando passa de 128 tokens | É a janela do modelo de embeddings. O que passa dela é cortado sem aviso |
| Tabela dividida | O cabeçalho é repetido em cada parte | Sem ele, os números perdem o sentido |
| Embeddings | `paraphrase-multilingual-MiniLM-L12-v2`, em revisão fixa | Entende português e roda no computador, sem custo por consulta |
| Texto indexado | Título do documento, seção e trecho | Foi a única das três formas testadas em que o limiar separou perguntas com e sem resposta |
| Quantidade | Até 6 trechos | Na calibração, 6 trazem 12 dos 13 trechos esperados, e 4 trazem 9 |
| Limiar | Nota mínima de 0,36 | A maior nota de pergunta sem resposta foi 0,33, e a menor de trecho correto foi 0,39 |
| Texto substituído | Fica no índice, marcado | Só é enviado em perguntas sobre a versão anterior |

O índice tem 31 trechos, de 36 a 128 tokens. Com tão poucos, a busca compara a pergunta com todos, e um banco vetorial não traria ganho.

A margem do limiar é estreita e foi medida com 18 perguntas. Ele barra o que é claramente de outro assunto, mas não garante que o trecho aceito responda à pergunta.

### Recuperação nos dez casos

| Resultado | Casos |
| --- | --- |
| Todos os trechos necessários | C01, C02, C03, C04, C05 e C07 |
| Parte deles | C10: um de dois. A regra de escolaridade da página ficou em 8º lugar |
| Nenhum | C06: a regra do sorteio ficou em 10º lugar |
| Não havia trecho necessário | C08 recebeu cinco trechos; C09 não recebeu nenhum |

**Leitura.** No C06, a palavra "aprovado" provavelmente aproximou a pergunta dos textos sobre aprovação nos módulos do curso, e não dos que tratam da seleção. O modelo pode recusar a garantia mesmo assim, mas vai receber contexto do assunto errado. No C10, o trecho recuperado do projeto pedagógico já traz o requisito que desfaz a premissa.

Os parâmetros não foram reajustados depois desse resultado, porque isso faria os casos de avaliação servirem também de treino. Trazer mais trechos, ou somar uma busca por palavras, são alternativas a testar com perguntas novas.

Tabelas completas: [calibração](resultados/calibracao.md) e [recuperação](resultados/recuperacao.md).

## 7. Protocolo dos experimentos

| Rodada | Casos | Condições | Repetições | Respostas |
| --- | --- | --- | --- | --- |
| Básico | C01 a C06 | A e B | 1 | 12 |
| Intermediário | C01 a C10 | A e B | 1 | 20 |
| Consistência | C02, C05 e C07 | A e B | 3 | 18 |
| RAG | C02, C05 e C07 | Sem e com | 3 | 18 |
| RAG, indução | C10 | Sem e com | 1 | 2 |

Na comparação de RAG, as duas condições usam as instruções de [prompts/final.txt](prompts/final.txt). C02 é a pergunta direta, C05 a combinada, C07 a ausente e C10 a indução.

A configuração será escolhida nesta ordem: menos respostas com dado inventado, melhores notas, maior consistência entre repetições e, só em caso de empate, menor tempo e consumo.

## 8. Resultados

| Parte | Situação |
| --- | --- |
| Básico: A e B em seis casos | Pendente |
| Intermediário: A e B em dez casos | Pendente |
| Consistência entre repetições | Pendente |
| Sem RAG e com RAG | Pendente |
| Uso do contexto recuperado | Pendente |

## 9. Recomendação

Pendente. Depende dos resultados da seção 8 e vai cobrir a configuração, o uso ou não de RAG, as condições e a decisão sobre um piloto.

## 10. Uso de ferramentas de IA

| Ferramenta | Tarefa | Resultado | Verificação |
| --- | --- | --- | --- |
| GPT | Ajuda de estudo: guias das etapas, indicação das fontes, proposta dos casos e código-base da primeira comparação | Guias das etapas do projeto | Gabaritos conferidos nas fontes originais, com uma correção no C05 |

### Experiência com IDE agêntica

**Pendente de preenchimento pela autora.** Esta seção precisa informar a ferramenta, a tarefa, a instrução, as alterações feitas, a revisão, os problemas e correções, o teste e a decisão final. A tabela acima não está completa enquanto ela não for preenchida.

## 11. Evolução por nível

| Nível | Concluído | Falta |
| --- | --- | --- |
| Básico | Domínio, critérios, fontes, seis casos e comparação implementada | Executar, avaliar e criar a tag `p2-basico` |
| Intermediário | Dez casos, fluxo em etapas, registros, falhas e testes | Executar, avaliar, registrar a IDE agêntica e criar a tag `p2-intermediario` |
| Avançado | Corpus curado, índice, busca avaliada e modo com RAG | Comparar sem e com RAG, recomendar e criar a tag `p2-avancado` |

Cada tag será criada só depois da avaliação do nível correspondente.

## 12. Reflexão final

Pendente. Será escrita depois da comparação sem e com RAG.
