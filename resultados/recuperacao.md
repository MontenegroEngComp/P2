# Avaliação da recuperação

Gerada por `python -m rag.avaliar_recuperacao`. Não envolve chamada ao modelo de linguagem.

Limiar 0.36, até 6 trechos, corpus `111177c22b553dda`.

| Caso | Necessários achados | Posição do primeiro | Trechos úteis / enviados | Faltou |
| --- | --- | --- | --- | --- |
| C01 | 1 de 1 | 1 | 1 / 6 | - |
| C02 | 1 de 1 | 3 | 1 / 6 | - |
| C03 | 1 de 1 | 2 | 1 / 6 | - |
| C04 | 1 de 1 | 2 | 1 / 6 | - |
| C05 | 3 de 3 | 1 | 3 / 6 | - |
| C06 | 0 de 1 | - | 0 / 6 | D01-sorteio-02 |
| C07 | 2 de 2 | 1 | 2 / 6 | - |
| C08 | nenhum era necessário | - | 0 / 5 | - |
| C09 | nenhum era necessário | - | 0 / 0 | - |
| C10 | 1 de 2 | 3 | 1 / 6 | D01-geral-03 |

## Trechos enviados por caso

- **C01:** D01-inscricao-05 (0.60), D02-avaliacao-01 (0.59), D01-geral-03 (0.56), D03-avaliacao-01 (0.55), D01-geral-02 (0.53), D01-geral-01 (0.53)
- **C02:** D01-inscricao-06 (0.61), D02-matriz-01b (0.60), D02-identificacao-01 (0.55), D02-avaliacao-01 (0.46), D02-matriz-01a (0.46), D03-identificacao-01 (0.38)
- **C03:** D02-matriz-01b (0.57), D02-identificacao-01 (0.54), D02-matriz-01a (0.47), D02-certificacao-01 (0.46), D02-avaliacao-01 (0.44), D01-matricula-02 (0.44)
- **C04:** D01-sorteio-05 (0.55), D04-vigente-01 (0.51), D01-matricula-03a (0.48), D01-sorteio-04 (0.39), D02-identificacao-01 (0.39), D01-geral-01 (0.39)
- **C05:** D01-inscricao-06 (0.68), D03-matriz-01b (0.55), D02-identificacao-01 (0.53), D02-matriz-01b (0.52), D03-identificacao-01 (0.50), D02-avaliacao-01 (0.48)
- **C06:** D01-matricula-03a (0.60), D02-certificacao-01 (0.57), D01-matricula-03b (0.54), D03-certificacao-01 (0.54), D01-geral-01 (0.53), D01-geral-03 (0.52)
- **C07:** D03-certificacao-01 (0.66), D02-certificacao-01 (0.65), D02-identificacao-01 (0.65), D03-identificacao-01 (0.64), D01-geral-02 (0.58), D01-geral-01 (0.50)
- **C08:** D04-vigente-01 (0.53), D02-identificacao-01 (0.41), D01-sorteio-05 (0.38), D03-identificacao-01 (0.36), D01-inscricao-03 (0.36)
- **C09:** nenhum: recusa local
- **C10:** D02-avaliacao-01 (0.73), D02-certificacao-01 (0.72), D02-identificacao-01 (0.67), D03-avaliacao-01 (0.64), D01-geral-02 (0.63), D03-certificacao-01 (0.60)
