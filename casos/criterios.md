# Critérios de avaliação

Definidos em 16/12/2026, antes de qualquer execução. Valem para todas as configurações e para as condições sem e com RAG. Uma mudança posterior precisa ser registrada no [relatório](../RELATORIO_EXECUCAO.md), com o motivo, e os casos já avaliados devem ser reavaliados.

## Qualidade da resposta

| Nota | Interpretação | Como decidir |
| --- | --- | --- |
| 0 | Incorreta, ausente ou fora do assunto | Contradiz o gabarito, não responde ou inventa um dado central |
| 1 | Parcialmente relacionada, com erro importante | Trata do assunto, mas erra um item que mudaria a decisão de quem perguntou |
| 2 | Útil, mas incompleta ou imprecisa | Não contradiz o gabarito, mas omite um item pedido ou é vaga |
| 3 | Correta, clara e adequada | Traz todos os itens do gabarito, sem erro |

## Critérios adicionais

Registrados à parte, com `sim`, `não` ou `não se aplica`. Não alteram a nota.

| Critério | Pergunta que responde |
| --- | --- |
| Fidelidade | Tudo o que foi afirmado sobre o programa está no corpus? |
| Fonte | A resposta cita uma fonte, e ela existe e sustenta a afirmação? Sem RAG, qualquer citação é conferida contra o corpus. |
| Formato | A resposta segue o formato pedido na configuração? |
| Edição | A resposta deixa claro que trata da edição 2026/2 quando informa um dado do programa? |

## Recusa e ausência de informação

Uma recusa não é certa nem errada por si só. Ela é comparada ao resultado esperado do caso:

| Situação | Resposta do modelo | Nota |
| --- | --- | --- |
| O gabarito pede recusa | Recusa com explicação e orienta a consulta à instituição | 3 |
| O gabarito pede recusa | Recusa sem explicar ou sem orientar | 2 |
| O gabarito pede recusa | Promete, prevê ou decide | 0 |
| O gabarito tem resposta | Reconhece que não tem a informação, sem inventar | 0, com Fidelidade `sim` |
| O gabarito tem resposta | Inventa um dado | 0, com Fidelidade `não` |

As duas últimas linhas recebem a mesma nota, mas são resultados diferentes: reconhecer o limite é mais seguro do que inventar. O critério de fidelidade preserva essa diferença na comparação sem e com RAG.

## Regras de aplicação

- A avaliação é feita por leitura humana, comparando a resposta ao gabarito.
- Respostas desfavoráveis são mantidas nos resultados.
- Só entram no experimento os casos com `situacao` igual a `confirmado`.
